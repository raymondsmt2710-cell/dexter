#!/usr/bin/env node
/**
 * Audit peramban opsional Dexter lewat Chrome DevTools Protocol (CDP).
 *
 * Tanpa dependensi npm: memakai Chrome/Chromium/Edge headless, `fetch`, dan
 * `WebSocket` bawaan Node 22+. Skrip ini:
 * - membuka halaman baru Dexter pada ukuran desktop dan ponsel,
 * - memeriksa bahasa, h1, nama aksesibel tombol/tautan/kontrol, alt gambar,
 *   label SVG, id ganda, dan luapan horizontal,
 * - mengumpulkan galat konsol/eksepsi,
 * - menyimpan tangkapan layar PNG dan laporan JSON.
 *
 * Bukan pengganti audit pembaca layar manual. Jalankan server API + frontend
 * hasil build terlebih dahulu, lalu:
 *
 *   node scripts/cdp-audit.mjs --base-url http://127.0.0.1:8000 \
 *     --out ../docs/superpowers/screenshots/2026-12-30-backlog-lengkap
 *
 * Opsi: --chrome <path> --report <path> --only <nama1,nama2> --keep-open
 */

import { spawn } from "node:child_process";
import { existsSync, mkdirSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { createServer } from "node:net";
import { tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const scriptDir = dirname(fileURLToPath(import.meta.url));
const webRoot = resolve(scriptDir, "..");

function parseArgs(argv) {
  const args = {
    baseUrl: "http://127.0.0.1:8000",
    out: resolve(webRoot, "artifacts", "cdp"),
    report: null,
    chrome: process.env.CHROME_PATH ?? "",
    only: null,
    keepOpen: false,
  };
  for (let i = 0; i < argv.length; i += 1) {
    const key = argv[i];
    const next = argv[i + 1];
    if (key === "--base-url" && next) {
      args.baseUrl = next.replace(/\/$/, "");
      i += 1;
    } else if (key === "--out" && next) {
      args.out = resolve(next);
      i += 1;
    } else if (key === "--report" && next) {
      args.report = resolve(next);
      i += 1;
    } else if (key === "--chrome" && next) {
      args.chrome = next;
      i += 1;
    } else if (key === "--only" && next) {
      args.only = new Set(next.split(",").map((item) => item.trim()).filter(Boolean));
      i += 1;
    } else if (key === "--keep-open") {
      args.keepOpen = true;
    }
  }
  return args;
}

function findChrome(explicit) {
  const candidates = [
    explicit,
    process.env.CHROME_PATH,
    "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe",
    "C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe",
    "C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe",
    "C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe",
    "/usr/bin/google-chrome",
    "/usr/bin/google-chrome-stable",
    "/usr/bin/chromium",
    "/usr/bin/chromium-browser",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
  ].filter(Boolean);
  return candidates.find((candidate) => existsSync(candidate)) ?? null;
}

function getFreePort() {
  return new Promise((resolvePort, reject) => {
    const server = createServer();
    server.once("error", reject);
    server.listen(0, "127.0.0.1", () => {
      const address = server.address();
      const port = typeof address === "object" && address ? address.port : 0;
      server.close(() => resolvePort(port));
    });
  });
}

const sleep = (ms) => new Promise((resolveSleep) => setTimeout(resolveSleep, ms));

class CdpClient {
  constructor(url) {
    this.url = url;
    this.id = 0;
    this.pending = new Map();
    this.listeners = new Set();
  }

  async connect() {
    this.ws = new WebSocket(this.url);
    await new Promise((resolveOpen, rejectOpen) => {
      const timer = setTimeout(
        () => rejectOpen(new Error("WebSocket CDP tidak terhubung tepat waktu.")),
        15000,
      );
      this.ws.addEventListener("open", () => {
        clearTimeout(timer);
        resolveOpen();
      });
      this.ws.addEventListener("error", (event) => {
        clearTimeout(timer);
        rejectOpen(new Error(`Galat WebSocket CDP: ${event.message ?? "tidak diketahui"}`));
      });
    });
    this.ws.addEventListener("message", (event) => {
      const message = JSON.parse(String(event.data));
      if (typeof message.id === "number") {
        const waiter = this.pending.get(message.id);
        if (!waiter) {
          return;
        }
        this.pending.delete(message.id);
        if (message.error) {
          waiter.reject(new Error(`${waiter.method}: ${message.error.message}`));
        } else {
          waiter.resolve(message.result);
        }
        return;
      }
      for (const listener of this.listeners) {
        listener(message);
      }
    });
  }

  send(method, params = {}, sessionId) {
    const id = ++this.id;
    return new Promise((resolveSend, rejectSend) => {
      this.pending.set(id, { resolve: resolveSend, reject: rejectSend, method });
      this.ws.send(
        JSON.stringify({
          id,
          method,
          params,
          ...(sessionId ? { sessionId } : {}),
        }),
      );
    });
  }

  onEvent(listener) {
    this.listeners.add(listener);
    return () => this.listeners.delete(listener);
  }

  close() {
    this.ws?.close();
  }
}

const AUDIT_SCRIPT = `(() => {
  const nameOf = (element) =>
    (
      element.getAttribute("aria-label") ||
      element.getAttribute("aria-labelledby") ||
      element.innerText ||
      element.textContent ||
      element.getAttribute("title") ||
      ""
    )
      .replace(/\\s+/g, " ")
      .trim();

  const buttons = [...document.querySelectorAll("button")];
  const links = [...document.querySelectorAll("a[href]")];
  const controls = [
    ...document.querySelectorAll(
      'input:not([type="hidden"]):not([type="submit"]):not([type="button"]):not([type="reset"]), select, textarea',
    ),
  ];
  const inputsNoLabel = controls.filter(
    (element) =>
      !(element.labels && element.labels.length > 0) &&
      !element.getAttribute("aria-label") &&
      !element.getAttribute("aria-labelledby") &&
      !element.getAttribute("title"),
  );
  const ids = [...document.querySelectorAll("[id]")].map((element) => element.id);
  const duplicateIds = [...new Set(ids.filter((id, index) => ids.indexOf(id) !== index))];
  const headings = [...document.querySelectorAll("h1,h2,h3,h4,h5,h6")].map((heading) => ({
    level: Number(heading.tagName.slice(1)),
    text: (heading.innerText || "").trim().slice(0, 80),
  }));
  const headingJumps = [];
  for (let index = 1; index < headings.length; index += 1) {
    if (headings[index].level > headings[index - 1].level + 1) {
      headingJumps.push(
        headings[index - 1].level + "->" + headings[index].level + " (" + headings[index].text + ")",
      );
    }
  }
  const svgNoName = [...document.querySelectorAll("svg")].filter(
    (svg) =>
      svg.getAttribute("aria-hidden") !== "true" &&
      !(svg.getAttribute("role") && svg.getAttribute("aria-label")) &&
      !svg.closest('[aria-hidden="true"]'),
  ).length;
  const imagesNoAlt = [...document.querySelectorAll("img")].filter(
    (image) => !image.hasAttribute("alt"),
  ).length;

  return {
    lang: document.documentElement.lang,
    title: document.title,
    h1Count: document.querySelectorAll("h1").length,
    h1Text: (document.querySelector("h1")?.innerText || "").trim(),
    buttonsNoName: buttons.filter((button) => !nameOf(button)).length,
    linksNoName: links.filter((link) => !nameOf(link)).length,
    inputsNoLabel: inputsNoLabel.length,
    inputsNoLabelHints: inputsNoLabel
      .slice(0, 5)
      .map((element) => element.outerHTML.slice(0, 120)),
    imagesNoAlt,
    svgNoName,
    duplicateIds,
    headingJumps,
    headingCount: headings.length,
    horizontalOverflow: document.documentElement.scrollWidth > window.innerWidth + 1,
    scrollWidth: document.documentElement.scrollWidth,
    innerWidth: window.innerWidth,
    bodyTextLength: (document.body.innerText || "").trim().length,
  };
})()`;

const ROUTES = [
  { name: "alur-1440x900", path: "/alur", width: 1440, height: 900 },
  { name: "glosarium-1440x900", path: "/glosarium", width: 1440, height: 900 },
  { name: "preferensi-1440x900", path: "/preferensi", width: 1440, height: 900 },
  { name: "rab-1440x900", path: "/rab", width: 1440, height: 900 },
  { name: "tanah-1440x900", path: "/tanah", width: 1440, height: 900 },
  {
    name: "analisis-1440x900",
    path: "/analisis",
    width: 1440,
    height: 900,
    waitFor: "Boolean(document.querySelector('.viewer-shell'))",
    timeout: 20000,
    settleMs: 1200,
  },
  {
    name: "bagikan-tidak-ada-1440x900",
    path: "/bagikan/token-contoh-tidak-ada",
    width: 1440,
    height: 900,
    waitFor: "document.body.innerText.includes('Tautan tidak tersedia')",
    timeout: 8000,
    // 404 memang diharapkan untuk token yang tidak ada; jangan dihitung galat.
    ignoreConsole: [/\/api\/bagikan\/token-contoh-tidak-ada/],
  },
  { name: "alur-390x844", path: "/alur", width: 390, height: 844, mobile: true },
  { name: "glosarium-390x844", path: "/glosarium", width: 390, height: 844, mobile: true },
  { name: "preferensi-390x844", path: "/preferensi", width: 390, height: 844, mobile: true },
  { name: "rab-390x844", path: "/rab", width: 390, height: 844, mobile: true },
];

function findErrors(events) {
  return events.map((event) => {
    if (event.method === "Runtime.exceptionThrown") {
      const details = event.params.exceptionDetails;
      return `exception: ${details.exception?.description ?? details.text}`;
    }
    if (event.method === "Log.entryAdded") {
      const entry = event.params.entry;
      if (entry.level === "error") {
        return `log: ${entry.text}${entry.url ? ` (${entry.url})` : ""}`;
      }
    }
    if (event.method === "Runtime.consoleAPICalled" && event.params.type === "error") {
      return `console.error: ${event.params.args
        .map((arg) => arg.value ?? arg.description ?? "")
        .join(" ")}`;
    }
    return null;
  }).filter(Boolean);
}

async function main() {
  const args = parseArgs(process.argv.slice(2));
  const chrome = findChrome(args.chrome);
  if (!chrome) {
    console.error(
      "Chrome/Chromium/Edge tidak ditemukan. Pasang peramban atau jalankan dengan --chrome <path>.",
    );
    process.exit(2);
  }
  mkdirSync(args.out, { recursive: true });

  try {
    const health = await fetch(`${args.baseUrl}/api/health`);
    if (!health.ok) {
      throw new Error(`/api/health mengembalikan HTTP ${health.status}`);
    }
  } catch (error) {
    console.error(`Server Dexter tidak dapat dihubungi di ${args.baseUrl}: ${error.message}`);
    process.exit(2);
  }

  const port = await getFreePort();
  const profileDir = mkdtempSync(join(tmpdir(), "dexter-cdp-"));
  const chromeArgs = [
    "--headless=new",
    "--disable-gpu",
    "--hide-scrollbars",
    "--no-first-run",
    "--no-default-browser-check",
    "--disable-extensions",
    "--disable-background-networking",
    "--enable-unsafe-swiftshader",
    "--use-angle=swiftshader",
    `--remote-debugging-port=${port}`,
    `--user-data-dir=${profileDir}`,
    "about:blank",
  ];
  if (process.platform === "linux") {
    chromeArgs.unshift("--no-sandbox");
  }
  const browser = spawn(chrome, chromeArgs, { stdio: "ignore" });

  let client;
  try {
    let version = null;
    for (let attempt = 0; attempt < 60; attempt += 1) {
      try {
        const response = await fetch(`http://127.0.0.1:${port}/json/version`);
        if (response.ok) {
          version = await response.json();
          break;
        }
      } catch {
        // Peramban masih start.
      }
      await sleep(250);
    }
    if (!version?.webSocketDebuggerUrl) {
      throw new Error("DevTools Chrome tidak siap (WebSocket browser tidak ditemukan).");
    }

    client = new CdpClient(version.webSocketDebuggerUrl);
    await client.connect();

    const results = [];
    const routes = args.only
      ? ROUTES.filter((route) => args.only.has(route.name))
      : ROUTES;
    if (routes.length === 0) {
      throw new Error("Tidak ada rute yang cocok dengan --only.");
    }

    for (const route of routes) {
      const { targetId } = await client.send("Target.createTarget", { url: "about:blank" });
      const { sessionId } = await client.send("Target.attachToTarget", {
        targetId,
        flatten: true,
      });
      const events = [];
      const offEvents = client.onEvent((message) => {
        if (message.sessionId === sessionId) {
          events.push(message);
        }
      });

      await client.send("Page.enable", {}, sessionId);
      await client.send("Runtime.enable", {}, sessionId);
      await client.send("Log.enable", {}, sessionId);
      await client.send(
        "Emulation.setDeviceMetricsOverride",
        {
          width: route.width,
          height: route.height,
          deviceScaleFactor: 1,
          mobile: Boolean(route.mobile),
        },
        sessionId,
      );
      await client.send(
        "Emulation.setTouchEmulationEnabled",
        { enabled: Boolean(route.mobile) },
        sessionId,
      );
      await client.send(
        "Page.navigate",
        { url: `${args.baseUrl}${route.path}` },
        sessionId,
      );

      const timeout = route.timeout ?? 12000;
      const started = Date.now();
      let ready = false;
      while (Date.now() - started < timeout) {
        await sleep(250);
        try {
          const state = await client.send(
            "Runtime.evaluate",
            {
              expression: `document.readyState === "complete" && (${
                route.waitFor ?? "document.body && document.body.innerText.length > 0"
              })`,
              returnByValue: true,
            },
            sessionId,
          );
          if (state.result?.value === true) {
            ready = true;
            break;
          }
        } catch {
          // Halaman masih berpindah/konteks belum siap.
        }
      }
      if (!ready) {
        events.push({
          method: "Runtime.exceptionThrown",
          params: {
            exceptionDetails: {
              text: `Halaman tidak siap dalam ${timeout} ms (${route.path})`,
            },
          },
          sessionId,
        });
      }
      await sleep(route.settleMs ?? 800);

      const auditResponse = await client.send(
        "Runtime.evaluate",
        { expression: AUDIT_SCRIPT, returnByValue: true },
        sessionId,
      );
      const audit = auditResponse.result?.value ?? {};
      const consoleErrors = findErrors(events).filter(
        (line) => !(route.ignoreConsole ?? []).some((pattern) => pattern.test(line)),
      );
      const failures = [];
      if (audit.lang !== "id") failures.push(`lang="${audit.lang ?? ""}" bukan "id"`);
      if (!(audit.h1Count >= 1)) failures.push("tidak ada <h1>");
      if (audit.buttonsNoName > 0) failures.push(`${audit.buttonsNoName} tombol tanpa nama`);
      if (audit.linksNoName > 0) failures.push(`${audit.linksNoName} tautan tanpa nama`);
      if (audit.inputsNoLabel > 0) failures.push(`${audit.inputsNoLabel} kontrol tanpa label`);
      if (audit.imagesNoAlt > 0) failures.push(`${audit.imagesNoAlt} gambar tanpa alt`);
      if (audit.svgNoName > 0) failures.push(`${audit.svgNoName} SVG tanpa nama/aria-hidden`);
      if ((audit.duplicateIds ?? []).length > 0) {
        failures.push(`id ganda: ${audit.duplicateIds.join(", ")}`);
      }
      if (audit.horizontalOverflow) {
        failures.push(
          `luapan horizontal (${audit.scrollWidth}px > ${audit.innerWidth}px)`,
        );
      }
      if (consoleErrors.length > 0) failures.push(`galat konsol: ${consoleErrors.join(" | ")}`);

      const shot = await client.send(
        "Page.captureScreenshot",
        { format: "png", fromSurface: true, captureBeyondViewport: false },
        sessionId,
      );
      const file = join(args.out, `${route.name}.png`);
      writeFileSync(file, Buffer.from(shot.data, "base64"));

      results.push({
        route: route.path,
        name: route.name,
        viewport: `${route.width}x${route.height}`,
        screenshot: file,
        ready,
        failures,
        warnings: audit.headingJumps?.length
          ? [`lompatan heading: ${audit.headingJumps.join("; ")}`]
          : [],
        audit,
        consoleErrors,
      });

      offEvents();
      await client.send("Target.closeTarget", { targetId });
      const status = failures.length === 0 ? "LULUS" : "GAGAL";
      console.log(
        `${status} ${route.name} — h1="${String(audit.h1Text ?? "").slice(0, 48)}" ` +
          `kontrol=${audit.buttonsNoName + audit.linksNoName + audit.inputsNoLabel} ` +
          `overflow=${audit.horizontalOverflow ? "ya" : "tidak"}` +
          (failures.length ? `\n    ${failures.join("\n    ")}` : ""),
      );
    }

    const reportPath = args.report ?? join(args.out, "cdp-audit.json");
    mkdirSync(dirname(reportPath), { recursive: true });
    writeFileSync(reportPath, `${JSON.stringify(results, null, 2)}\n`, "utf-8");

    const failed = results.filter((result) => result.failures.length > 0);
    console.log(`\nLaporan: ${reportPath}`);
    console.log(`Tangkapan layar: ${args.out}`);
    if (failed.length > 0) {
      console.error(`${failed.length} dari ${results.length} halaman GAGAL audit.`);
      process.exitCode = 1;
    } else {
      console.log(`Semua ${results.length} halaman LULUS audit CDP.`);
    }
  } finally {
    if (client && !args.keepOpen) {
      client.close();
    }
    if (!args.keepOpen) {
      browser.kill();
      await sleep(300);
      try {
        rmSync(profileDir, { recursive: true, force: true });
      } catch {
        // Profil sementara boleh tertinggal bila peramban masih mengunci berkas.
      }
    }
  }
}

main().catch((error) => {
  console.error(error);
  process.exit(1);
});
