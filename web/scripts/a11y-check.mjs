#!/usr/bin/env node
/**
 * Pemeriksaan aksesibilitas statis Dexter (tanpa dependensi npm baru).
 *
 * Skrip ini bukan pengganti uji pembaca layar atau audit otomatis berbasis
 * peramban. Ia menangkap kesalahan umum yang pasti di sumber:
 * - index.html: bahasa, judul, viewport, deskripsi.
 * - halaman: memiliki heading tingkat satu (PageHeader atau <h1>).
 * - <img> wajib alt; <svg> wajib aria-hidden atau role="img" + aria-label.
 * - <button> dan <a> wajib punya atribut/teks yang dapat dibaca.
 * - kontrol formulir wajib memiliki label (membungkus, htmlFor, atau aria-*).
 * - CSS wajib menyediakan :focus-visible, sr-only, dan prefers-reduced-motion.
 *
 * Pemakaian: node scripts/a11y-check.mjs [--root ..]
 */

import { readdirSync, readFileSync, statSync } from "node:fs";
import { dirname, extname, join, relative, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const scriptDir = dirname(fileURLToPath(import.meta.url));
const args = process.argv.slice(2);
const rootIndex = args.indexOf("--root");
const webRoot = resolve(rootIndex >= 0 && args[rootIndex + 1] ? args[rootIndex + 1] : join(scriptDir, ".."));
const srcRoot = join(webRoot, "src");

function walk(dir) {
  const out = [];
  for (const entry of readdirSync(dir)) {
    const full = join(dir, entry);
    if (statSync(full).isDirectory()) {
      out.push(...walk(full));
    } else {
      out.push(full);
    }
  }
  return out;
}

const issues = [];
function fail(file, message) {
  issues.push(`${relative(webRoot, file).replaceAll("\\", "/")}: ${message}`);
}

/** Ambil tag pembuka/penutup JSX dengan pelacakan kurawal, kutip, dan template. */
function extractTags(source) {
  const tags = [];
  const length = source.length;
  for (let i = 0; i < length; i += 1) {
    if (source[i] !== "<") {
      continue;
    }
    const next = source[i + 1] ?? "";
    const prev = i > 0 ? source[i - 1] : "\n";

    if (next === "/") {
      let j = i + 2;
      while (j < length && /[A-Za-z0-9]/.test(source[j])) {
        j += 1;
      }
      if (!/[A-Za-z]/.test(next ? source[i + 2] ?? "" : "")) {
        continue;
      }
      const closeIndex = source.indexOf(">", j);
      if (closeIndex < 0) {
        break;
      }
      tags.push({
        type: "close",
        name: source.slice(i + 2, j).toLowerCase(),
        start: i,
        end: closeIndex + 1,
      });
      i = closeIndex;
      continue;
    }

    if (!/[A-Za-z]/.test(next)) {
      continue;
    }
    // Lewati generik TypeScript seperti useState<Foo>, Array<Bar>, useRef<T>.
    if (/[A-Za-z0-9_$)\]]/.test(prev)) {
      continue;
    }

    let j = i + 1;
    let braces = 0;
    let quote = null;
    while (j < length) {
      const ch = source[j];
      if (quote) {
        if (ch === "\\") {
          j += 2;
          continue;
        }
        if (ch === quote) {
          quote = null;
        }
        j += 1;
        continue;
      }
      if (ch === '"' || ch === "'" || ch === "`") {
        quote = ch;
        j += 1;
        continue;
      }
      if (ch === "{") {
        braces += 1;
        j += 1;
        continue;
      }
      if (ch === "}") {
        braces = Math.max(0, braces - 1);
        j += 1;
        continue;
      }
      if (ch === ">" && braces === 0) {
        break;
      }
      j += 1;
    }
    if (j >= length) {
      break;
    }
    const raw = source.slice(i, j + 1);
    const nameMatch = raw.match(/^<([A-Za-z][\w.]*)/);
    if (!nameMatch) {
      continue;
    }
    tags.push({
      type: "open",
      name: nameMatch[1],
      lowerName: nameMatch[1].toLowerCase(),
      raw,
      selfClosing: /\/\s*>$/.test(raw),
      start: i,
      end: j + 1,
    });
    i = j;
  }
  return tags;
}

function hasAttr(raw, name) {
  const escaped = name.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  return new RegExp(`(?:^|\\s)${escaped}\\s*=`, "i").test(raw);
}

function staticAttr(raw, name) {
  const escaped = name.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  const match = raw.match(
    new RegExp(`(?:^|\\s)${escaped}\\s*=\\s*["']([^"']*)["']`, "i"),
  );
  return match ? match[1] : null;
}

function accessibleContent(source, start, closingTag) {
  const end = source.indexOf(closingTag, start);
  if (end < 0) {
    return false;
  }
  const content = source
    .slice(start, end)
    .replace(/\{\s*\/\*[\s\S]*?\*\/\s*\}/g, "")
    .trim();
  return content.length > 0;
}

function checkTsx(file) {
  const source = readFileSync(file, "utf-8");
  const tags = extractTags(source);
  const labelFor = new Set();
  for (const tag of tags) {
    if (tag.lowerName === "label") {
      const target = staticAttr(tag.raw, "htmlFor");
      if (target) {
        labelFor.add(target);
      }
    }
  }

  let labelDepth = 0;
  for (const tag of tags) {
    if (tag.type === "close") {
      if (tag.name === "label" && labelDepth > 0) {
        labelDepth -= 1;
      }
      continue;
    }
    const raw = tag.raw;
    const name = tag.lowerName;
    if (name === "label" && !tag.selfClosing) {
      labelDepth += 1;
    }

    if (name === "img" && !hasAttr(raw, "alt")) {
      fail(file, `<img> tanpa atribut alt (${raw.slice(0, 80)}…)`);
    }

    if (name === "svg") {
      const hidden = staticAttr(raw, "aria-hidden") === "true";
      const labelled = hasAttr(raw, "role") && hasAttr(raw, "aria-label");
      if (!hidden && !labelled) {
        fail(file, `<svg> harus aria-hidden="true" atau role="img" + aria-label`);
      }
    }

    if (name === "button") {
      if (!hasAttr(raw, "type")) {
        fail(file, `<button> tanpa type="button/submit/reset"`);
      }
      const named =
        hasAttr(raw, "aria-label") ||
        hasAttr(raw, "aria-labelledby") ||
        accessibleContent(source, tag.end, "</button>");
      if (!named) {
        fail(file, `<button> tanpa nama aksesibel (teks atau aria-label)`);
      }
    }

    if (name === "a") {
      if (!hasAttr(raw, "href")) {
        fail(file, `<a> tanpa href`);
      }
      const named =
        hasAttr(raw, "aria-label") ||
        hasAttr(raw, "aria-labelledby") ||
        accessibleContent(source, tag.end, "</a>");
      if (!named) {
        fail(file, `<a> tanpa teks atau aria-label`);
      }
    }

    if (name === "input" || name === "select" || name === "textarea") {
      if (name === "input") {
        const type = staticAttr(raw, "type") ?? "text";
        if (["hidden", "submit", "button", "reset"].includes(type)) {
          continue;
        }
      }
      const id = staticAttr(raw, "id");
      const labelled =
        hasAttr(raw, "aria-label") ||
        hasAttr(raw, "aria-labelledby") ||
        (id !== null && labelFor.has(id)) ||
        labelDepth > 0;
      if (!labelled) {
        fail(
          file,
          `<${name}> tanpa label yang terhubung (membungkus <label>, htmlFor+id, atau aria-label)`,
        );
      }
    }
  }
}

function checkHtml() {
  const file = join(webRoot, "index.html");
  const html = readFileSync(file, "utf-8");
  if (!/<html[^>]*\blang\s*=\s*["'][^"']+["']/i.test(html)) {
    fail(file, "<html> tanpa atribut lang");
  }
  if (!/<title>\s*[^<\s][^<]*<\/title>/i.test(html)) {
    fail(file, "tidak ada <title> yang cukup");
  }
  if (!/<meta[^>]*name\s*=\s*["']viewport["']/i.test(html)) {
    fail(file, "tidak ada meta viewport");
  }
  if (!/<meta[^>]*name\s*=\s*["']description["']/i.test(html)) {
    fail(file, "tidak ada meta description");
  }
}

function checkCss() {
  const cssFiles = [join(webRoot, "index.html")];
  const stylesDir = join(webRoot, "src", "styles");
  cssFiles.push(join(webRoot, "src", "styles.css"));
  try {
    for (const name of readdirSync(stylesDir)) {
      if (name.endsWith(".css")) {
        cssFiles.push(join(stylesDir, name));
      }
    }
  } catch {
    // Direktori styles bisa tidak ada pada proyek lain; cukup styles.css.
  }
  const allCss = cssFiles
    .filter((file) => extname(file) === ".css")
    .map((file) => readFileSync(file, "utf-8"))
    .join("\n");
  if (!/:focus-visible/.test(allCss)) {
    fail(join(webRoot, "src"), "CSS tidak memiliki aturan :focus-visible");
  }
  if (!/prefers-reduced-motion/.test(allCss)) {
    fail(join(webRoot, "src"), "CSS tidak menghormati prefers-reduced-motion");
  }
  if (!/\.sr-only\b/.test(allCss)) {
    fail(join(webRoot, "src"), "CSS tidak memiliki utilitas .sr-only");
  }
}

function checkPages(files) {
  const pagesDir = join(webRoot, "src", "pages");
  const pages = files.filter(
    (file) =>
      dirname(file) === pagesDir &&
      file.endsWith(".tsx") &&
      !file.endsWith(".test.tsx") &&
      !file.endsWith("Layout.tsx"),
  );
  for (const file of pages) {
    const source = readFileSync(file, "utf-8");
    if (!/<PageHeader\b|<h1\b/.test(source)) {
      fail(file, "halaman tidak memiliki heading utama (PageHeader atau <h1>)");
    }
  }
}

const files = walk(srcRoot);
const tsxFiles = files.filter((file) => file.endsWith(".tsx") && !file.endsWith(".test.tsx"));

checkHtml();
checkCss();
checkPages(files);
for (const file of tsxFiles) {
  checkTsx(file);
}

if (issues.length > 0) {
  console.error(`Pemeriksaan aksesibilitas statis GAGAL (${issues.length} temuan):`);
  for (const issue of issues) {
    console.error(`  - ${issue}`);
  }
  process.exit(1);
}

console.log(
  `Pemeriksaan aksesibilitas statis LULUS: ${tsxFiles.length} berkas TSX, ` +
    "index.html, dan CSS diperiksa.",
);
