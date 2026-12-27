import { parseNumericInput } from "./numeric";
import type { StudiKasusIn, StudiKasusPatchIn } from "./types";

export type SumberKoordinat = "" | "ketik" | "peta" | "gps" | "koreksi";

export interface StudiKasusFormValues {
  nama: string;
  alamat: string;
  latitude: string;
  longitude: string;
  sumberKoordinat: SumberKoordinat;
  panjang: string;
  lebar: string;
  arahHadap: string;
  kemiringan: string;
  riwayatBanjir: string;
  catatan: string;
}

export const ARAH_HADAP_OPTIONS: { value: string; label: string }[] = [
  { value: "utara", label: "Utara" },
  { value: "timur_laut", label: "Timur laut" },
  { value: "timur", label: "Timur" },
  { value: "tenggara", label: "Tenggara" },
  { value: "selatan", label: "Selatan" },
  { value: "barat_daya", label: "Barat daya" },
  { value: "barat", label: "Barat" },
  { value: "barat_laut", label: "Barat laut" },
  { value: "lainnya", label: "Lainnya" },
];

export const KEMIRINGAN_OPTIONS: { value: string; label: string }[] = [
  { value: "datar", label: "Datar" },
  { value: "landai", label: "Landai" },
  { value: "sedang", label: "Sedang" },
  { value: "curam", label: "Curam" },
  { value: "sangat_curam", label: "Sangat curam" },
];

export const RIWAYAT_BANJIR_OPTIONS: { value: string; label: string }[] = [
  { value: "tidak_pernah", label: "Tidak pernah" },
  { value: "pernah", label: "Pernah" },
  { value: "sering", label: "Sering" },
  { value: "tidak_tahu", label: "Tidak tahu" },
];

export function initialStudiKasusForm(): StudiKasusFormValues {
  return {
    nama: "",
    alamat: "",
    latitude: "",
    longitude: "",
    sumberKoordinat: "",
    panjang: "",
    lebar: "",
    arahHadap: "utara",
    kemiringan: "datar",
    riwayatBanjir: "tidak_tahu",
    catatan: "",
  };
}

interface ParsedForm {
  valid: boolean;
  errors: Record<string, string>;
  payload: StudiKasusIn | null;
}

function parseKoordinat(
  values: StudiKasusFormValues,
  errors: Record<string, string>,
): { latitude: number | null; longitude: number | null } {
  const latRaw = values.latitude.trim();
  const lonRaw = values.longitude.trim();
  if (latRaw === "" && lonRaw === "") {
    return { latitude: null, longitude: null };
  }
  if (latRaw === "" || lonRaw === "") {
    errors.longitude = "Isi latitude dan longitude berpasangan atau kosongkan keduanya.";
    return { latitude: null, longitude: null };
  }
  const lat = parseNumericInput(latRaw);
  if (!lat.valid || lat.value === null || lat.value < -90 || lat.value > 90) {
    errors.latitude = "Latitude harus angka antara -90 dan 90.";
  }
  const lon = parseNumericInput(lonRaw);
  if (!lon.valid || lon.value === null || lon.value < -180 || lon.value > 180) {
    errors.longitude = "Longitude harus angka antara -180 dan 180.";
  }
  if (errors.latitude || errors.longitude) {
    return { latitude: null, longitude: null };
  }
  return { latitude: lat.value, longitude: lon.value };
}

function parseDimensi(
  values: StudiKasusFormValues,
  errors: Record<string, string>,
): { panjang: number | null; lebar: number | null } {
  const panjang = parseNumericInput(values.panjang);
  if (!panjang.valid || panjang.value === null || panjang.value < 1 || panjang.value > 1000) {
    errors.panjang = "Panjang harus angka antara 1 dan 1000 m.";
  }
  const lebar = parseNumericInput(values.lebar);
  if (!lebar.valid || lebar.value === null || lebar.value < 1 || lebar.value > 1000) {
    errors.lebar = "Lebar harus angka antara 1 dan 1000 m.";
  }
  return {
    panjang: errors.panjang ? null : panjang.value,
    lebar: errors.lebar ? null : lebar.value,
  };
}

function validasiDasar(
  values: StudiKasusFormValues,
  errors: Record<string, string>,
): void {
  if (values.nama.trim() === "") {
    errors.nama = "Nama studi kasus wajib diisi.";
  } else if (values.nama.trim().length > 120) {
    errors.nama = "Nama maksimal 120 karakter.";
  }
  if (values.alamat.trim().length > 300) {
    errors.alamat = "Alamat maksimal 300 karakter.";
  }
  if (values.catatan.trim().length > 2000) {
    errors.catatan = "Catatan maksimal 2000 karakter.";
  }
  if (!ARAH_HADAP_OPTIONS.some((o) => o.value === values.arahHadap)) {
    errors.arahHadap = "Pilih arah hadap.";
  }
  if (!KEMIRINGAN_OPTIONS.some((o) => o.value === values.kemiringan)) {
    errors.kemiringan = "Pilih kemiringan lahan.";
  }
}

export function parseStudiKasusForm(values: StudiKasusFormValues): ParsedForm {
  const errors: Record<string, string> = {};
  validasiDasar(values, errors);
  const { latitude, longitude } = parseKoordinat(values, errors);
  const { panjang, lebar } = parseDimensi(values, errors);
  if (Object.keys(errors).length > 0 || panjang === null || lebar === null) {
    return { valid: false, errors, payload: null };
  }
  const riwayat = RIWAYAT_BANJIR_OPTIONS.some((o) => o.value === values.riwayatBanjir)
    ? values.riwayatBanjir
    : "tidak_tahu";
  const payload: StudiKasusIn = {
    nama: values.nama.trim(),
    alamat: values.alamat.trim(),
    panjang_m: panjang,
    lebar_m: lebar,
    arah_hadap: values.arahHadap,
    kemiringan: values.kemiringan,
    riwayat_banjir: riwayat,
    catatan: values.catatan.trim(),
  };
  if (latitude !== null && longitude !== null) {
    payload.latitude = latitude;
    payload.longitude = longitude;
    payload.sumber_koordinat = values.sumberKoordinat || "ketik";
  }
  return { valid: true, errors: {}, payload };
}

export interface ParsedPatch {
  valid: boolean;
  errors: Record<string, string>;
  payload: StudiKasusPatchIn | null;
}

export function parseStudiKasusPatch(values: StudiKasusFormValues): ParsedPatch {
  const errors: Record<string, string> = {};
  validasiDasar(values, errors);
  const { latitude, longitude } = parseKoordinat(values, errors);
  const { panjang, lebar } = parseDimensi(values, errors);
  if (Object.keys(errors).length > 0 || panjang === null || lebar === null) {
    return { valid: false, errors, payload: null };
  }
  const riwayat = RIWAYAT_BANJIR_OPTIONS.some((o) => o.value === values.riwayatBanjir)
    ? values.riwayatBanjir
    : "tidak_tahu";
  const payload: StudiKasusPatchIn = {
    nama: values.nama.trim(),
    alamat: values.alamat.trim(),
    panjang_m: panjang,
    lebar_m: lebar,
    arah_hadap: values.arahHadap,
    kemiringan: values.kemiringan,
    riwayat_banjir: riwayat,
    catatan: values.catatan.trim(),
    latitude,
    longitude,
  };
  return { valid: true, errors: {}, payload };
}

/**
 * Minta lokasi pengguna lewat Geolocation API (hanya dipanggil atas aksi klik).
 *
 * Tidak pernah dipanggil otomatis saat halaman dibuka.
 */
export function requestGeolocation(
  geo: Pick<Geolocation, "getCurrentPosition"> | null | undefined,
  onOk: (lat: number, lon: number) => void,
  onError: (message: string) => void,
): void {
  if (!geo) {
    onError("Perangkat ini tidak mendukung GPS (geolocation tidak didukung browser).");
    return;
  }
  geo.getCurrentPosition(
    (pos) => onOk(pos.coords.latitude, pos.coords.longitude),
    (err) => {
      if (err.code === 1) {
        onError("Izin lokasi ditolak. Isi koordinat manual atau klik peta.");
      } else if (err.code === 3) {
        onError("Waktu permintaan lokasi habis (timeout). Coba lagi atau isi manual.");
      } else {
        onError("Lokasi tidak tersedia. Coba lagi atau isi koordinat manual.");
      }
    },
  );
}
