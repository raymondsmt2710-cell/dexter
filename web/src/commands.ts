/** Daftar perintah command palette: semua halaman utama plus halaman baru. */

import { semuaTautanNavigasi } from "./navigation";

export interface CommandItem {
  id: string;
  label: string;
  group: string;
  to: string;
  keywords: string[];
}

const EXTRA_COMMANDS: CommandItem[] = [
  {
    id: "alur",
    label: "Alur proyek terpadu",
    group: "Rencana Alur",
    to: "/alur",
    keywords: ["alur", "tahap", "proyek", "data hilang", "alur kerja"],
  },
  {
    id: "kawasan",
    label: "Kawasan multi-unit",
    group: "Rencana Alur",
    to: "/kawasan",
    keywords: [
      "kawasan",
      "multi-unit",
      "sekolah",
      "komplek",
      "perumahan",
      "unit",
      "lingkungan",
      "zona",
      "peta skematis",
    ],
  },
  {
    id: "glosarium",
    label: "Glosarium istilah",
    group: "Belajar",
    to: "/glosarium",
    keywords: ["glosarium", "istilah", "kamus", "definisi", "rumus"],
  },
  {
    id: "preferensi",
    label: "Preferensi tampilan",
    group: "Pengaturan",
    to: "/preferensi",
    keywords: ["preferensi", "ukuran teks", "kontras", "mode belajar", "aksesibilitas"],
  },
  {
    id: "analisis",
    label: "Ruang kerja analisis 3D",
    group: "Hitung",
    to: "/analisis",
    keywords: ["analisis", "rangka", "3d", "stress test", "kanvas", "gerbang"],
  },
  {
    id: "masuk",
    label: "Masuk ke akun",
    group: "Akun",
    to: "/masuk",
    keywords: ["masuk", "login", "akun"],
  },
  {
    id: "daftar",
    label: "Daftar akun baru",
    group: "Akun",
    to: "/daftar",
    keywords: ["daftar", "register", "akun baru"],
  },
];

export function buildCommands(): CommandItem[] {
  const base: CommandItem[] = semuaTautanNavigasi().map((item) => ({
    id: `nav-${item.to}`,
    label: item.label,
    group: "Navigasi",
    to: item.to,
    keywords: [item.label.toLowerCase(), item.to],
  }));
  return [...base, ...EXTRA_COMMANDS];
}

/** Filter perintah tanpa membedakan huruf besar/kecil; semua kata harus cocok. */
export function filterCommands(query: string, commands: CommandItem[] = buildCommands()): CommandItem[] {
  const tokens = query
    .toLocaleLowerCase("id-ID")
    .split(/\s+/)
    .map((token) => token.trim())
    .filter(Boolean);
  if (tokens.length === 0) {
    return commands;
  }
  return commands.filter((command) => {
    const haystack = `${command.label} ${command.group} ${command.keywords.join(" ")} ${command.to}`.toLocaleLowerCase(
      "id-ID",
    );
    return tokens.every((token) => haystack.includes(token));
  });
}
