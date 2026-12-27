import { describe, expect, it } from "vitest";

import { initialSoilForm, parseSoilForm } from "./soilForm";

function formValid() {
  return {
    ...initialSoilForm(),
    provinsi: "Jawa Tengah",
    kabupaten: "Kota Semarang",
    latitude: "-6.9667",
    longitude: "110.4167",
    sondir_qc: "35",
    sondir_kedalaman: "6",
    boring_spt: "20",
    boring_kedalaman: "12",
    muka_air_tanah: "2",
  };
}

describe("parseSoilForm", () => {
  it("form lokasi saja valid tanpa data tanah dan koordinat", () => {
    const hasil = parseSoilForm({
      ...initialSoilForm(),
      provinsi: " Jawa Tengah ",
      kabupaten: "Semarang",
    });
    expect(hasil.valid).toBe(true);
    expect(hasil.payload).toEqual({
      provinsi: "Jawa Tengah",
      kabupaten: "Semarang",
      jumlah_lantai: 1,
      status_bahaya: {
        geologi: "belum_dicek",
        gempa: "belum_dicek",
        banjir: "belum_dicek",
        longsor: "belum_dicek",
        likuefaksi: "belum_dicek",
      },
    });
  });

  it("form lengkap menghasilkan payload numerik dan catatan bersih", () => {
    const values = formValid();
    values.status_bahaya = {
      geologi: "rendah",
      gempa: "sedang",
      banjir: "tinggi",
      longsor: "rendah",
      likuefaksi: "belum_dicek",
    };
    values.catatan_bahaya = {
      geologi: "",
      gempa: "  peta sumber resmi  ",
      banjir: "",
      longsor: "",
      likuefaksi: "",
    };
    const hasil = parseSoilForm(values);
    expect(hasil.valid).toBe(true);
    expect(hasil.errors).toEqual({});
    expect(hasil.payload).toEqual({
      provinsi: "Jawa Tengah",
      kabupaten: "Kota Semarang",
      latitude: -6.9667,
      longitude: 110.4167,
      jumlah_lantai: 1,
      sondir: { qc_kg_cm2: 35, kedalaman_m: 6 },
      boring: { spt_n: 20, kedalaman_m: 12 },
      muka_air_tanah_m: 2,
      status_bahaya: {
        geologi: "rendah",
        gempa: "sedang",
        banjir: "tinggi",
        longsor: "rendah",
        likuefaksi: "belum_dicek",
      },
      catatan_bahaya: { gempa: "peta sumber resmi" },
    });
  });

  it("menolak provinsi/kabupaten kosong", () => {
    const hasil = parseSoilForm(initialSoilForm());
    expect(hasil.valid).toBe(false);
    expect(hasil.payload).toBeNull();
    expect(hasil.errors.provinsi).toContain("wajib");
    expect(hasil.errors.kabupaten).toContain("wajib");
  });

  it("menolak koordinat yang hanya diisi salah satu atau di luar rentang", () => {
    const satu = parseSoilForm({
      ...formValid(),
      latitude: "-6.9",
      longitude: "",
    });
    expect(satu.valid).toBe(false);
    expect(satu.errors.longitude).toContain("wajib");

    const luar = parseSoilForm({
      ...formValid(),
      latitude: "95",
      longitude: "200",
    });
    expect(luar.valid).toBe(false);
    expect(luar.errors.latitude).toContain("Latitude");
    expect(luar.errors.longitude).toContain("Longitude");
  });

  it("menolak sondir/boring tidak lengkap, nol, negatif, atau bukan angka", () => {
    const tidakLengkap = parseSoilForm({
      ...formValid(),
      sondir_qc: "35",
      sondir_kedalaman: "",
    });
    expect(tidakLengkap.valid).toBe(false);
    expect(tidakLengkap.errors.sondir_kedalaman).toContain("wajib");

    const negatif = parseSoilForm({
      ...formValid(),
      sondir_qc: "-5",
      sondir_kedalaman: "0",
      boring_spt: "-1",
      boring_kedalaman: "abc",
    });
    expect(negatif.valid).toBe(false);
    expect(negatif.errors.sondir_qc).toBeTruthy();
    expect(negatif.errors.sondir_kedalaman).toBeTruthy();
    expect(negatif.errors.boring_spt).toBeTruthy();
    expect(negatif.errors.boring_kedalaman).toBeTruthy();

    const pecahan = parseSoilForm({ ...formValid(), boring_spt: "2.5" });
    expect(pecahan.valid).toBe(false);
    expect(pecahan.errors.boring_spt).toContain("bulat");
  });

  it("menolak muka air tanah negatif", () => {
    const hasil = parseSoilForm({ ...formValid(), muka_air_tanah: "-1" });
    expect(hasil.valid).toBe(false);
    expect(hasil.errors.muka_air_tanah).toBeTruthy();
  });

  it("memvalidasi jumlah lantai dan mengirimkannya ke payload", () => {
    const nol = parseSoilForm({ ...formValid(), jumlah_lantai: "0" });
    expect(nol.valid).toBe(false);
    expect(nol.errors.jumlah_lantai).toContain("minimal 1");

    const pecahan = parseSoilForm({ ...formValid(), jumlah_lantai: "2.5" });
    expect(pecahan.valid).toBe(false);
    expect(pecahan.errors.jumlah_lantai).toContain("bulat");

    const kosong = parseSoilForm({ ...formValid(), jumlah_lantai: "" });
    expect(kosong.valid).toBe(false);
    expect(kosong.errors.jumlah_lantai).toContain("wajib");

    const tiga = parseSoilForm({ ...formValid(), jumlah_lantai: "3" });
    expect(tiga.valid).toBe(true);
    expect(tiga.payload?.jumlah_lantai).toBe(3);
  });

  it("menolak catatan terlalu panjang atau berisi karakter kontrol", () => {
    const panjang = parseSoilForm({
      ...formValid(),
      catatan_bahaya: {
        ...initialSoilForm().catatan_bahaya,
        gempa: "x".repeat(301),
      },
    });
    expect(panjang.valid).toBe(false);
    expect(panjang.errors.catatan_gempa).toContain("300");

    const kontrol = parseSoilForm({
      ...formValid(),
      catatan_bahaya: {
        ...initialSoilForm().catatan_bahaya,
        banjir: "baris satu\nbaris dua",
      },
    });
    expect(kontrol.valid).toBe(false);
    expect(kontrol.errors.catatan_banjir).toContain("kontrol");
  });

  it("menerima SPT nol dan muka air tanah nol", () => {
    const hasil = parseSoilForm({
      ...formValid(),
      boring_spt: "0",
      muka_air_tanah: "0",
    });
    expect(hasil.valid).toBe(true);
    expect(hasil.payload?.boring).toEqual({ spt_n: 0, kedalaman_m: 12 });
    expect(hasil.payload?.muka_air_tanah_m).toBe(0);
  });
});
