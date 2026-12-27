import type { StatusTone } from "./components/StatusBadge";

const TONE_BAHAYA: Record<string, StatusTone> = {
  rendah: "ok",
  indikasi_awal: "ok",
  sedang: "warn",
  tinggi: "danger",
  belum_dicek: "neutral",
  data_tanah_kurang: "neutral",
  rendah_keyakinan: "neutral",
};

export function toneStatusBahaya(nilai: string): StatusTone {
  return TONE_BAHAYA[nilai] ?? "neutral";
}

const TONE_KEYAKINAN: Record<string, StatusTone> = {
  rendah: "warn",
  sedang: "info",
  tinggi: "ok",
};

export function toneKeyakinan(nilai: string): StatusTone {
  return TONE_KEYAKINAN[nilai] ?? "neutral";
}
