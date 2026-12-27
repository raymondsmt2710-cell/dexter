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
      { to: "/studi-kasus", label: "Studi Kasus" },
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

export function groupAktif(pathname: string): string | null {
  const found = NAV_GROUPS.find((group) =>
    group.items.some((item) => isNavLinkActive(pathname, item.to)),
  );
  return found ? found.id : null;
}
