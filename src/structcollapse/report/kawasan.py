"""Ringkasan agregat dan Markdown kawasan multi-unit.

Semua angka agregat hanya dihitung dari data unit yang sudah ada. Total RAB
kawasan memakai harga contoh bawaan dan selalu ditandai sebagai perkiraan
awal; tidak ada harga wilayah yang dikarang dan tidak ada KDB/KLB atau biaya
infrastruktur tapak yang dihitung.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from structcollapse import DISCLAIMER_ID
from structcollapse.assessment.kawasan import KawasanInput
from structcollapse.assessment.project import ProjectInput
from structcollapse.estimate.estimate import PERKIRAAN_AWAL, estimate_material
from structcollapse.estimate.prices import DEFAULT_PRICES
from structcollapse.estimate.rab import susun_rab

_DATA_HILANG_KAWASAN: tuple[str, ...] = (
    "Denah tapak, batas lahan, dan jarak antarbangunan.",
    "Koefisien dasar bangunan/hijau (KDB/KDH) dan ketentuan zonasi dari instansi resmi.",
    "Data uji tanah (sondir/boring, muka air tanah) per unit; Dexter tidak menentukan pondasi tanpa data ini.",
    "Fasilitas bersama, jalan, drainase, utilitas, dan biaya infrastruktur tapak.",
    "Survei harga wilayah, sumber, dan tanggal yang berlaku untuk RAB tiap unit.",
)


@dataclass(frozen=True)
class RingkasanUnit:
    """Ringkasan satu unit bangunan di dalam kawasan."""

    id: int
    nama: str
    fungsi: str
    luas_m2: float
    jumlah_lantai: int
    luas_lantai_m2: float
    perkiraan_rab: float


@dataclass(frozen=True)
class RingkasanKawasan:
    """Agregat kawasan beserta peringatan integritasnya."""

    unit: list[RingkasanUnit]
    jumlah_unit: int
    luas_lantai_total_m2: float
    perkiraan_rab_total: float
    peringatan: list[str]
    data_hilang: list[str]
    label: str = PERKIRAAN_AWAL
    disclaimer: str = DISCLAIMER_ID


def _rab_unit(project: ProjectInput) -> float:
    """Hitung total RAB perkiraan awal satu unit dengan harga contoh."""
    lines = estimate_material(project.luas_m2, project.jumlah_lantai)
    _, total = susun_rab(lines, list(DEFAULT_PRICES))
    return total


def _peringatan_harga_contoh() -> list[str]:
    """Peringatan eksplisit bahwa total kawasan memakai harga contoh."""
    contoh = DEFAULT_PRICES[0]
    return [
        (
            "Total RAB kawasan memakai harga contoh bawaan "
            f"(wilayah {contoh.wilayah}, sumber {contoh.sumber}, tanggal {contoh.tanggal}) "
            "dan bukan harga wilayah kawasan. Buka RAB tiap unit untuk memasukkan harga daerah."
        ),
        (
            "Total kawasan hanya menjumlahkan unit bangunan; belum termasuk biaya "
            "infrastruktur tapak, jalan, drainase, utilitas, atau fasilitas bersama."
        ),
    ]


def hitung_ringkasan_kawasan(
    projects: Sequence[tuple[int, ProjectInput]],
) -> RingkasanKawasan:
    """Hitung ringkasan agregat dari daftar ``(id, ProjectInput)`` unit.

    Args:
        projects: Pasangan id proyek dan data proyek tervalidasi.

    Returns:
        ``RingkasanKawasan`` berisi ringkasan tiap unit dan totalnya.
    """
    unit: list[RingkasanUnit] = []
    total_luas = 0.0
    total_rab = 0.0
    for project_id, project in projects:
        luas_lantai = project.luas_m2 * project.jumlah_lantai
        rab = _rab_unit(project)
        total_luas += luas_lantai
        total_rab += rab
        unit.append(
            RingkasanUnit(
                id=project_id,
                nama=project.nama,
                fungsi=project.fungsi,
                luas_m2=project.luas_m2,
                jumlah_lantai=project.jumlah_lantai,
                luas_lantai_m2=luas_lantai,
                perkiraan_rab=rab,
            )
        )
    return RingkasanKawasan(
        unit=unit,
        jumlah_unit=len(unit),
        luas_lantai_total_m2=total_luas,
        perkiraan_rab_total=total_rab,
        peringatan=_peringatan_harga_contoh(),
        data_hilang=list(_DATA_HILANG_KAWASAN),
    )


def _sel(nilai: object, kosong: str = "-") -> str:
    teks = "" if nilai is None else str(nilai).strip()
    if not teks:
        return kosong
    return teks.replace("|", "\\|").replace("\r\n", " ").replace("\r", " ").replace("\n", " ")


def _baris_tabel(header: Sequence[str], rows: Sequence[Sequence[object]]) -> list[str]:
    lines = [
        "| " + " | ".join(header) + " |",
        "| " + " | ".join("---" for _ in header) + " |",
    ]
    for row in rows:
        cells = [_sel(cell) for cell in row]
        lines.append("| " + " | ".join(cells) + " |")
    return lines


def _rupiah(nilai: float) -> str:
    bulat = f"{nilai:,.0f}".replace(",", ".")
    return f"Rp{bulat}"


def buat_ringkasan_kawasan_markdown(
    kawasan: KawasanInput,
    projects: Sequence[tuple[int, ProjectInput]],
) -> str:
    """Rakit ringkasan kawasan dalam Markdown untuk diunduh pengguna."""
    agregat = hitung_ringkasan_kawasan(projects)
    lines: list[str] = [
        f"# Ringkasan Kawasan — {_sel(kawasan.nama, 'Tanpa nama')}",
        "",
        f"> **Status: {PERKIRAAN_AWAL}.** {DISCLAIMER_ID}",
        "",
        "## Data tapak",
        "",
    ]
    lines.extend(
        _baris_tabel(
            ["Field", "Nilai"],
            [
                ["Nama kawasan", kawasan.nama],
                ["Jenis", kawasan.jenis],
                ["Alamat", kawasan.alamat or "belum diisi"],
                ["Provinsi", kawasan.provinsi],
                ["Kabupaten/kota", kawasan.kabupaten],
                [
                    "Luas tanah (m2)",
                    kawasan.luas_tanah_m2 if kawasan.luas_tanah_m2 is not None else "belum diisi",
                ],
                ["Catatan", kawasan.catatan or "-"],
            ],
        )
    )
    lines.extend(["", "## Unit bangunan", ""])
    if agregat.unit:
        lines.extend(
            _baris_tabel(
                ["ID Proyek", "Nama unit", "Fungsi", "Luas (m2)", "Lantai", "Luas lantai (m2)", "Perkiraan RAB"],
                [
                    [
                        unit.id,
                        unit.nama,
                        unit.fungsi,
                        f"{unit.luas_m2:.2f}",
                        unit.jumlah_lantai,
                        f"{unit.luas_lantai_m2:.2f}",
                        _rupiah(unit.perkiraan_rab),
                    ]
                    for unit in agregat.unit
                ],
            )
        )
    else:
        lines.append("Belum ada unit bangunan di kawasan ini.")

    lines.extend(
        [
            "",
            "## Total kawasan",
            "",
            f"Jumlah unit: {agregat.jumlah_unit}",
            "",
            "Rumus luas lantai unit: `luas_m2 x jumlah_lantai`.",
            f"Total luas lantai: {agregat.luas_lantai_total_m2:.2f} m2.",
            "",
            (
                "Perkiraan RAB kawasan dihitung dari estimasi material tiap unit dikali "
                "harga contoh bawaan; hasil adalah "
                f"{PERKIRAAN_AWAL}."
            ),
            f"Total perkiraan RAB (harga contoh): {_rupiah(agregat.perkiraan_rab_total)}.",
            "",
            "### Peringatan",
            "",
        ]
    )
    for item in agregat.peringatan:
        lines.append(f"- {item}")

    lines.extend(["", "## Data yang belum tersedia", ""])
    for item in agregat.data_hilang:
        lines.append(f"- {item}")

    lines.extend(
        [
            "",
            "## Catatan",
            "",
            (
                "Ringkasan ini hanya merangkum data yang tersedia dan tidak menambah "
                "angka atau kesimpulan baru. Dimensi, tulangan, dan keputusan pondasi "
                "tetap wajib dihitung dan disahkan insinyur sipil berwenang."
            ),
            "",
        ]
    )
    return "\n".join(lines)


__all__ = [
    "RingkasanKawasan",
    "RingkasanUnit",
    "buat_ringkasan_kawasan_markdown",
    "hitung_ringkasan_kawasan",
]
