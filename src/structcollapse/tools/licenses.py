"""Audit lisensi dependensi.

Apa yang dilakukan
==================
Membaca metadata paket yang terpasang, mengelompokkan lisensi berdasarkan
RISIKO untuk penggunaan komersial, dan menghasilkan
`docs/DEPENDENCY_LICENSES.md`.

Mengapa ini penting (aturan #2)
===============================
Proyek ini memakai OpenSeesPy yang lisensinya MEMBATASI penggunaan
komersial. Risiko seperti itu harus terlihat otomatis setiap kali dependensi
ditambah, bukan mengandalkan ingatan.

Klasifikasi yang dipakai:
  SAFE        : MIT/BSD/Apache/PSF - aman untuk komersial, cukup sertakan notice
  CAUTION     : LGPL/MPL - boleh komersial dengan syarat tambahan
  RISKY       : GPL/AGPL - mewajibkan sumber dibuka, hindari untuk produk tertutup
  RESTRICTED  : lisensi khusus/non-standar - WAJIB dibaca manual
  UNKNOWN     : tidak terdeteksi - WAJIB diperiksa manual

Pemakaian:
    python -m structcollapse.tools.licenses
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from collections.abc import Iterable
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path

RISK_SAFE = "SAFE"
RISK_CAUTION = "CAUTION"
RISK_RISKY = "RISKY"
RISK_RESTRICTED = "RESTRICTED"
RISK_UNKNOWN = "UNKNOWN"

RISK_ORDER = [RISK_RISKY, RISK_RESTRICTED, RISK_UNKNOWN, RISK_CAUTION, RISK_SAFE]


class Risk(StrEnum):
    """Tingkat risiko lisensi untuk penggunaan komersial."""

    SAFE = RISK_SAFE
    CAUTION = RISK_CAUTION
    RISKY = RISK_RISKY
    RESTRICTED = RISK_RESTRICTED
    UNKNOWN = RISK_UNKNOWN


# ---------------------------------------------------------------------- #
# Basis pengetahuan lisensi.
# Keys = pola regex (lowercase) yang dicocokkan ke string lisensi/metadata.
# ---------------------------------------------------------------------- #
_RISK_PATTERNS: list[tuple[str, Risk]] = [
    # GPL/AGPL harus dideteksi LEBIH DULU sebelum pola generik "gpl".
    (r"agpl", Risk.RISKY),
    (r"affero", Risk.RISKY),
    (r"\bgpl[- ]?v?[23]", Risk.RISKY),
    (r"gnu general public", Risk.RISKY),
    # LGPL/MPL: copyleft lemah.
    (r"lgpl", Risk.CAUTION),
    (r"lesser general public", Risk.CAUTION),
    (r"mozilla public", Risk.CAUTION),
    (r"\bmpl[- ]?2", Risk.CAUTION),
    # Lisensi UC Berkeley untuk OpenSees: kasus khusus paling penting.
    (r"regents of the university of california", Risk.RESTRICTED),
    # Permissive.
    (r"\bmit\b", Risk.SAFE),
    (r"bsd", Risk.SAFE),
    (r"apache", Risk.SAFE),
    (r"psf", Risk.SAFE),
    (r"python software foundation", Risk.SAFE),
    (r"isc\b", Risk.SAFE),
    (r"mozilla.*public.*2.*permissive", Risk.SAFE),
]

# Penjelasan khusus per paket, untuk paket yang lisensinya sering salah baca
# oleh alat otomatis (mis. OpenSeesPy melaporkan "LICENSE.md").
_PACKAGE_NOTES: dict[str, tuple[Risk, str]] = {
    "structcollapse": (
        Risk.RESTRICTED,
        "Paket ini sendiri. Lisensi belum ditetapkan pemilik proyek. "
        "Pilih lisensi sebelum dipublikasikan (mis. MIT untuk kode, atau "
        "proprietary bila akan dijual). Lihat docs/LICENSES.md.",
    ),
    "openseespy": (
        Risk.RESTRICTED,
        "Lisensi UC Berkeley: izin gratis HANYA untuk pendidikan/penelitian/"
        "nirlaba (non-komersial), atau untuk kepentingan internal entitas lain. "
        "Distribusi komersial WAJIB izin dari UC Office of Technology Licensing. "
        "BUKAN open source menurut definisi OSI. Baca docs/LICENSES.md.",
    ),
    "openseespywin": (
        Risk.RESTRICTED,
        "Bagian dari distribusi OpenSeesPy. Lihat catatan openseespy.",
    ),
    "psycopg": (
        Risk.CAUTION,
        "LGPL-3.0: boleh dipakai komersial bila ditautkan sebagai library "
        "terpisah (tidak dimodifikasi & tidak ditanam statis).",
    ),
    "psycopg-binary": (
        Risk.CAUTION,
        "Biner LGPL-3.0 dari psycopg. Lihat catatan psycopg.",
    ),
    "ifcopenshell": (
        Risk.CAUTION,
        "LGPL-3.0: aman untuk komersial bila dipakai sebagai dependensi "
        "terpisah tanpa modifikasi. Modifikasi wajib dibuka dengan LGPL.",
    ),
}


@dataclass
class PackageLicense:
    """Informasi lisensi satu paket terpasang.

    Attributes:
        name: Nama paket.
        version: Versi terpasang.
        license_text: Teks lisensi dari metadata.
        risk: Klasifikasi risiko.
        note: Catatan khusus (kosong bila tidak ada).
    """

    name: str
    version: str
    license_text: str
    risk: Risk
    note: str = ""

    def to_dict(self) -> dict[str, str]:
        """Representasi dictionary untuk ekspor JSON."""
        return {
            "name": self.name,
            "version": self.version,
            "license": self.license_text,
            "risk": self.risk.value,
            "note": self.note,
        }


def classify_license(license_text: str) -> Risk:
    """Klasifikasikan teks lisensi menjadi tingkat risiko.

    Args:
        license_text: Teks lisensi dari metadata paket.

    Returns:
        `Risk` hasil klasifikasi. Bila tidak cocok dengan pola mana pun,
        mengembalikan `Risk.UNKNOWN` (bukan `SAFE`, supaya risiko tidak
        tersembunyi).

    Example:
        >>> classify_license("MIT License").value
        'SAFE'
        >>> classify_license("GNU General Public License v3").value
        'RISKY'
        >>> classify_license("LICENSE.md").value
        'UNKNOWN'
    """
    lowered = license_text.lower()
    if not lowered.strip():
        return Risk.UNKNOWN
    for pattern, risk in _RISK_PATTERNS:
        if re.search(pattern, lowered):
            return risk
    # Tangkap pola copyleft generik tanpa versi.
    if "general public license" in lowered:
        return Risk.RISKY
    return Risk.UNKNOWN


def _run_pip_licenses() -> list[dict[str, str]]:
    """Jalankan `pip-licenses` dan kembalikan hasil JSON.

    Returns:
        Daftar dictionary {Name, Version, License} per paket terpasang.

    Raises:
        RuntimeError: Bila pip-licenses tidak terpasang atau gagal.
    """
    try:
        completed = subprocess.run(
            [sys.executable, "-m", "piplicenses", "--format=json", "--with-system"],
            capture_output=True,
            text=True,
            check=False,
            timeout=180,
        )
    except FileNotFoundError as exc:  # pragma: no cover - lingkungan
        raise RuntimeError(
            "pip-licenses tidak terpasang. Jalankan: pip install pip-licenses"
        ) from exc

    if completed.returncode != 0:
        raise RuntimeError(
            "pip-licenses gagal. Pasang dengan: pip install -e '.[dev]'\n"
            f"stderr: {completed.stderr.strip()[:500]}"
        )
    parsed: list[dict[str, str]] = json.loads(completed.stdout)
    return parsed


def collect_licenses(records: Iterable[dict[str, str]]) -> list[PackageLicense]:
    """Ubah catatan mentah pip-licenses menjadi objek berisiko.

    Args:
        records: Catatan mentah dari pip-licenses.

    Returns:
        Daftar `PackageLicense` terurut dari risiko tertinggi.
    """
    result: list[PackageLicense] = []
    for record in records:
        name = record.get("Name", "?").strip()
        version = record.get("Version", "?").strip()
        license_text = record.get("License", "").strip()

        note_risk = _PACKAGE_NOTES.get(name.lower())
        if note_risk is not None:
            risk, note = note_risk
        else:
            risk, note = classify_license(license_text), ""

        result.append(
            PackageLicense(
                name=name,
                version=version,
                license_text=license_text,
                risk=risk,
                note=note,
            )
        )

    result.sort(key=lambda p: (RISK_ORDER.index(p.risk), p.name.lower()))
    return result


# Karakter yang aman dicetak di konsol Windows (cp1252) saat Python berjalan
# dalam mode non-UTF8. Pengganti tipografis (em dash, tanda kurung sudut,
# dll.) adalah penyebab utama UnicodeEncodeError di cmd/PowerShell.
_CONSOLE_SAFE_MAP: dict[str, str] = {
    "\u2014": "-",  # em dash
    "\u2013": "-",  # en dash
    "\u2018": "'",  # kutip kiri
    "\u2019": "'",  # kutip kanan
    "\u201c": '"',  # kutip buka
    "\u201d": '"',  # kutip tutup
    "\u2026": "...",  # elipsis
    "\u2192": "->",  # panah
    "\u2265": ">=",
    "\u2264": "<=",
    "\u00b5": "u",  # micro
}


def make_console_safe(text: str) -> str:
    """Ganti karakter non-ASCII bermasalah agar aman dicetak di konsol apa pun.

    Args:
        text: Teks asli.

    Returns:
        Teks dengan karakter tipografis diganti ASCII. Bila masih ada
        karakter non-ASCII (mis. huruf beraksen), karakter itu dipertahankan
        karena konsol modern mendukungnya.
    """
    for source, replacement in _CONSOLE_SAFE_MAP.items():
        text = text.replace(source, replacement)
    return text


def render_markdown(packages: list[PackageLicense]) -> str:
    """Buat dokumen markdown audit lisensi.

    Args:
        packages: Daftar paket hasil `collect_licenses`.

    Returns:
        Teks markdown siap ditulis ke file.
    """
    counts: dict[Risk, int] = dict.fromkeys(Risk, 0)
    for pkg in packages:
        counts[pkg.risk] += 1

    lines: list[str] = [
        "# Audit Lisensi Dependensi (dibuat otomatis)",
        "",
        "> Dokumen ini DIBUAT OTOMATIS oleh `python -m structcollapse.tools.licenses`.",
        "> Jangan diedit manual. Periksa ulang setiap lisensi pada sumber resminya",
        "> sebelum memakai proyek ini untuk produk komersial: metadata otomatis",
        "> bisa salah, dan lisensi dapat berubah antar versi.",
        "",
        "## Ringkasan risiko",
        "",
        "| Tingkat | Jumlah | Arti untuk penggunaan komersial |",
        "|---------|--------|--------------------------------|",
        f"| RISKY | {counts[Risk.RISKY]} | GPL/AGPL: mewajibkan sumber dibuka |",
        f"| RESTRICTED | {counts[Risk.RESTRICTED]} | Lisensi khusus, WAJIB baca manual |",
        f"| UNKNOWN | {counts[Risk.UNKNOWN]} | Tidak terdeteksi, WAJIB periksa manual |",
        f"| CAUTION | {counts[Risk.CAUTION]} | LGPL/MPL: boleh dengan syarat |",
        f"| SAFE | {counts[Risk.SAFE]} | Permissive: boleh, cukup notice |",
        "",
    ]

    risky = [p for p in packages if p.risk in (Risk.RISKY, Risk.RESTRICTED, Risk.UNKNOWN)]
    if risky:
        lines.extend(
            [
                "## PERHATIAN: paket yang perlu tindakan",
                "",
                *[
                    f"- **{p.name} {p.version}** - `{p.license_text}` "
                    f"({p.risk.value}). {p.note}".rstrip()
                    for p in risky
                ],
                "",
            ]
        )
    else:
        lines.extend(["## Tidak ada paket berisiko terdeteksi", ""])

    lines.extend(
        [
            "## Daftar lengkap",
            "",
            "| Paket | Versi | Lisensi | Risiko |",
            "|-------|-------|---------|--------|",
        ]
    )
    for pkg in packages:
        license_short = pkg.license_text.replace("|", "/")[:60] or "(kosong)"
        lines.append(f"| {pkg.name} | {pkg.version} | {license_short} | {pkg.risk.value} |")

    lines.extend(
        [
            "",
            "---",
            "",
            "Dokumen ini bukan nasihat hukum. Untuk keputusan komersial, "
            "konsultasikan dengan penasihat hukum atau pemegang hak.",
            "",
        ]
    )
    return "\n".join(lines)


def main() -> int:
    """Entry point CLI audit lisensi.

    Returns:
        0 bila tidak ada paket RISKY/RESTRICTED, 1 bila ada (agar bisa
        dipakai sebagai gate di CI).
    """
    root = Path(__file__).resolve().parents[3]
    out_path = root / "docs" / "DEPENDENCY_LICENSES.md"

    try:
        records = _run_pip_licenses()
    except RuntimeError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    packages = collect_licenses(records)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(render_markdown(packages), encoding="utf-8")

    risky = [p for p in packages if p.risk in (Risk.RISKY, Risk.RESTRICTED)]
    unknown = [p for p in packages if p.risk is Risk.UNKNOWN]

    print(make_console_safe(f"Audit {len(packages)} paket ditulis ke {out_path}"))
    print(f"  RISKY/RESTRICTED : {len(risky)}")
    print(f"  UNKNOWN          : {len(unknown)}")
    for pkg in risky:
        print(f"    ! {pkg.name} {pkg.version}: {pkg.risk.value}")
    for pkg in unknown:
        print(f"    ? {pkg.name} {pkg.version}: lisensi tidak terdeteksi")

    return 1 if risky else 0


if __name__ == "__main__":
    raise SystemExit(main())


__all__ = [
    "PackageLicense",
    "Risk",
    "classify_license",
    "collect_licenses",
    "main",
    "render_markdown",
]
