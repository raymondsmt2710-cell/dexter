# Peningkatan UI/UX Dexter - Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Membuat frontend Dexter terstruktur dan lebih indah: sistem visual terpadu (token + komponen), shell dengan navigasi berkelompok, Beranda sebagai alur terpandu, dan migrasi seluruh halaman (termasuk viewer 3D) ke pola yang sama, tanpa mengubah backend/API/teks keinsinyuran.

**Architecture:** `web/src/styles.css` menjadi pintu masuk yang mengimpor `web/src/styles/{tokens,base,layout,components,pages}.css`. Komponen kecil bersama: `PageHeader`, `Alert`, `StatusBadge` (`web/src/components/`), konfigurasi navigasi murni (`web/src/navigation.ts`) dengan tes Vitest, dan `hooks` internal di `Layout.tsx` untuk menu desktop/mobile. Semua halaman dimigrasikan ke `PageHeader` dan kelas komponen bersama. Tidak ada dependensi baru.

**Tech Stack:** React 19, React Router 6, Vite 6, TypeScript 5.9, Vitest 5, CSS biasa. Tes render memakai `react-dom/server` (`renderToStaticMarkup`) tanpa jsdom/testing-library.

**Spec:** `docs/superpowers/specs/2026-12-27-dexter-ui-ux-redesign-design.md`

## Global Constraints

- Tidak ada perubahan backend, API, skema database, atau isi data. Tes Python/mypy/ruff tetap lulus (tidak disentuh).
- Tidak ada dependensi baru. Tidak ada font/ikon eksternal; aset tetap lokal.
- Semua fitur Fase 1-3 dipertahankan: rute dan perilaku tidak berubah; teks disclaimer, label "perkiraan awal", status SNI, dan catatan keinsinyuran tidak diubah maknanya.
- Viewer 3D `/analisis` tetap di luar `Layout`, header/footer internalnya tidak diubah, teks "StructCollapse AI" dan disclaimer di `App.tsx`/panel viewer dipertahankan apa adanya. Hanya warna/panel/kontrol/tipografi yang diselaraskan ke token.
- Setiap halaman wajib memakai `PageHeader` (satu `<h1>` per halaman) dan kelas komponen bersama.
- Fokus keyboard selalu terlihat; `prefers-reduced-motion` dihormati; lebar 320 px rapi (tanpa gulir horizontal).
- Untuk tes render komponen: bungkus dengan `MemoryRouter`; jangan render komponen yang memakai `useAuth()` tanpa `AuthProvider`; komponen yang memanggil API saat mount (mis. `Home` tidak, `Layout` memakai `useAuth`) -> tes render hanya untuk komponen murni (`PageHeader`, `Alert`, `StatusBadge`, `NavMenu` bila dipisah). `renderToStaticMarkup` tidak menjalankan `useEffect`.
- Satu commit per tugas; jalankan `npm test` dan `npm run build` (tsc + vite) sebelum commit; rebuild `web/dist` dan smoke HTTP sebelum klaim selesai.
- Git: branch kerja `ui-ux-redesign` (sudah dibuat dari `main` setelah merge Fase 3 `34fa4a4`). Jangan push sampai pengguna mengonfirmasi.
- PowerShell: gunakan `Get-Content -Encoding UTF8` untuk membaca berkas berisi karakter non-ASCII; tulis berkas UTF-8.

## File Map

- `web/src/styles.css` (pintu masuk; hanya `@import`).
- `web/src/styles/tokens.css`, `base.css`, `layout.css`, `components.css`, `pages.css` (baru).
- `web/src/navigation.ts` + `web/src/navigation.test.ts` (baru).
- `web/src/components/PageHeader.tsx`, `Alert.tsx`, `StatusBadge.tsx` + tes render `web/src/components/components.test.tsx` (baru).
- `web/src/pages/Layout.tsx` (ditulis ulang: skip-link, header dua baris, menu grup desktop, menu lipat ponsel, footer).
- `web/src/pages/Home.tsx` (ditulis ulang: hero + alur 5 langkah + alat hitung + belajar).
- `web/src/pages/{Tanah,Material,Gaya,GayaDetail,Rekomendasi}.tsx` (migrasi header/komponen).
- `web/src/pages/{ProjectForm,ProjectDetail,Calculator,Estimate,Rab,Report,Guide,GuideDetail,Standards,Consult,About,Login,Register,NotFound}.tsx` (migrasi header/komponen).
- `web/src/App.tsx` (hanya kelas/token viewer 3D; teks tidak diubah).
- `web/index.html` (judul + meta description Dexter).
- `docs/superpowers/notes/2026-12-27-ui-ux-redesign-notes.md` (catatan perubahan untuk pengguna).

## Konvensi kelas komponen bersama (dipakai semua tugas)

- Page header: `PageHeader` merender `<header class="page-header">` berisi `<p class="eyebrow">`, `<h1>`, `<p class="lede">` (opsional), `<div class="page-header-notes">` (opsional; berisi disclaimer/catatan), `<div class="page-header-actions">` (opsional; tautan/aksi). Prop: `eyebrow: string; title: string; lede?: string; notes?: ReactNode; actions?: ReactNode; className?: string;` (default `page-header`; halaman lebar menambahkan `page-header-wide` tidak perlu - lebar diatur `.dexter-page-wide`).
- Alert: `Alert` merender `<div class="alert" role="alert"><strong>{title}.</strong> {children}</div>`; prop `title?: string` (default `"Perhatian"`), `children: ReactNode`.
- Status badge: `StatusBadge` merender `<span class={"status-badge status-badge-" + tone}>`; prop `tone: "ok" | "warn" | "danger" | "neutral" | "info"`, `children`. Kelas lama `tanah-status tanah-status-*` tetap dipertahankan sebagai alias (lihat Task 2 `components.css`) agar tidak ada regresi.
- Tombol: `button` = tombol utama; `.button-secondary` = sekunder; `.dexter-button` (tautan utama) tetap ada; `.button-quiet` = tautan/aksi tenang.
- Field: `.field` (label + control + hint/error) - label tetap `<label><span>..</span><input/>...</label>` sesuai pola yang ada; tambahan `aria-invalid` di field Fase 3 bila error ada.

## Task 1: Layer CSS bertoken + gerbang impor

**Files:**
- Modify: `web/src/styles.css` (dijadikan pintu masuk `@import`)
- Create: `web/src/styles/tokens.css`, `base.css`, `layout.css`, `components.css`, `pages.css`
- Test: `web/src/architecture.test.ts` (baru, memeriksa struktur & isi CSS)

- [ ] **Step 1: Tulis tes arsitektur CSS yang gagal**

`web/src/architecture.test.ts`:

```ts
import { readFileSync, existsSync } from "node:fs";
import { resolve } from "node:path";

import { describe, expect, it } from "vitest";

const src = resolve(__dirname);
const read = (path: string) => readFileSync(resolve(src, path), "utf-8");

describe("struktur CSS Dexter", () => {
  it("styles.css mengimpor lima bagian styles/", () => {
    const entry = read("styles.css");
    for (const part of ["tokens", "base", "layout", "components", "pages"]) {
      expect(entry).toContain(`@import "./styles/${part}.css"`);
    }
    expect(entry.replace(/@import[^;]+;/g, "").trim()).toBe("");
  });

  it("berkas bagian ada dan memuat token inti", () => {
    for (const part of ["tokens", "base", "layout", "components", "pages"]) {
      expect(existsSync(resolve(src, "styles", `${part}.css`))).toBe(true);
    }
    const tokens = read("styles/tokens.css");
    for (const token of [
      "--surface-1",
      "--surface-2",
      "--surface-3",
      "--border-strong",
      "--text-soft",
      "--success",
      "--content-max",
      "--content-wide",
      "--radius-lg",
      "--shadow-1",
      "--text-3xl",
      "--space-3",
    ]) {
      expect(tokens).toContain(token);
    }
    expect(tokens).toContain("--bg:");
  });

  it("base.css menghormati reduced motion dan punya fokus terlihat", () => {
    const base = read("styles/base.css");
    expect(base).toContain("prefers-reduced-motion");
    expect(base).toContain(":focus-visible");
    expect(base).toContain("skip-link");
  });

  it("layout.css memuat shell, navigasi grup, menu ponsel, footer", () => {
    const layout = read("styles/layout.css");
    for (const cls of [
      ".app-shell",
      ".site-header",
      ".nav-group",
      ".nav-panel",
      ".nav-toggle",
      ".mobile-nav",
      ".app-footer",
      ".dexter-page-wide",
    ]) {
      expect(layout).toContain(cls);
    }
  });

  it("components.css memuat komponen bersama dan alias tanah-status", () => {
    const components = read("styles/components.css");
    for (const cls of [
      ".page-header",
      ".panel",
      ".dexter-card",
      ".status-badge",
      ".tanah-status",
      ".dexter-table",
      ".alert",
      ".dexter-form",
      ".field-error",
    ]) {
      expect(components).toContain(cls);
    }
  });
});
```

Catatan: `__dirname` tidak tersedia di ESM Vite; pakai `import.meta.dirname` (Node 20.11+, proyek memakai Node 26) - jika `import.meta.dirname` bermasalah di Vitest, pakai `fileURLToPath(new URL(".", import.meta.url))`. Pastikan tes gagal karena berkas `styles/` belum ada / `styles.css` belum mengimpor.

- [ ] **Step 2: Jalankan tes untuk memastikan gagal**

`cd web; npm test -- --run src/architecture.test.ts` -> gagal (`styles.css` belum `@import`).

- [ ] **Step 3: Buat berkas token dan base**

`web/src/styles/tokens.css` (isi lengkap; pertahankan nilai lama yang sudah dipakai, tambah token baru):

```css
/* Token visual Dexter: warna, tipografi, jarak, bentuk, bayangan. */
:root {
  color-scheme: dark;
  font-family: "Segoe UI", system-ui, -apple-system, sans-serif;

  /* Permukaan */
  --bg: #0b1120;
  --bg-elevated: #0f172a;
  --surface-1: #111c2f;
  --surface-2: #16233a;
  --surface-3: #1c2a42;
  --surface-input: #0b1526;
  --border: #24344f;
  --border-strong: #33476a;

  /* Teks */
  --text: #e2e8f0;
  --text-strong: #f8fafc;
  --text-muted: #94a3b8;
  --text-soft: #7c8aa3;

  /* Aksen dan status */
  --accent: #38bdf8;
  --accent-strong: #0ea5e9;
  --accent-soft: rgba(56, 189, 248, 0.12);
  --teal: #2dd4bf;
  --teal-soft: rgba(45, 212, 191, 0.12);
  --amber: #f59e0b;
  --amber-soft: rgba(245, 158, 11, 0.12);
  --danger: #f87171;
  --danger-soft: rgba(248, 113, 113, 0.14);
  --success: #4ade80;
  --success-soft: rgba(74, 222, 128, 0.12);

  /* Alias kompatibilitas */
  --panel: var(--surface-1);
  --panel-strong: var(--surface-2);
  --muted: var(--text-muted);

  /* Tipografi */
  --text-xs: 0.74rem;
  --text-sm: 0.85rem;
  --text-md: 0.95rem;
  --text-lg: 1.1rem;
  --text-xl: clamp(1.3rem, 2.4vw, 1.65rem);
  --text-2xl: clamp(1.6rem, 3.2vw, 2.15rem);
  --text-3xl: clamp(2rem, 4.6vw, 3.2rem);
  --leading-tight: 1.2;
  --leading-normal: 1.55;
  --leading-relaxed: 1.65;

  /* Jarak */
  --space-1: 0.25rem;
  --space-2: 0.5rem;
  --space-3: 0.75rem;
  --space-4: 1rem;
  --space-5: 1.25rem;
  --space-6: 1.5rem;
  --space-8: 2rem;
  --space-10: 2.5rem;
  --space-12: 3rem;

  /* Lebar konten */
  --content-max: 920px;
  --content-wide: 1180px;

  /* Bentuk */
  --radius-sm: 0.5rem;
  --radius-md: 0.8rem;
  --radius-lg: 1rem;
  --radius-pill: 999px;

  /* Bayangan */
  --shadow-1: 0 8px 24px rgba(2, 8, 23, 0.24);
  --shadow-2: 0 20px 50px rgba(2, 8, 23, 0.32);

  /* Gerak */
  --transition-fast: 120ms ease;
  --transition-base: 180ms ease;
}
```

`web/src/styles/base.css`:

```css
/* Reset, elemen dasar, fokus, aksesibilitas. */
* {
  box-sizing: border-box;
}

html {
  min-width: 320px;
  background:
    radial-gradient(circle at 15% 0%, rgba(14, 165, 233, 0.13), transparent 32rem),
    radial-gradient(circle at 90% 10%, rgba(45, 212, 191, 0.08), transparent 28rem),
    var(--bg);
}

body {
  margin: 0;
  min-width: 320px;
  min-height: 100vh;
  background: transparent;
  color: var(--text);
  font-size: 1rem;
  line-height: var(--leading-normal);
}

h1, h2, h3, h4 {
  color: var(--text-strong);
  line-height: var(--leading-tight);
  letter-spacing: -0.02em;
}

a {
  color: var(--accent);
  text-underline-offset: 0.15em;
}

a:hover {
  color: #7dd3fc;
}

p {
  margin: 0;
}

button, input, select, textarea {
  font: inherit;
}

button {
  border: 0;
  border-radius: var(--radius-md);
  padding: 0.75rem 1rem;
  background: linear-gradient(180deg, var(--accent), var(--accent-strong));
  color: #04111f;
  font-weight: 700;
  cursor: pointer;
  transition: transform var(--transition-fast), filter var(--transition-fast), opacity var(--transition-fast);
}

button:hover:not(:disabled) {
  filter: brightness(1.08);
  transform: translateY(-1px);
}

button:disabled {
  cursor: not-allowed;
  opacity: 0.55;
}

button.button-secondary {
  background: var(--surface-3);
  color: var(--text);
  border: 1px solid var(--border);
}

input, select, textarea {
  width: 100%;
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  padding: 0.55rem 0.65rem;
  background: var(--surface-input);
  color: var(--text);
  transition: border-color var(--transition-fast);
}

input:hover, select:hover, textarea:hover {
  border-color: var(--border-strong);
}

:focus-visible {
  outline: 2px solid var(--accent);
  outline-offset: 2px;
}

input:focus-visible, select:focus-visible, textarea:focus-visible {
  outline-offset: 1px;
}

.eyebrow {
  margin: 0;
  color: var(--accent);
  font-size: var(--text-xs);
  font-weight: 800;
  letter-spacing: 0.14em;
  text-transform: uppercase;
}

.lede {
  max-width: 68ch;
  margin: 0;
  color: var(--text-muted);
  line-height: var(--leading-relaxed);
}

.sr-only {
  position: absolute;
  width: 1px;
  height: 1px;
  padding: 0;
  margin: -1px;
  overflow: hidden;
  clip: rect(0, 0, 0, 0);
  white-space: nowrap;
  border: 0;
}

.skip-link {
  position: absolute;
  left: var(--space-4);
  top: -100%;
  z-index: 100;
  padding: 0.6rem 0.9rem;
  border-radius: var(--radius-sm);
  background: var(--accent);
  color: #04111f;
  font-weight: 700;
  text-decoration: none;
}

.skip-link:focus {
  top: var(--space-4);
}

.field-invalid input,
.field-invalid select,
.field-invalid textarea {
  border-color: var(--danger);
}

.field-error {
  color: #fca5a5;
  font-size: var(--text-xs);
  font-weight: 600;
  line-height: 1.3;
}

@media (prefers-reduced-motion: reduce) {
  *,
  *::before,
  *::after {
    animation-duration: 0.01ms !important;
    animation-iteration-count: 1 !important;
    transition-duration: 0.01ms !important;
    scroll-behavior: auto !important;
  }

  button:hover:not(:disabled) {
    transform: none;
  }
}
```

- [ ] **Step 4: Buat layout.css, components.css, pages.css hasil pemindahan**

Pindahkan blok CSS lama dari `web/src/styles.css` ke berkas yang tepat **tanpa mengubah perilaku** (semua kelas lama tetap ada):

- `layout.css`: `.app-shell`, `.app-header`, `.header-status`, `.version`, `.workspace`, `.dexter-header`, `.dexter-brand-link`, `.dexter-nav`, `.dexter-nav-link`, `.dexter-account`, `.dexter-account-name`, `.dexter-main`, `.dexter-page`, `.dexter-page-wide`, `.app-footer`, `.footer-note`, `.dexter-hero` (dipertahankan sebagai alias; lihat bawah), `.tanah-layout`, `.tanah-form-column`, `.tanah-map-column`, `.gaya-detail-layout`, `.rekomendasi-grid`, `.dexter-menu`, `.dexter-form` grid, serta semua `@media` yang bersesuaian.
- `components.css`: tombol (`.dexter-button`, `.dexter-button-secondary`, `.dexter-link-button`, `.button-secondary`, `.button-quiet`), `.alert`, `.status-pill`, `.status-ok`, `.status-warn`, `.status-badge` (baru) + alias `.tanah-status*`, `.dexter-card` + isinya, `.panel` + `.panel-heading`, `.dexter-table` + `.dexter-table-wrap` + `.dexter-price-table`, `.dexter-list` + `.dexter-list-item`, `.dexter-form` + label/input + `.dexter-form-full` + `.dexter-checkbox`, `.dexter-fieldset*`, `.dexter-summary`, `.dexter-inline-field`, `.dexter-disclaimer`, `.disclaimer`, `.dexter-calculator`, `.report-actions`, `.project-links`, `.auth-actions`.
- `pages.css`: `.tanah-*`, `.hasil-skrining`, `.material-*`, `.gaya-*`, `.pref-*`, `.rekomendasi-*`, `.rab-total`, `.guide-figure`, serta bagian viewer 3D (`.control-*`, `.toggle-row`, `.viewer-*`, `.legend-*`, `.results-*`, `.summary-*`, `.table-*`, `.notes-card`).

Tambahkan ke `components.css` komponen baru:

```css
.page-header {
  display: flex;
  flex-direction: column;
  gap: var(--space-3);
  padding: var(--space-6);
  border: 1px solid var(--border);
  border-radius: var(--radius-lg);
  background:
    radial-gradient(circle at 100% 0%, rgba(56, 189, 248, 0.08), transparent 18rem),
    linear-gradient(180deg, var(--surface-2), var(--surface-1));
  box-shadow: var(--shadow-1);
}

.page-header h1 {
  margin: 0;
  font-size: var(--text-2xl);
}

.page-header-notes {
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
}

.page-header-actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--space-3);
}

/* Alias .dexter-hero agar halaman yang belum/masih memakai kelas lama tetap seragam. */
.dexter-hero {
  display: flex;
  flex-direction: column;
  gap: var(--space-3);
  padding: var(--space-5);
  background: var(--surface-1);
  border: 1px solid var(--border);
  border-radius: var(--radius-lg);
}

.dexter-hero h2,
.dexter-hero h3 {
  margin: 0;
  font-size: var(--text-xl);
  line-height: var(--leading-tight);
}

.status-badge {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  padding: 0.2rem 0.6rem;
  border: 1px solid var(--border);
  border-radius: var(--radius-pill);
  font-size: var(--text-xs);
  font-weight: 700;
  line-height: 1.4;
  white-space: nowrap;
}

.status-badge-ok { color: #86efac; border-color: rgba(134, 239, 172, 0.4); background: var(--success-soft); }
.status-badge-warn { color: #fcd34d; border-color: rgba(252, 211, 77, 0.4); background: var(--amber-soft); }
.status-badge-danger { color: #fca5a5; border-color: rgba(248, 113, 113, 0.45); background: var(--danger-soft); }
.status-badge-info { color: var(--accent); border-color: rgba(56, 189, 248, 0.35); background: var(--accent-soft); }
.status-badge-neutral { color: var(--text-muted); }

.button-quiet {
  background: none;
  border: 0;
  padding: 0;
  color: var(--accent);
  font-weight: 600;
  text-decoration: underline;
  text-underline-offset: 0.15em;
}
```

Lalu buat `web/src/styles.css`:

```css
@import "./styles/tokens.css";
@import "./styles/base.css";
@import "./styles/layout.css";
@import "./styles/components.css";
@import "./styles/pages.css";
```

Hapus aturan lama duplikat dari `styles.css` setelah dipindah; pastikan tidak ada kelas yang hilang (grep nama kelas dari semua `.tsx` dan cek masih ada di salah satu berkas di `web/src/styles/`). Aturan `@media` yang memuat kelas dari beberapa bagian boleh diletakkan di bagian yang memiliki kelas utamanya.

- [ ] **Step 5: Jalankan tes + build**

`cd web; npm test` (semua tes termasuk `architecture.test.ts` lulus), `npm run build` berhasil. Periksa tidak ada kelas TSX yang menu tak punya aturan: skrip cepat `grep -o 'className="[^"]*"'` vs isi `styles/`.

- [ ] **Step 6: Commit**

```bash
git add web/src/styles.css web/src/styles web/src/architecture.test.ts
git commit -m "refactor(ui): pecah styles.css menjadi token dan bagian komponen"
```

## Task 2: Konfigurasi navigasi murni + tes

**Files:**
- Create: `web/src/navigation.ts`, `web/src/navigation.test.ts`

- [ ] **Step 1: Tulis tes yang gagal**

`web/src/navigation.test.ts`:

```ts
import { describe, expect, it } from "vitest";

import {
  NAV_GROUPS,
  isNavLinkActive,
  semuaTautanNavigasi,
} from "./navigation";

describe("navigasi Dexter", () => {
  it("memiliki tiga grup menu dengan tautan yang benar", () => {
    expect(NAV_GROUPS.map((g) => g.label)).toEqual(["Rencana", "Hitung", "Belajar"]);
    const byGroup = Object.fromEntries(
      NAV_GROUPS.map((g) => [g.label, g.items.map((i) => i.to)]),
    );
    expect(byGroup.Rencana).toEqual(["/proyek", "/tanah", "/material", "/gaya", "/rekomendasi"]);
    expect(byGroup.Hitung).toEqual(["/kalkulator", "/estimasi", "/rab", "/laporan"]);
    expect(byGroup.Belajar).toEqual(["/panduan", "/standar", "/konsultasi", "/tentang"]);
  });

  it("semua tautan unik dan Beranda terpisah", () => {
    const semua = semuaTautanNavigasi().map((i) => i.to);
    expect(new Set(semua).size).toBe(semua.length);
    expect(semua).toContain("/");
    expect(semua).not.toContain("/analisis");
  });

  it("isNavLinkActive menandai halaman dan sub-rute", () => {
    expect(isNavLinkActive("/", "/")).toBe(true);
    expect(isNavLinkActive("/tanah", "/tanah")).toBe(true);
    expect(isNavLinkActive("/gaya/joglo", "/gaya")).toBe(true);
    expect(isNavLinkActive("/gaya", "/material")).toBe(false);
    expect(isNavLinkActive("/", "/proyek")).toBe(false);
    expect(isNavLinkActive("/gaya-lain", "/gaya")).toBe(false);
  });
});
```

- [ ] **Step 2: Jalankan tes (gagal)**

`cd web; npm test -- --run src/navigation.test.ts`.

- [ ] **Step 3: Implementasi `web/src/navigation.ts`**

```ts
export interface NavItem {
  to: string;
  label: string;
}

export interface NavGroup {
  id: string;
  label: string;
  items: NavItem[];
}

export const HOME_LINK: NavItem = { to: "/", label: "Beranda" };

export const NAV_GROUPS: NavGroup[] = [
  {
    id: "rencana",
    label: "Rencana",
    items: [
      { to: "/proyek", label: "Proyek" },
      { to: "/tanah", label: "Tanah" },
      { to: "/material", label: "Material" },
      { to: "/gaya", label: "Gaya" },
      { to: "/rekomendasi", label: "Rekomendasi" },
    ],
  },
  {
    id: "hitung",
    label: "Hitung",
    items: [
      { to: "/kalkulator", label: "Kalkulator" },
      { to: "/estimasi", label: "Estimasi" },
      { to: "/rab", label: "RAB" },
      { to: "/laporan", label: "Laporan" },
    ],
  },
  {
    id: "belajar",
    label: "Belajar",
    items: [
      { to: "/panduan", label: "Panduan" },
      { to: "/standar", label: "Standar" },
      { to: "/konsultasi", label: "Konsultasi" },
      { to: "/tentang", label: "Tentang" },
    ],
  },
];

export function semuaTautanNavigasi(): NavItem[] {
  return [HOME_LINK, ...NAV_GROUPS.flatMap((group) => group.items)];
}

export function isNavLinkActive(pathname: string, to: string): boolean {
  if (to === "/") {
    return pathname === "/";
  }
  return pathname === to || pathname.startsWith(`${to}/`);
}
```

- [ ] **Step 4: Jalankan tes, commit**

`cd web; npm test -- --run src/navigation.test.ts` lulus lalu

```bash
git add web/src/navigation.ts web/src/navigation.test.ts
git commit -m "feat(ui): konfigurasi navigasi berkelompok Dexter"
```

## Task 3: Komponen bersama PageHeader, Alert, StatusBadge + tes render

**Files:**
- Create: `web/src/components/PageHeader.tsx`, `Alert.tsx`, `StatusBadge.tsx`, `web/src/components/components.test.tsx`

- [ ] **Step 1: Tulis tes render yang gagal**

`web/src/components/components.test.tsx`:

```tsx
import { renderToStaticMarkup } from "react-dom/server";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it } from "vitest";

import Alert from "./Alert";
import PageHeader from "./PageHeader";
import StatusBadge from "./StatusBadge";

describe("PageHeader", () => {
  it("merender eyebrow, h1, lede, notes, dan actions", () => {
    const html = renderToStaticMarkup(
      <MemoryRouter>
        <PageHeader
          eyebrow="Geologi dan Tanah"
          title="Skrining awal lokasi"
          lede="Deskripsi singkat."
          notes={<p className="dexter-disclaimer">Perkiraan awal.</p>}
          actions={<a href="/material">Lihat material</a>}
        />
      </MemoryRouter>,
    );
    expect(html).toContain('class="page-header"');
    expect(html).toContain('<p class="eyebrow">Geologi dan Tanah</p>');
    expect(html).toContain("<h1>Skrining awal lokasi</h1>");
    expect(html).toContain("Deskripsi singkat.");
    expect(html).toContain("page-header-notes");
    expect(html).toContain("Perkiraan awal.");
    expect(html).toContain("page-header-actions");
  });

  it("menghilangkan notes/actions bila tidak diberikan", () => {
    const html = renderToStaticMarkup(
      <MemoryRouter>
        <PageHeader eyebrow="Tentang" title="Tentang Dexter" />
      </MemoryRouter>,
    );
    expect(html).not.toContain("page-header-notes");
    expect(html).not.toContain("page-header-actions");
    expect(html).not.toContain("lede");
  });
});

describe("Alert", () => {
  it("merender role alert dengan judul bawaan", () => {
    const html = renderToStaticMarkup(<Alert>Server mati</Alert>);
    expect(html).toContain('class="alert"');
    expect(html).toContain('role="alert"');
    expect(html).toContain("<strong>Perhatian.</strong>");
    expect(html).toContain("Server mati");
  });

  it("memakai judul khusus", () => {
    const html = renderToStaticMarkup(<Alert title="Gagal memuat">Detail</Alert>);
    expect(html).toContain("<strong>Gagal memuat.</strong>");
  });
});

describe("StatusBadge", () => {
  it("merender kelas nada dan teks", () => {
    const html = renderToStaticMarkup(
      <StatusBadge tone="warn">Keyakinan rendah</StatusBadge>,
    );
    expect(html).toContain('class="status-badge status-badge-warn"');
    expect(html).toContain("Keyakinan rendah");
  });
});
```

- [ ] **Step 2: Jalankan tes (gagal karena komponen belum ada)**

- [ ] **Step 3: Buat komponen**

`web/src/components/PageHeader.tsx`:

```tsx
import type { ReactNode } from "react";

interface PageHeaderProps {
  eyebrow: string;
  title: string;
  lede?: string;
  notes?: ReactNode;
  actions?: ReactNode;
}

export default function PageHeader({
  eyebrow,
  title,
  lede,
  notes,
  actions,
}: PageHeaderProps) {
  return (
    <header className="page-header">
      <p className="eyebrow">{eyebrow}</p>
      <h1>{title}</h1>
      {lede && <p className="lede">{lede}</p>}
      {notes && <div className="page-header-notes">{notes}</div>}
      {actions && <div className="page-header-actions">{actions}</div>}
    </header>
  );
}
```

`web/src/components/Alert.tsx`:

```tsx
import type { ReactNode } from "react";

interface AlertProps {
  title?: string;
  children: ReactNode;
}

export default function Alert({ title = "Perhatian", children }: AlertProps) {
  return (
    <div className="alert" role="alert">
      <strong>{title}.</strong> {children}
    </div>
  );
}
```

`web/src/components/StatusBadge.tsx`:

```tsx
import type { ReactNode } from "react";

export type StatusTone = "ok" | "warn" | "danger" | "neutral" | "info";

interface StatusBadgeProps {
  tone?: StatusTone;
  children: ReactNode;
}

export default function StatusBadge({ tone = "neutral", children }: StatusBadgeProps) {
  return <span className={`status-badge status-badge-${tone}`}>{children}</span>;
}
```

- [ ] **Step 4: Jalankan tes + build, commit**

```bash
cd web; npm test; npm run build
cd ..
git add web/src/components/PageHeader.tsx web/src/components/Alert.tsx web/src/components/StatusBadge.tsx web/src/components/components.test.tsx
git commit -m "feat(ui): komponen bersama PageHeader, Alert, StatusBadge"
```

## Task 4: Shell baru - Layout dengan navigasi berkelompok dan menu ponsel

**Files:**
- Modify: `web/src/pages/Layout.tsx`
- Modify: `web/src/App.tsx`? Tidak - tidak di tugas ini.
- Test: `web/src/navigation.test.ts` (tambahan tes murni bila ada helper baru)

- [ ] **Step 1: Tambah helper murni + tes (opsional bila logika menu ditulis sebagai fungsi murni)**

Bila menu memakai helper `groupAktif(pathname: string): string | null` di `navigation.ts`:

```ts
export function groupAktif(pathname: string): string | null {
  const found = NAV_GROUPS.find((group) =>
    group.items.some((item) => isNavLinkActive(pathname, item.to)),
  );
  return found ? found.id : null;
}
```

Tambahkan tes: `groupAktif("/gaya/joglo") === "rencana"`, `groupAktif("/laporan") === "hitung"`, `groupAktif("/") === null`.

- [ ] **Step 2: Tulis ulang `web/src/pages/Layout.tsx`**

Pertahankan `DISCLAIMER` dan `footer-note` persis sama. Struktur:

```tsx
import { useEffect, useRef, useState, type ReactNode } from "react";
import { Link, NavLink, useLocation, useNavigate } from "react-router-dom";

import { describeApiError } from "../api";
import { useAuth } from "../auth";
import Alert from "../components/Alert";
import {
  HOME_LINK,
  NAV_GROUPS,
  groupAktif,
  isNavLinkActive,
} from "../navigation";

const DISCLAIMER =
  "Alat bantu analisis awal. Tidak menggantikan perhitungan dan pengesahan " +
  "insinyur sipil bersertifikat. Dexter ditujukan untuk edukasi dan " +
  "perencanaan awal; jangan gunakan hasil ini sebagai satu-satunya dasar " +
  "keputusan desain atau keselamatan bangunan.";
```

(Isi `DISCLAIMER` **sama persis** dengan teks lama.)

Komponen internal:
- `DesktopNav({ pathname })`: `<nav className="site-nav" aria-label="Navigasi utama">` berisi:
  - `<NavLink to="/" end className={...}>Beranda</NavLink>` dengan `isNavLinkActive("/", "/")` untuk kelas aktif.
  - Untuk tiap grup: `<div className="nav-group" ref={ref}>` dengan `<button type="button" className="nav-group-button" aria-expanded={open===group.id} aria-controls={panelId} aria-haspopup="true" onClick={() => setOpen(open===group.id ? null : group.id)} onKeyDown={(e) => e.key === "Escape" && setOpen(null)}>{group.label}<span className="nav-caret" aria-hidden="true">▾</span></button>` dan panel `<div id={panelId} className="nav-panel" hidden={open !== group.id}>` berisi `NavLink` per item (`className={({ isActive }) => ...}` dengan `isActive` cukup karena `NavLink` menganggap `/gaya/joglo` aktif untuk `/gaya` secara default di react-router v6? - `NavLink` v6 aktif bila pathname sama ATAU mulai dengan `to + "/"`; gunakan `className={() => isNavLinkActive(pathname, item.to) ? "nav-panel-link is-active" : "nav-panel-link"}` dari helper murni agar 100% konsisten dengan tes).
  - Klik di luar: `useEffect` dengan `document.addEventListener("mousedown", ...)` menutup `open` bila target bukan di dalam `ref`; Escape menutup dan mengembalikan fokus ke tombol grup; `useEffect` juga reset `open` ke `null` saat `pathname` berubah.
- `MobileNav`: tombol `<button type="button" className="nav-toggle" aria-expanded={open} aria-controls="mobile-nav-panel" aria-label="Menu navigasi" onClick={() => setOpen(!open)}>` berisi ikon hamburger CSS (tiga `<span className="nav-toggle-bar" aria-hidden="true" />` atau teks "Menu"). Panel `<nav id="mobile-nav-panel" className="mobile-nav" hidden={!open} aria-label="Navigasi utama (ponsel)">`: `<NavLink to="/">Beranda</NavLink>` lalu tiap grup `<p className="mobile-nav-group-label">{group.label}</p>` + `<ul>` tautan. Setiap `NavLink` `onClick={() => setOpen(false)}`. `useEffect`: Escape menutup; `pathname` berubah menutup.
- Breakpoint: `.site-nav` disembunyikan `max-width: 900px`; `.nav-toggle` tampil `max-width: 900px` (aturan di `layout.css` Task 1 sudah ada kelasnya; sesuaikan nama `.site-nav` bila belum ada di Task 1 - tambahkan di Task ini di `layout.css`).

Header:

```tsx
<div className="app-shell">
  <a className="skip-link" href="#konten-utama">Lewati ke konten utama</a>
  <header className="site-header">
    <div className="site-header-main">
      <Link to="/" className="dexter-brand-link">
        <span className="eyebrow">Dexter</span>
        <h1>Panduan &amp; Perencanaan Struktur</h1>
      </Link>
      <div className="dexter-account" aria-label="Akun pengguna"> ... sama dengan lama, dengan kelas .button-secondary untuk Keluar ... </div>
    </div>
    <div className="site-header-nav">
      <DesktopNav pathname={pathname} />
      <MobileNav ... />
    </div>
  </header>
  ...
  <main className="dexter-main" id="konten-utama" tabIndex={-1}>{children}</main>
  <footer className="app-footer"> ...sama, teks tidak diubah... </footer>
</div>
```

- Logo/brand: brand `<h1>` di header adalah heading halaman? - Karena setiap halaman kini punya `<h1>` di `PageHeader`, ubah brand menjadi `<span className="dexter-brand-title">Panduan &amp; Perencanaan Struktur</span>` (bukan `<h1>`), agar hanya ada satu `<h1>` per halaman. Ini perubahan markup yang disengaja.
- Logout error tetap memakai `Alert`.

- [ ] **Step 3: Tambahkan CSS shell di `web/src/styles/layout.css`**

Kelas: `.site-header`, `.site-header-main`, `.site-header-nav`, `.site-nav`, `.nav-group`, `.nav-group-button`, `.nav-caret`, `.nav-panel`, `.nav-panel-link`, `.nav-toggle`, `.nav-toggle-bar`, `.mobile-nav`, `.mobile-nav-group-label`, `.mobile-nav-link`, `.dexter-brand-title`; aturan responsif 900px; panel `position: absolute; z-index: 30;` dengan `min-width: 12rem`; tombol navigasi memakai gaya tenang (bukan gradien tombol utama): latar transparan, teks muted, hover `var(--surface-2)`; `.nav-group-button[aria-expanded="true"]` diberi latar `var(--surface-2)` dan teks `var(--text)`; `.nav-panel-link.is-active` disorot `var(--accent-soft)` + teks `var(--text)`. Semua tautan punya `:focus-visible`.

- [ ] **Step 4: Jalankan tes + build, smoke cepat**

`cd web; npm test; npm run build`. Jalankan server (lihat bagian Verifikasi Akhir) dan buka `/` - navigasi grup terlihat; tidak ada error konsol pada build.

- [ ] **Step 5: Commit**

```bash
git add web/src/pages/Layout.tsx web/src/styles/layout.css web/src/navigation.ts web/src/navigation.test.ts
git commit -m "feat(ui): shell Dexter dengan navigasi berkelompok dan menu ponsel"
```

## Task 5: Beranda sebagai alur terpandu

**Files:**
- Modify: `web/src/pages/Home.tsx`
- Modify: `web/src/styles/pages.css` (gaya homepage)

- [ ] **Step 1: Tulis ulang `web/src/pages/Home.tsx`**

Data statis:

```tsx
const LANGKAH: {
  nomor: string;
  judul: string;
  deskripsi: string;
  tautan: { to: string; label: string }[];
}[] = [
  {
    nomor: "01",
    judul: "Data proyek dan lokasi",
    deskripsi:
      "Isi fungsi bangunan, lokasi, luas, dan jumlah lantai untuk melihat komponen yang perlu diperhatikan.",
    tautan: [{ to: "/proyek", label: "Isi data proyek" }],
  },
  {
    nomor: "02",
    judul: "Tanah dan geologi",
    deskripsi:
      "Pilih perkiraan lokasi, catat data uji tanah dan status bahaya dari sumber resmi, lalu lihat skrining pondasi awal.",
    tautan: [{ to: "/tanah", label: "Skrining lokasi dan tanah" }],
  },
  {
    nomor: "03",
    judul: "Material dan gaya",
    deskripsi:
      "Bandingkan tujuh material bangunan dan jelajahi sembilan gaya arsitektur tropis, modern, dan Nusantara.",
    tautan: [
      { to: "/material", label: "Katalog material" },
      { to: "/gaya", label: "Galeri gaya" },
    ],
  },
  {
    nomor: "04",
    judul: "Rekomendasi awal",
    deskripsi:
      "Susun 2-3 opsi struktur, material, gaya, dan estimasi biaya lengkap dengan kelebihan, risiko, data hilang, dan tingkat keyakinan.",
    tautan: [{ to: "/rekomendasi", label: "Susun rekomendasi" }],
  },
  {
    nomor: "05",
    judul: "Biaya dan laporan",
    deskripsi:
      "Hitung volume material, susun RAB per daerah dengan jejak harga, lalu unduh laporan PDF dan Excel.",
    tautan: [
      { to: "/rab", label: "RAB per daerah" },
      { to: "/laporan", label: "Laporan PDF & Excel" },
    ],
  },
];

const ALAT: { to: string; title: string; description: string }[] = [
  { to: "/kalkulator", title: "Kalkulator Material", description: "Volume beton, berat besi, jumlah bata, semen dan pasir dari dimensi Anda, lengkap dengan rumus dan asumsi." },
  { to: "/estimasi", title: "Estimasi", description: "Perkiraan awal volume material beserta rumus dan asumsinya." },
  { to: "/rab", title: "RAB per daerah", description: "Rencana anggaran biaya awal dari estimasi material dan harga satuan berjejak wilayah, sumber, serta tanggal." },
  { to: "/laporan", title: "Laporan PDF & Excel", description: "Unduh laporan proyek berisi data, estimasi material, RAB perkiraan awal, dan disclaimer untuk diperiksa insinyur." },
];

const BELAJAR: { to: string; title: string; description: string }[] = [
  { to: "/panduan", title: "Panduan Struktur", description: "Pondasi, sloof, kolom, balok, pelat, dan rangka atap lengkap dengan rumus, asumsi, dan satuan." },
  { to: "/standar", title: "Standar", description: "Daftar referensi SNI yang dipakai beserta status verifikasinya." },
  { to: "/konsultasi", title: "Konsultasi", description: "Kapan perlu insinyur sipil, dan hal apa saja yang wajib diperiksa." },
  { to: "/tentang", title: "Tentang", description: "Batasan, sumber, dan lisensi Dexter." },
];
```

Struktur:

```tsx
<div className="dexter-page dexter-page-wide home-page">
  <PageHeader
    eyebrow="Dexter"
    title="Belajar dan rencanakan struktur bangunan dengan benar"
    lede="Dexter membantu pemilik rumah, mahasiswa, kontraktor, mandor, dan konsultan kecil memahami komponen struktur, memperkirakan material, lalu menyiapkan laporan awal untuk diperiksa insinyur."
    notes={
      <p className="dexter-disclaimer">
        <strong>Perkiraan awal.</strong> Semua angka di Dexter adalah perkiraan
        awal dan tidak menggantikan perhitungan serta pengesahan insinyur sipil
        bersertifikat.
      </p>
    }
    actions={
      <>
        <Link to="/proyek" className="dexter-button">Mulai dari data proyek</Link>
        <Link to="/rekomendasi" className="dexter-button dexter-button-secondary">Susun rekomendasi awal</Link>
      </>
    }
  />

  <section className="home-section" aria-labelledby="judul-alur">
    <div className="section-heading">
      <p className="eyebrow">Alur perencanaan</p>
      <h2 id="judul-alur">Lima langkah dari data ke laporan</h2>
    </div>
    <ol className="home-steps">
      {LANGKAH.map((item) => (
        <li key={item.nomor} className="home-step">
          <span className="home-step-number" aria-hidden="true">{item.nomor}</span>
          <div className="home-step-body">
            <h3>{item.judul}</h3>
            <p>{item.deskripsi}</p>
            <div className="home-step-links">
              {item.tautan.map((t) => (
                <Link key={t.to} to={t.to} className="home-step-link">{t.label} →</Link>
              ))}
            </div>
          </div>
        </li>
      ))}
    </ol>
  </section>

  <section className="home-section" aria-labelledby="judul-alat">
    <div className="section-heading">
      <p className="eyebrow">Alat hitung</p>
      <h2 id="judul-alat">Hitung volume, biaya, dan laporan</h2>
    </div>
    <div className="home-tools">
      {ALAT.map((item) => (
        <Link key={item.to} to={item.to} className="dexter-card home-tool-card">
          <h3>{item.title}</h3>
          <p>{item.description}</p>
          <span className="card-link-hint" aria-hidden="true">Buka →</span>
        </Link>
      ))}
    </div>
  </section>

  <section className="home-section" aria-labelledby="judul-belajar">
    <div className="section-heading">
      <p className="eyebrow">Belajar dan referensi</p>
      <h2 id="judul-belajar">Pahami sebelum membangun</h2>
    </div>
    <div className="home-learn">
      {BELAJAR.map((item) => (
        <Link key={item.to} to={item.to} className="dexter-card home-learn-card">
          <h3>{item.title}</h3>
          <p>{item.description}</p>
        </Link>
      ))}
    </div>
  </section>

  <p className="home-reminder">
    <strong>Perkiraan awal - wajib diperiksa insinyur.</strong> Semua hasil
    Dexter adalah perkiraan awal; dimensi, tulangan, dan keputusan desain wajib
    dihitung dan disahkan insinyur sipil berwenang.
  </p>
</div>
```

CSS di `pages.css`: `.home-steps` sebagai grid 5 kolom (`repeat(5, minmax(0, 1fr))`) atau daftar vertikal dengan garis langkah; pada `max-width: 1000px` jadi 1 kolom dengan garis kiri `::before`; `.home-step-number` bulat dengan latar `var(--accent-soft)` teks `var(--accent)`; `.home-step` kartu (`.dexter-card`-like) dengan hover border `var(--border-strong)`; `.home-step-link` gaya tautan tegas; `.section-heading h2` ukuran `var(--text-xl)`; `.home-tools` grid `repeat(auto-fit, minmax(min(240px, 100%), 1fr))`; `.home-learn` grid `repeat(auto-fit, minmax(min(200px, 100%), 1fr))`; `.home-reminder` pita `border-left: 3px solid var(--amber)` latar `var(--amber-soft)`.

- [ ] **Step 2: Tes render Home (tanpa efek/API - Home murni)**

Tambahkan ke `web/src/components/components.test.tsx` (atau `web/src/pages/home.test.tsx`):

```tsx
import { renderToStaticMarkup } from "react-dom/server";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it } from "vitest";
import Home from "./Home";

describe("Beranda", () => {
  it("menampilkan lima langkah alur dan tautan utama", () => {
    const html = renderToStaticMarkup(
      <MemoryRouter>
        <Home />
      </MemoryRouter>,
    );
    for (const href of ["/proyek", "/tanah", "/material", "/gaya", "/rekomendasi", "/rab", "/laporan", "/kalkulator", "/estimasi", "/panduan", "/standar", "/konsultasi", "/tentang"]) {
      expect(html).toContain(`href="${href}"`);
    }
    expect((html.match(/class="home-step"/g) ?? []).length).toBe(5);
    expect(html).toContain("Perkiraan awal");
  });
});
```

- [ ] **Step 3: Jalankan tes + build, commit**

```bash
cd web; npm test; npm run build
cd ..
git add web/src/pages/Home.tsx web/src/pages/home.test.tsx web/src/styles/pages.css
git commit -m "feat(ui): beranda sebagai alur perencanaan terpandu"
```

## Task 6: Migrasi halaman Fase 3 (Tanah, Material, Gaya, GayaDetail, Rekomendasi)

**Files:**
- Modify: `web/src/pages/Tanah.tsx`, `Material.tsx`, `Gaya.tsx`, `GayaDetail.tsx`, `Rekomendasi.tsx`
- Modify: `web/src/styles/pages.css` (tambahan kecil)

Untuk setiap halaman: ganti `<div className="dexter-hero">...</div>` header dengan `<PageHeader ... />` (eyebrow/title/lede/notes/actions sama teksnya), ganti `<div className="alert" role="alert"><strong>Perhatian.</strong> {error}</div>` dengan `<Alert>{error}</Alert>`, ganti `<span className="tanah-status tanah-status-...">` dengan `<StatusBadge tone={...}>` (pemetaan: `rendah`/`indikasi_awal` -> `"ok"`? lihat konvensi di bawah), dan pertahankan semua teks, urutan, label, `aria-live`, validasi, dan struktur logika.

Pemetaan tone badge (`Function toneStatus(nilai: string): StatusTone` lokal per halaman atau di modul `web/src/status.ts` dengan tes):

- `"rendah"`, `"indikasi_awal"` -> `"ok"`
- `"sedang"` -> `"warn"`
- `"tinggi"` -> `"danger"`
- `"belum_dicek"`, `"data_tanah_kurang"`, `"rendah_keyakinan"`, lainnya -> `"neutral"`
- keyakinan opsi rekomendasi: `"rendah"` -> `"warn"` (keyakinan rendah bukan hal baik)

Buat `web/src/status.ts` + tes untuk `toneStatusBahaya` dan `toneKeyakinan` (murni).

Detail per halaman:
- **Tanah**: header `PageHeader` (notes = disclaimer lama, actions = dua tautan lama). Form `dexter-form` tetap; bungkus tiap field error: tambah `aria-invalid={Boolean(errors.provinsi)}` dan `aria-describedby` opsional - cukup `aria-invalid` pada field yang punya error. Kartu hasil: `<Alert>` untuk error; kartu bahaya pakai `StatusBadge`; `hasil-skrining` tetap. Sumber resmi panel jadi `.panel table sections`. `section className="panel tanah-layout"` -> `section className="tanah-layout"` dan bungkus tiap kolom dalam `panel`? - **jangan ubah struktur DOM besar**; cukup beri kelas tambahan `tanah-panel` pada section agar tetap seperti panel dengan padding.
- **Material**: `PageHeader` + panel tabel; tambah `caption className="sr-only"` pada tabel.
- **Gaya**: `PageHeader` (actions = dua tautan); loading/empty pakai `<p className="empty-state">`.
- **GayaDetail**: back-link pakai kelas `back-link`; `PageHeader` untuk judul; panel-panel isi memakai `.panel`. Tombol CTA `dexter-button`.
- **Rekomendasi**: `PageHeader` + form; kartu opsi pakai `StatusBadge tone={toneKeyakinan(opsi.tingkat_keyakinan)}`; biaya besar; `Alert` untuk error; tambah `aria-invalid` di field utama (luas, lantai, tinggi) saat error.

Gaya tambahan di `pages.css`: `.back-link` (tautan kembali tenang: `display:inline-flex; gap:0.35rem; color: var(--text-muted); text-decoration:none;` hover accent), `.empty-state` (`color: var(--text-muted); padding: var(--space-5); text-align:center; border: 1px dashed var(--border); border-radius: var(--radius-md);` - kelas `panel-empty` bila dipakai pada state loading), `.tanah-panel` (padding untuk section panel), `.hasil-heading` untuk subjudul hasil.

- [ ] **Step 1: Tambah `status.ts` + tes** (murni) lalu **Step 2: migrasi Tanah**; **Step 3: Material, Gaya, GayaDetail**; **Step 4: Rekomendasi**; **Step 5: tes penuh + build**; **Step 6: commit** dengan dua commit logis:
  - `refactor(ui): migrasi halaman tanah dan material ke komponen bersama`
  - `refactor(ui): migrasi halaman gaya dan rekomendasi ke komponen bersama`

## Task 7: Migrasi halaman Fase 1-2

**Files:**
- Modify: `web/src/pages/ProjectForm.tsx`, `ProjectDetail.tsx`, `Calculator.tsx`, `Estimate.tsx`, `Rab.tsx`, `Report.tsx`, `Guide.tsx`, `GuideDetail.tsx`, `Standards.tsx`, `Consult.tsx`, `About.tsx`, `Login.tsx`, `Register.tsx`, `NotFound.tsx`
- Modify: `web/src/styles/pages.css` bila perlu

Pola sama: ganti `<p className="eyebrow">`, `<h2>`, `<p className="lede">` dengan `PageHeader` (judul di `h1`; teks sama); `Alert` menggantikan div alert yang sama; tabel diberi pembungkus `.dexter-table-wrap` (bila belum) dan `caption className="sr-only"`; tautan "kembali" pakai `.back-link`; daftar kartu/tautan memakai kelas bersama (`.dexter-list`, `.dexter-card`, `.dexter-link-button` dll. yang sudah ada). **Jangan** ubah state, handler, validasi, teks label, atau urutan form. Untuk halaman yang memakai `<section><h3>...</h3><ul>` polos (Consult, About, GuideDetail), bungkus dalam `.panel` agar konsisten. Login/Register: form dibungkus `.panel auth-panel` dengan lebar maksimal 480px via CSS.

Verifikasi cepat: grep tidak ada lagi `className="dexter-hero"` atau `<h2>` tingkat halaman (judul utama halaman) di `web/src/pages/*.tsx`; semua file punya `<PageHeader`.

- [ ] Commit 1: `refactor(ui): migrasi halaman proyek, kalkulator, estimasi, RAB, laporan` (ProjectForm, ProjectDetail, Calculator, Estimate, Rab, Report)
- [ ] Commit 2: `refactor(ui): migrasi halaman panduan, standar, konsultasi, tentang, akun, 404` (Guide, GuideDetail, Standards, Consult, About, Login, Register, NotFound)

## Task 8: Viewer 3D dan identitas aplikasi

**Files:**
- Modify: `web/src/styles/pages.css` (hanya nilai warna -> token; kelas viewer tetap)
- Modify: `web/index.html` (judul + meta description Dexter)
- Modify: `web/src/App.tsx` **hanya** bila ada kelas yang perlu ditambah; teks tidak diubah.

Langkah:
- [ ] Ganti warna literal viewer di `pages.css` yang belum token: mis. `#0b1526` -> `var(--surface-input)`, `#0b1120` -> `var(--bg)`, `#1c2a42` -> `var(--surface-3)`, `#0b21...` dsb. (yang tidak punya padanan biarkan; jangan ubah kontras). Pastikan `.app-shell` viewer tetap lebar penuh (`width: min(1440px, ...)`), tidak terpengaruh aturan halaman lain.
- [ ] `web/index.html`: `<title>Dexter - Panduan & Perencanaan Struktur</title>`; meta description `content="Dexter - panduan, perkiraan material, dan perencanaan struktur bangunan awal. Perkiraan awal; wajib diperiksa insinyur sipil."`.
- [ ] `App.tsx`: biarkan `<p className="eyebrow">StructCollapse AI · Fase 5–6</p>` dan `FALLBACK_DISCLAIMER` apa adanya (keputusan spec 9a). Tidak perlu perubahan kode.
- [ ] Tes + build, commit: `chore(ui): selaraskan viewer 3D dan identitas aplikasi`.

## Task 9: Verifikasi akhir, build, smoke, catatan

**Files:**
- Create: `docs/superpowers/notes/2026-12-27-ui-ux-redesign-notes.md`

- [ ] Jalankan `cd web; npm test` (semua lulus) dan `npm run build` (tsc + vite berhasil, `dist/` diperbarui).
- [ ] Jalankan backend+web untuk smoke: `$env:PYTHONPATH = (Join-Path (Get-Location) "src"); .\.venv\Scripts\python.exe -m structcollapse.api --host 127.0.0.1 --port 8000` (background). Cek 200 untuk `/`, `/tanah`, `/material`, `/gaya`, `/gaya/joglo`, `/rekomendasi`, `/proyek`, `/kalkulator`, `/estimasi`, `/rab`, `/laporan`, `/panduan`, `/standar`, `/konsultasi`, `/tentang`, `/masuk`, `/daftar`, `/analisis`, `/asset-lain`, `/gaya/joglo.svg` via `Invoke-WebRequest -UseBasicParsing` (status code). Cek HTML `dist/index.html` sekarang berjudul Dexter.
- [ ] Jalankan tes Python (`pytest -o addopts="" -q`), `mypy src`, `ruff check src tests migrations`, `ruff format --check` untuk memastikan tidak ada efek samping.
- [ ] Tulis catatan pengguna: apa yang berubah (navigasi berkelompok, menu ponsel, beranda alur 5 langkah, sistem token, seluruh halaman, viewer 3D tetap terpisah), cara memeriksa manual (desktop + 320/768 px), dan hal yang belum diverifikasi (tampilan visual akhir perlu dilihat manusia).
- [ ] Commit terakhir: `docs(ui): catatan peningkatan UI/UX dan verifikasi`.

## Verifikasi (ringkas per tugas)

- `cd web; npm test` -> Vitest lulus termasuk `architecture.test.ts`, `navigation.test.ts`, `components.test.tsx`, `home.test.tsx`, `status.test.ts`.
- `cd web; npm run build` -> tsc + vite berhasil.
- `pytest -o addopts="" -q` -> 542 lulus (tidak disentuh).
- Smoke HTTP semua rute halaman + `/gaya/*.svg` 200.
- Manual oleh pengguna: desktop (>=1200), tablet (768), ponsel (320-480): navigasi, menu, beranda, form, hasil, tabel dapat digulir.
