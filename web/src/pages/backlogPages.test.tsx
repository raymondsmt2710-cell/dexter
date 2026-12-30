import { readFileSync } from "node:fs";
import { resolve } from "node:path";

import { renderToStaticMarkup } from "react-dom/server";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { describe, expect, it } from "vitest";

import { AuthProvider } from "../auth";
import { PreferencesProvider } from "../preferences";
import Alur from "./Alur";
import Glosarium from "./Glosarium";
import Preferensi from "./Preferensi";
import SharePage from "./SharePage";

const mainSource = readFileSync(resolve(import.meta.dirname, "../main.tsx"), "utf-8");

describe("halaman backlog", () => {
  it("mendaftarkan rute baru di router aplikasi", () => {
    for (const path of ["/alur", "/glosarium", "/preferensi", "/bagikan/:token"]) {
      expect(mainSource).toContain(`path: "${path}"`);
    }
    expect(mainSource).toContain("PreferencesProvider");
  });

  it("Alur menampilkan enam tahap, data hilang, dan ajakan masuk untuk proyek", () => {
    const html = renderToStaticMarkup(
      <MemoryRouter>
        <AuthProvider>
          <Alur />
        </AuthProvider>
      </MemoryRouter>,
    );
    expect(html).toContain("Alur proyek terpadu dari lahan sampai laporan");
    expect(html).toContain("Tahap 1");
    expect(html).toContain("Tahap 6");
    expect(html).toContain("Data hilang pada alur proyek");
    expect(html).toContain("Masuk ke akun untuk memilih proyek tersimpan");
    expect(html).toContain("Tanpa data uji tanah, Dexter tidak menentukan");
  });

  it("Glosarium menyaring istilah dari parameter q", () => {
    const html = renderToStaticMarkup(
      <MemoryRouter initialEntries={["/glosarium?q=eskalasi"]}>
        <Glosarium />
      </MemoryRouter>,
    );
    expect(html).toContain("Glosarium istilah struktur dan tanah");
    expect(html).toContain("Eskalasi harga");
    expect(html).toContain("Menampilkan");
    expect(html).not.toContain("Muka air tanah");
    expect(html).toContain("bukan pengganti standar resmi");
  });

  it("Preferensi menampilkan opsi ukuran teks dan sakelar tampilan", () => {
    const html = renderToStaticMarkup(
      <PreferencesProvider>
        <Preferensi />
      </PreferencesProvider>,
    );
    expect(html).toContain("Preferensi tampilan dan mode belajar");
    for (const label of ["Normal", "Besar", "Sangat besar"]) {
      expect(html).toContain(label);
    }
    expect(html).toContain("Kontras tinggi");
    expect(html).toContain("Kurangi gerak");
    expect(html).toContain("Mode belajar");
    expect(html).toContain("Preferensi disimpan di peramban ini saja");
  });

  it("SharePage menampilkan keadaan memuat untuk tautan baca-saja", () => {
    const html = renderToStaticMarkup(
      <MemoryRouter initialEntries={["/bagikan/token-uji"]}>
        <Routes>
          <Route path="/bagikan/:token" element={<SharePage />} />
        </Routes>
      </MemoryRouter>,
    );
    expect(html).toContain("Memuat ringkasan baca-saja");
  });
});
