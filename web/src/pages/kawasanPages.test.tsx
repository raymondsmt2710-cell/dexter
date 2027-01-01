import { readFileSync } from "node:fs";
import { resolve } from "node:path";

import { renderToStaticMarkup } from "react-dom/server";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { describe, expect, it } from "vitest";

import { AuthProvider } from "../auth";
import PetaKawasan from "../components/PetaKawasan";
import { buildCommands, filterCommands } from "../commands";
import Kawasan, { KawasanForm } from "./Kawasan";
import KawasanDetail from "./KawasanDetail";
import Layout from "./Layout";
import ProjectForm from "./ProjectForm";

const mainSource = readFileSync(resolve(import.meta.dirname, "../main.tsx"), "utf-8");
const stylesSource = readFileSync(resolve(import.meta.dirname, "../styles.css"), "utf-8");

describe("integrasi halaman kawasan", () => {
  it("mendaftarkan rute /kawasan dan /kawasan/:id di router aplikasi", () => {
    expect(mainSource).toContain('path: "/kawasan"');
    expect(mainSource).toContain('path: "/kawasan/:id"');
    expect(mainSource).toContain("KawasanDetail");
    expect(mainSource).toContain("Kawasan");
    expect(stylesSource).toContain("./styles/kawasan.css");
  });

  it("menambahkan tautan kawasan di header, mobile, dan footer tanpa mengubah NAV_GROUPS", () => {
    const html = renderToStaticMarkup(
      <MemoryRouter>
        <AuthProvider>
          <Layout>
            <p>Konten uji</p>
          </Layout>
        </AuthProvider>
      </MemoryRouter>,
    );
    expect(html).toContain('href="/kawasan"');
    expect(html).toContain("Kawasan multi-unit");
    const jumlah = (html.match(/href="\/kawasan"/g) ?? []).length;
    expect(jumlah).toBeGreaterThanOrEqual(3);
  });

  it("menambahkan perintah Kawasan multi-unit ke command palette", () => {
    expect(buildCommands().some((item) => item.to === "/kawasan")).toBe(true);
    for (const kata of ["sekolah", "komplek", "perumahan", "unit"]) {
      const hasil = filterCommands(kata);
      const kawasan = hasil.find((item) => item.to === "/kawasan");
      expect(kawasan, `kata kunci ${kata}`).toBeTruthy();
      expect(kawasan?.label).toBe("Kawasan multi-unit");
    }
  });
});

describe("halaman Kawasan", () => {
  it("menampilkan judul dan ajakan masuk untuk pengunjung anonim", () => {
    const html = renderToStaticMarkup(
      <MemoryRouter>
        <AuthProvider>
          <Kawasan />
        </AuthProvider>
      </MemoryRouter>,
    );
    expect(html).toContain("<h1>Kawasan multi-unit</h1>");
    expect(html).toContain("Masuk ke akun untuk mengelola kawasan multi-unit");
    expect(html).toContain('href="/masuk"');
    expect(html.toLowerCase()).toContain("perkiraan awal");
    expect(html.toLowerCase()).toContain("harga contoh");
  });

  it("merender form kawasan lengkap dengan label dan pesan kesalahan", () => {
    const html = renderToStaticMarkup(
      <KawasanForm
        nilai={{
          nama: "",
          jenis: "sekolah",
          alamat: "",
          provinsi: "",
          kabupaten: "",
          luas_tanah_m2: null,
          catatan: "",
        }}
        errors={{ nama: "Nama kawasan wajib diisi." }}
        onChange={() => undefined}
        onSubmit={() => undefined}
        saving={false}
      />,
    );
    for (const label of [
      "Nama kawasan",
      "Jenis kawasan",
      "Provinsi",
      "Kabupaten / Kota",
      "Alamat",
      "Luas tanah (m²)",
      "Catatan (opsional)",
    ]) {
      expect(html).toContain(label);
    }
    expect(html).toContain("Sekolah / pendidikan");
    expect(html).toContain("Perumahan");
    expect(html).toContain("Nama kawasan wajib diisi.");
    expect(html).toContain('aria-invalid="true"');
    expect(html).toContain("Simpan kawasan");
    expect(html).toContain('type="submit"');
  });

  it("menampilkan judul dan ajakan masuk di KawasanDetail untuk pengunjung anonim", () => {
    const html = renderToStaticMarkup(
      <MemoryRouter initialEntries={["/kawasan/5"]}>
        <AuthProvider>
          <Routes>
            <Route path="/kawasan/:id" element={<KawasanDetail />} />
          </Routes>
        </AuthProvider>
      </MemoryRouter>,
    );
    expect(html).toContain("<h1>Detail kawasan</h1>");
    expect(html).toContain("Masuk ke akun untuk mengelola kawasan multi-unit");
  });

  it("menampilkan tautan kawasan di halaman proyek", () => {
    const html = renderToStaticMarkup(
      <MemoryRouter>
        <AuthProvider>
          <ProjectForm />
        </AuthProvider>
      </MemoryRouter>,
    );
    expect(html).toContain("Isi data bangunan");
    const formSource = readFileSync(
      resolve(import.meta.dirname, "ProjectForm.tsx"),
      "utf-8",
    );
    expect(formSource).toContain('to="/kawasan"');
    expect(formSource).toContain("kawasan_nama");
    const detailSource = readFileSync(
      resolve(import.meta.dirname, "ProjectDetail.tsx"),
      "utf-8",
    );
    expect(detailSource).toContain("Bagian dari kawasan");
    expect(detailSource).toContain("/kawasan/");
  });
});

describe("PetaKawasan", () => {
  it("merender SVG skematis inline dengan label skematis", () => {
    const svg =
      '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">' +
      '<text x="10" y="20">Zona Kelas</text></svg>';
    const html = renderToStaticMarkup(<PetaKawasan svg={svg} nama="Sekolah Harapan" />);
    expect(html).toContain("<svg");
    expect(html).toContain("Zona Kelas");
    expect(html).toContain("bukan denah to-scale");
  });

  it("merender peta cadangan yang dapat diakses saat SVG belum tersedia", () => {
    const html = renderToStaticMarkup(<PetaKawasan svg={null} nama="Sekolah Harapan" />);
    expect(html).toContain("<svg");
    expect(html).toContain('role="img"');
    expect(html).toContain("Peta skematis belum tersedia");
    expect(html).toContain("bukan denah to-scale");
  });
});
