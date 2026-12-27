import { describe, expect, it, vi } from "vitest";

import {
  ARAH_HADAP_OPTIONS,
  KEMIRINGAN_OPTIONS,
  RIWAYAT_BANJIR_OPTIONS,
  initialStudiKasusForm,
  parseStudiKasusForm,
  parseStudiKasusPatch,
  requestGeolocation,
} from "./studiKasusForm";

const BUDI = {
  nama: "Rumah Budi",
  alamat: "Jl. Melati No. 10, Medan",
  latitude: "3.5952",
  longitude: "98.6722",
  sumberKoordinat: "peta" as const,
  panjang: "15",
  lebar: "10",
  arahHadap: "utara",
  kemiringan: "datar",
  riwayatBanjir: "tidak_pernah",
  catatan: "Lahan kosong.",
};

describe("form studi kasus", () => {
  it("form kosong tidak valid dan melaporkan field wajib", () => {
    const hasil = parseStudiKasusForm(initialStudiKasusForm());
    expect(hasil.valid).toBe(false);
    expect(hasil.payload).toBeNull();
    expect(Object.keys(hasil.errors)).toEqual(
      expect.arrayContaining(["nama", "panjang", "lebar"]),
    );
  });

  it("arah hadap dan kemiringan kosong ditolak", () => {
    const hasil = parseStudiKasusForm({
      ...initialStudiKasusForm(),
      ...BUDI,
      arahHadap: "",
      kemiringan: "",
    });
    expect(hasil.valid).toBe(false);
    expect(hasil.errors.arahHadap).toBeTruthy();
    expect(hasil.errors.kemiringan).toBeTruthy();
  });

  it("form Budi menghasilkan payload StudiKasusIn", () => {
    const hasil = parseStudiKasusForm({ ...initialStudiKasusForm(), ...BUDI });
    expect(hasil.valid).toBe(true);
    expect(hasil.errors).toEqual({});
    expect(hasil.payload).toEqual({
      nama: "Rumah Budi",
      alamat: "Jl. Melati No. 10, Medan",
      latitude: 3.5952,
      longitude: 98.6722,
      sumber_koordinat: "peta",
      panjang_m: 15,
      lebar_m: 10,
      arah_hadap: "utara",
      kemiringan: "datar",
      riwayat_banjir: "tidak_pernah",
      catatan: "Lahan kosong.",
    });
  });

  it("riwayat banjir default tidak_tahu dan koordinat kosong tidak dikirim", () => {
    const form = {
      ...initialStudiKasusForm(),
      ...BUDI,
      latitude: "",
      longitude: "",
      sumberKoordinat: "" as const,
      riwayatBanjir: "",
    };
    const hasil = parseStudiKasusForm(form);
    expect(hasil.valid).toBe(true);
    expect(hasil.payload?.riwayat_banjir).toBe("tidak_tahu");
    expect(hasil.payload?.latitude).toBeUndefined();
    expect(hasil.payload?.longitude).toBeUndefined();
  });

  it("koordinat harus berpasangan dan valid", () => {
    const hanyaLat = parseStudiKasusForm({
      ...initialStudiKasusForm(),
      ...BUDI,
      longitude: "",
    });
    expect(hanyaLat.valid).toBe(false);
    expect(hanyaLat.errors.longitude).toMatch(/berpasangan/i);

    const salah = parseStudiKasusForm({
      ...initialStudiKasusForm(),
      ...BUDI,
      latitude: "abc",
    });
    expect(salah.valid).toBe(false);
    expect(salah.errors.latitude).toBeTruthy();

    const diLuar = parseStudiKasusForm({
      ...initialStudiKasusForm(),
      ...BUDI,
      latitude: "91",
    });
    expect(diLuar.valid).toBe(false);
    expect(diLuar.errors.latitude).toMatch(/90/);
  });

  it("panjang/lebar tidak valid ditolak", () => {
    const hasil = parseStudiKasusForm({
      ...initialStudiKasusForm(),
      ...BUDI,
      panjang: "0",
      lebar: "1001",
    });
    expect(hasil.valid).toBe(false);
    expect(hasil.errors.panjang).toBeTruthy();
    expect(hasil.errors.lebar).toBeTruthy();
  });

  it("opsi enum tersedia untuk select", () => {
    expect(ARAH_HADAP_OPTIONS.map((o) => o.value)).toContain("barat_laut");
    expect(KEMIRINGAN_OPTIONS).toHaveLength(5);
    expect(RIWAYAT_BANJIR_OPTIONS.map((o) => o.value)).toEqual([
      "tidak_pernah",
      "pernah",
      "sering",
      "tidak_tahu",
    ]);
  });
});

describe("parseStudiKasusPatch", () => {
  it("mengirim latitude/longitude null saat koordinat dikosongkan", () => {
    const patch = parseStudiKasusPatch({
      ...initialStudiKasusForm(),
      ...BUDI,
      latitude: "",
      longitude: "",
      sumberKoordinat: "",
    });
    expect(patch.valid).toBe(true);
    expect(patch.payload?.latitude).toBeNull();
    expect(patch.payload?.longitude).toBeNull();
    expect(patch.payload).not.toHaveProperty("sumber_koordinat");
  });
});

describe("requestGeolocation", () => {
  it("memberi pesan bila geolocation tidak didukung", () => {
    const onOk = vi.fn();
    const onError = vi.fn();
    requestGeolocation(null, onOk, onError);
    expect(onOk).not.toHaveBeenCalled();
    expect(onError).toHaveBeenCalledWith(expect.stringMatching(/tidak didukung/i));
  });

  it("memanggil onOk dengan koordinat saat sukses", () => {
    const onOk = vi.fn();
    const onError = vi.fn();
    const geo = {
      getCurrentPosition: (ok: PositionCallback) =>
        ok({ coords: { latitude: 3.5952, longitude: 98.6722 } } as GeolocationPosition),
    } as unknown as Geolocation;
    requestGeolocation(geo, onOk, onError);
    expect(onOk).toHaveBeenCalledWith(3.5952, 98.6722);
    expect(onError).not.toHaveBeenCalled();
  });

  it("memetakan izin ditolak ke pesan", () => {
    const onOk = vi.fn();
    const onError = vi.fn();
    const geo = {
      getCurrentPosition: (_ok: PositionCallback, err: PositionErrorCallback) =>
        err({ code: 1, message: "denied" } as GeolocationPositionError),
    } as unknown as Geolocation;
    requestGeolocation(geo, onOk, onError);
    expect(onOk).not.toHaveBeenCalled();
    expect(onError).toHaveBeenCalledWith(expect.stringMatching(/izin/i));
  });

  it("memetakan timeout ke pesan", () => {
    const onError = vi.fn();
    const geo = {
      getCurrentPosition: (_ok: PositionCallback, err: PositionErrorCallback) =>
        err({ code: 3, message: "timeout" } as GeolocationPositionError),
    } as unknown as Geolocation;
    requestGeolocation(geo, vi.fn(), onError);
    expect(onError).toHaveBeenCalledWith(expect.stringMatching(/waktu|timeout/i));
  });
});
