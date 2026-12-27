/** Bentuk form data tanah/bahaya dan konversinya ke payload API. */

import { parseNumericInput } from "./numeric";
import type {
  GeotechScreeningIn,
  HazardKind,
  StatusBahaya,
} from "./types";

export const HAZARD_KINDS: HazardKind[] = [
  "geologi",
  "gempa",
  "banjir",
  "longsor",
  "likuefaksi",
];

export const STATUS_BAHAYA: StatusBahaya[] = [
  "belum_dicek",
  "rendah",
  "sedang",
  "tinggi",
];

export interface SoilFormValues {
  provinsi: string;
  kabupaten: string;
  latitude: string;
  longitude: string;
  jumlah_lantai: string;
  sondir_qc: string;
  sondir_kedalaman: string;
  boring_spt: string;
  boring_kedalaman: string;
  muka_air_tanah: string;
  status_bahaya: Record<HazardKind, StatusBahaya>;
  catatan_bahaya: Record<HazardKind, string>;
}

export interface SoilFormResult {
  valid: boolean;
  errors: Record<string, string>;
  payload: GeotechScreeningIn | null;
}

/** Nilai awal form: semua data opsional kosong dan bahaya belum dicek. */
export function initialSoilForm(): SoilFormValues {
  return {
    provinsi: "",
    kabupaten: "",
    latitude: "",
    longitude: "",
    jumlah_lantai: "1",
    sondir_qc: "",
    sondir_kedalaman: "",
    boring_spt: "",
    boring_kedalaman: "",
    muka_air_tanah: "",
    status_bahaya: {
      geologi: "belum_dicek",
      gempa: "belum_dicek",
      banjir: "belum_dicek",
      longsor: "belum_dicek",
      likuefaksi: "belum_dicek",
    },
    catatan_bahaya: {
      geologi: "",
      gempa: "",
      banjir: "",
      longsor: "",
      likuefaksi: "",
    },
  };
}

function kosong(teks: string): boolean {
  return teks.trim() === "";
}

function adaKontrol(teks: string): boolean {
  for (let i = 0; i < teks.length; i += 1) {
    const kode = teks.charCodeAt(i);
    if (kode < 32 || (kode >= 127 && kode <= 159)) {
      return true;
    }
  }
  return false;
}

function parsePasangan(
  mentahA: string,
  mentahB: string,
  namaA: string,
  namaB: string,
  kunciA: string,
  kunciB: string,
  aturanA: { min: number; eksklusifMin?: boolean; bulat?: boolean },
  aturanB: { min: number; eksklusifMin?: boolean },
  errors: Record<string, string>,
): { a: number; b: number } | null {
  const aKosong = kosong(mentahA);
  const bKosong = kosong(mentahB);
  if (aKosong && bKosong) {
    return null;
  }
  if (aKosong || bKosong) {
    if (aKosong) {
      errors[kunciA] = `${namaA} wajib diisi bila ${namaB} diisi.`;
    }
    if (bKosong) {
      errors[kunciB] = `${namaB} wajib diisi bila ${namaA} diisi.`;
    }
    return null;
  }

  const parsedA = parseNumericInput(mentahA);
  const parsedB = parseNumericInput(mentahB);
  let aValid = false;
  let bValid = false;

  if (!parsedA.valid || parsedA.value === null) {
    errors[kunciA] = `${namaA} harus berupa angka.`;
  } else if (aturanA.bulat && !Number.isInteger(parsedA.value)) {
    errors[kunciA] = `${namaA} harus berupa bilangan bulat.`;
  } else if (
    aturanA.eksklusifMin
      ? parsedA.value <= aturanA.min
      : parsedA.value < aturanA.min
  ) {
    errors[kunciA] = aturanA.eksklusifMin
      ? `${namaA} harus lebih dari ${aturanA.min}.`
      : `${namaA} tidak boleh kurang dari ${aturanA.min}.`;
  } else {
    aValid = true;
  }

  if (!parsedB.valid || parsedB.value === null) {
    errors[kunciB] = `${namaB} harus berupa angka.`;
  } else if (
    aturanB.eksklusifMin
      ? parsedB.value <= aturanB.min
      : parsedB.value < aturanB.min
  ) {
    errors[kunciB] = aturanB.eksklusifMin
      ? `${namaB} harus lebih dari ${aturanB.min}.`
      : `${namaB} tidak boleh kurang dari ${aturanB.min}.`;
  } else {
    bValid = true;
  }

  if (aValid && bValid && parsedA.value !== null && parsedB.value !== null) {
    return { a: parsedA.value, b: parsedB.value };
  }
  return null;
}

/**
 * Validasi form tanah/bahaya sisi klien lalu bangun payload API
 * `POST /api/geologi/skrining`. Aturan mencerminkan validasi backend.
 */
export function parseSoilForm(values: SoilFormValues): SoilFormResult {
  const errors: Record<string, string> = {};
  const provinsi = values.provinsi.trim();
  const kabupaten = values.kabupaten.trim();

  if (!provinsi) {
    errors.provinsi = "Provinsi wajib diisi.";
  } else if (provinsi.length > 120) {
    errors.provinsi = "Provinsi maksimal 120 karakter.";
  } else if (adaKontrol(provinsi)) {
    errors.provinsi = "Provinsi mengandung karakter kontrol.";
  }
  if (!kabupaten) {
    errors.kabupaten = "Kabupaten/kota wajib diisi.";
  } else if (kabupaten.length > 120) {
    errors.kabupaten = "Kabupaten/kota maksimal 120 karakter.";
  } else if (adaKontrol(kabupaten)) {
    errors.kabupaten = "Kabupaten/kota mengandung karakter kontrol.";
  }

  const koordinat = parsePasangan(
    values.latitude,
    values.longitude,
    "Latitude",
    "Longitude",
    "latitude",
    "longitude",
    { min: -90 },
    { min: -180 },
    errors,
  );
  let latitude: number | undefined;
  let longitude: number | undefined;
  if (koordinat !== null) {
    if (koordinat.a < -90 || koordinat.a > 90) {
      errors.latitude = "Latitude harus antara -90 dan 90.";
    }
    if (koordinat.b < -180 || koordinat.b > 180) {
      errors.longitude = "Longitude harus antara -180 dan 180.";
    }
    if (
      koordinat.a >= -90 &&
      koordinat.a <= 90 &&
      koordinat.b >= -180 &&
      koordinat.b <= 180
    ) {
      latitude = koordinat.a;
      longitude = koordinat.b;
    }
  }

  let jumlahLantai = 1;
  if (kosong(values.jumlah_lantai)) {
    errors.jumlah_lantai = "Jumlah lantai wajib diisi.";
  } else {
    const parsedLantai = parseNumericInput(values.jumlah_lantai);
    if (!parsedLantai.valid || parsedLantai.value === null) {
      errors.jumlah_lantai = "Jumlah lantai harus berupa angka.";
    } else if (!Number.isInteger(parsedLantai.value)) {
      errors.jumlah_lantai = "Jumlah lantai harus berupa bilangan bulat.";
    } else if (parsedLantai.value < 1) {
      errors.jumlah_lantai = "Jumlah lantai minimal 1.";
    } else {
      jumlahLantai = parsedLantai.value;
    }
  }

  const sondir = parsePasangan(
    values.sondir_qc,
    values.sondir_kedalaman,
    "qc sondir",
    "Kedalaman sondir",
    "sondir_qc",
    "sondir_kedalaman",
    { min: 0, eksklusifMin: true },
    { min: 0, eksklusifMin: true },
    errors,
  );
  const boring = parsePasangan(
    values.boring_spt,
    values.boring_kedalaman,
    "Nilai SPT",
    "Kedalaman boring",
    "boring_spt",
    "boring_kedalaman",
    { min: 0, bulat: true },
    { min: 0, eksklusifMin: true },
    errors,
  );

  let mat: number | undefined;
  if (!kosong(values.muka_air_tanah)) {
    const parsedMat = parseNumericInput(values.muka_air_tanah, 0);
    if (!parsedMat.valid || parsedMat.value === null) {
      errors.muka_air_tanah =
        "Muka air tanah harus angka tidak negatif (meter).";
    } else {
      mat = parsedMat.value;
    }
  }

  const status_bahaya = { ...values.status_bahaya };
  const catatan_bahaya: Partial<Record<HazardKind, string>> = {};
  for (const jenis of HAZARD_KINDS) {
    if (!STATUS_BAHAYA.includes(status_bahaya[jenis])) {
      errors[`status_${jenis}`] = "Status bahaya tidak dikenal.";
    }
    const mentah = values.catatan_bahaya[jenis] ?? "";
    if (adaKontrol(mentah)) {
      errors[`catatan_${jenis}`] =
        "Catatan tidak boleh berisi karakter kontrol (termasuk baris baru).";
      continue;
    }
    const bersih = mentah.trim();
    if (bersih.length > 300) {
      errors[`catatan_${jenis}`] = "Catatan maksimal 300 karakter.";
    } else if (bersih) {
      catatan_bahaya[jenis] = bersih;
    }
  }

  if (Object.keys(errors).length > 0) {
    return { valid: false, errors, payload: null };
  }

  const payload: GeotechScreeningIn = {
    provinsi,
    kabupaten,
    jumlah_lantai: jumlahLantai,
    status_bahaya,
  };
  if (latitude !== undefined && longitude !== undefined) {
    payload.latitude = latitude;
    payload.longitude = longitude;
  }
  if (sondir !== null) {
    payload.sondir = { qc_kg_cm2: sondir.a, kedalaman_m: sondir.b };
  }
  if (boring !== null) {
    payload.boring = { spt_n: boring.a, kedalaman_m: boring.b };
  }
  if (mat !== undefined) {
    payload.muka_air_tanah_m = mat;
  }
  if (Object.keys(catatan_bahaya).length > 0) {
    payload.catatan_bahaya = catatan_bahaya;
  }
  return { valid: true, errors: {}, payload };
}
