"""Ringkasan agregat dan Markdown kawasan multi-unit.

Semua angka agregat hanya dihitung dari data unit yang sudah ada. Total RAB
kawasan memakai harga contoh bawaan dan selalu ditandai sebagai perkiraan
awal; tidak ada harga wilayah yang dikarang dan tidak ada KDB/KLB atau biaya
infrastruktur tapak yang dihitung.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from xml.sax.saxutils import escape

from structcollapse import DISCLAIMER_ID
from structcollapse.assessment.kawasan import KawasanInput, ZonaInput
from structcollapse.assessment.project import ProjectInput
from structcollapse.estimate.estimate import PERKIRAAN_AWAL, estimate_material
from structcollapse.estimate.prices import DEFAULT_PRICES
from structcollapse.estimate.rab import susun_rab

_DATA_HILANG_KAWASAN: tuple[str, ...] = (
    "Denah tapak, batas lahan, dan jarak antarbangunan.",
    "Koefisien dasar bangunan/hijau (KDB/KDH) dan ketentuan zonasi dari instansi resmi.",
    "Data uji tanah (sondir/boring, muka air tanah) per unit; Dexter tidak menentukan "
    "pondasi tanpa data ini.",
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


@dataclass(frozen=True)
class RingkasanZona:
    """Agregat satu zona: jumlah unit, luas lantai, dan perkiraan RAB."""

    id: int
    nama: str
    jenis: str
    luas_m2: float | None
    jumlah_unit: int
    luas_lantai_m2: float
    perkiraan_rab: float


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


def hitung_ringkasan_per_zona(
    zona: Sequence[tuple[int, ZonaInput]],
    projects: Sequence[tuple[int, ProjectInput, int | None]],
) -> list[RingkasanZona]:
    """Hitung agregat per zona dari daftar zona dan unit (dengan ``zona_id``).

    Unit yang belum punya zona tidak dimasukkan ke ringkasan zona mana pun,
    tetapi tetap dihitung pada total kawasan oleh ``hitung_ringkasan_kawasan``.
    """
    hasil: list[RingkasanZona] = []
    for zona_id, data in zona:
        unit_zona = [(pid, proj) for pid, proj, zid in projects if zid == zona_id]
        agregat = hitung_ringkasan_kawasan(unit_zona)
        hasil.append(
            RingkasanZona(
                id=zona_id,
                nama=data.nama,
                jenis=data.jenis,
                luas_m2=data.luas_m2,
                jumlah_unit=agregat.jumlah_unit,
                luas_lantai_m2=agregat.luas_lantai_total_m2,
                perkiraan_rab=agregat.perkiraan_rab_total,
            )
        )
    return hasil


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
    *,
    zona: Sequence[tuple[int, ZonaInput]] = (),
    project_zona: Mapping[int, int | None] | None = None,
    koneksi: Sequence[tuple[int, int, str]] = (),
) -> str:
    """Rakit ringkasan kawasan dalam Markdown untuk diunduh pengguna."""
    agregat = hitung_ringkasan_kawasan(projects)
    peta_zona = project_zona or {}
    projects_zona = [(pid, proj, peta_zona.get(pid)) for pid, proj in projects]
    zona_ringkas = hitung_ringkasan_per_zona(zona, projects_zona) if zona else []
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
                [
                    "ID Proyek",
                    "Nama unit",
                    "Fungsi",
                    "Luas (m2)",
                    "Lantai",
                    "Luas lantai (m2)",
                    "Perkiraan RAB",
                ],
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

    if zona:
        lines.extend(["", "## Zona kawasan", ""])
        lines.extend(
            _baris_tabel(
                [
                    "ID Zona",
                    "Nama zona",
                    "Jenis",
                    "Luas zona (m2)",
                    "Jumlah unit",
                    "Luas lantai (m2)",
                    "Perkiraan RAB",
                ],
                [
                    [
                        item.id,
                        item.nama,
                        item.jenis,
                        f"{item.luas_m2:.2f}" if item.luas_m2 is not None else "belum diisi",
                        item.jumlah_unit,
                        f"{item.luas_lantai_m2:.2f}",
                        _rupiah(item.perkiraan_rab),
                    ]
                    for item in zona_ringkas
                ],
            )
        )
    if koneksi:
        lines.extend(["", "## Koneksi antarzona", ""])
        lines.extend(
            _baris_tabel(
                ["Zona A", "Zona B", "Jenis"],
                [[f"zona #{a}", f"zona #{b}", jenis] for a, b, jenis in koneksi],
            )
        )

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


_WARNA_ZONA = {
    "pendidikan": "#dbeafe",
    "permukiman": "#dcfce7",
    "komersial": "#fef3c7",
    "pelayanan": "#fce7f3",
    "rekreasi": "#d1fae5",
    "infrastruktur": "#e5e7eb",
}


def _posisi_zona(
    zona: Sequence[tuple[int, ZonaInput]],
) -> dict[int, tuple[float, float]]:
    """Tentukan titik tengah zona pada kanvas 0-100; auto-grid bila kosong."""
    hasil: dict[int, tuple[float, float]] = {}
    for index, (zona_id, data) in enumerate(zona):
        if data.posisi_x is not None and data.posisi_y is not None:
            hasil[zona_id] = (data.posisi_x, data.posisi_y)
            continue
        kolom = index % 3
        baris = index // 3
        x = 18.0 + kolom * 32.0
        y = min(85.0, 18.0 + baris * 24.0)
        hasil[zona_id] = (x, y)
    return hasil


def gambar_peta_kawasan_svg(
    kawasan: KawasanInput,
    zona: Sequence[tuple[int, ZonaInput]],
    unit: Sequence[tuple[int, str, int | None]],
    koneksi: Sequence[tuple[int, int, str]] = (),
) -> str:
    """Gambar peta skematis 2D kawasan sebagai SVG (bukan denah to-scale).

    Args:
        kawasan: Data kawasan untuk judul peta.
        zona: Pasangan ``(id_zona, ZonaInput)``.
        unit: Daftar ``(id_proyek, nama_unit, id_zona)``; ``id_zona`` boleh None.
        koneksi: Daftar ``(zona_a, zona_b, jenis)``.

    Returns:
        String SVG siap dikirim dengan ``image/svg+xml``.
    """
    lebar, tinggi = 900, 620
    kiri, atas, lebar_kanvas, tinggi_kanvas = 50, 50, 800, 480
    posisi = _posisi_zona(zona)

    def koordinat(x: float, y: float) -> tuple[float, float]:
        return (
            kiri + (x / 100.0) * lebar_kanvas,
            atas + (y / 100.0) * tinggi_kanvas,
        )

    units_per_zona: dict[int, list[tuple[int, str]]] = {}
    unit_tanpa_zona: list[tuple[int, str]] = []
    for pid, nama, zona_id in unit:
        if zona_id is not None and zona_id in posisi:
            units_per_zona.setdefault(zona_id, []).append((pid, nama))
        else:
            unit_tanpa_zona.append((pid, nama))

    parts: list[str] = [
        (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {lebar} {tinggi}" '
            f'width="{lebar}" height="{tinggi}" role="img" '
            f'aria-label="Peta skematis kawasan {escape(kawasan.nama)}">'
        ),
        f"<title>Peta skematis kawasan — {escape(kawasan.nama)}</title>",
        (
            "<desc>Peta skematis, bukan denah to-scale. Blok mewakili zona, titik mewakili "
            "unit bangunan, garis mewakili koneksi antarzona, dan lingkaran hijau simbol "
            "vegetasi.</desc>"
        ),
        f'<rect x="0" y="0" width="{lebar}" height="{tinggi}" fill="#fafaf7" />',
        f'<rect x="{kiri}" y="{atas}" width="{lebar_kanvas}" height="{tinggi_kanvas}" '
        'fill="#f5f5ef" stroke="#9ca3af" stroke-width="2" stroke-dasharray="8 6" />',
        (
            f'<text x="{kiri}" y="26" font-family="sans-serif" font-size="16" font-weight="700" '
            f'fill="#111827">Peta skematis kawasan — {escape(kawasan.nama)}</text>'
        ),
        (
            f'<text x="{kiri}" y="{tinggi - 22}" font-family="sans-serif" font-size="11" '
            'fill="#4b5563">Peta skematis, bukan denah to-scale. Blok = zona, titik = unit, '
            "garis = koneksi antarzona, lingkaran hijau = simbol vegetasi.</text>"
        ),
    ]

    # Koneksi digambar lebih dulu agar tidak menutupi blok zona.
    for zona_a, zona_b, jenis in koneksi:
        if zona_a not in posisi or zona_b not in posisi:
            continue
        ax, ay = koordinat(*posisi[zona_a])
        bx, by = koordinat(*posisi[zona_b])
        putus = ' stroke-dasharray="6 6"' if jenis in {"pedestrian", "jalur_hijau"} else ""
        parts.append(
            f'<line class="koneksi" data-jenis="{escape(jenis)}" x1="{ax:.1f}" y1="{ay:.1f}" '
            f'x2="{bx:.1f}" y2="{by:.1f}" stroke="#6b7280" stroke-width="3"{putus}>'
            f"<title>Koneksi {escape(jenis)}</title></line>"
        )

    # Vegetasi: simbol deterministik di sekitar tepi kanvas (bukan data lapangan).
    for vx, vy, radius in (
        (35, 95, 12),
        (70, 540, 14),
        (860, 110, 13),
        (820, 540, 16),
        (430, 590, 11),
        (240, 585, 12),
        (670, 590, 12),
    ):
        parts.append(
            '<g class="vegetasi"><title>Vegetasi (simbol skematis)</title>'
            f'<circle cx="{vx}" cy="{vy}" r="{radius}" fill="#86efac" stroke="#166534" '
            'stroke-width="1.5" />'
            f'<line x1="{vx}" y1="{vy}" x2="{vx}" y2="{vy + radius + 6}" stroke="#166534" '
            'stroke-width="2" />'
            "</g>"
        )

    for zona_id, data in zona:
        cx, cy = koordinat(*posisi[zona_id])
        setengah_lebar, setengah_tinggi = 95, 58
        x = cx - setengah_lebar
        y = cy - setengah_tinggi
        warna = _WARNA_ZONA.get(data.jenis, "#f3f4f6")
        jumlah_unit = len(units_per_zona.get(zona_id, []))
        parts.append(
            f'<g class="zona" data-zona-id="{zona_id}" data-jenis="{escape(data.jenis)}">'
            f"<title>{escape(data.nama)} — {escape(data.jenis)}, {jumlah_unit} unit</title>"
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{2 * setengah_lebar}" '
            f'height="{2 * setengah_tinggi}" rx="10" fill="{warna}" '
            'stroke="#1f2937" stroke-width="2" />'
            f'<text x="{cx:.1f}" y="{y + 22:.1f}" text-anchor="middle" '
            f'font-family="sans-serif" font-size="13" font-weight="700" fill="#111827">'
            f"{escape(data.nama[:24])}</text>"
            f'<text x="{cx:.1f}" y="{y + 39:.1f}" text-anchor="middle" '
            f'font-family="sans-serif" font-size="10" fill="#374151">{escape(data.jenis)} · '
            f"{jumlah_unit} unit</text>"
        )
        unit_zona = units_per_zona.get(zona_id, [])
        for indeks, (_pid, nama) in enumerate(unit_zona):
            kolom = indeks % 4
            baris = indeks // 4
            ux = cx - 60 + kolom * 40
            uy = y + 72 + baris * 16
            parts.append(
                f'<g class="unit"><title>{escape(nama)}</title>'
                f'<circle cx="{ux:.1f}" cy="{uy:.1f}" r="6" fill="#1d4ed8" '
                'stroke="#ffffff" stroke-width="1.5" />'
                f'<text x="{ux:.1f}" y="{uy + 20:.1f}" text-anchor="middle" '
                f'font-family="sans-serif" font-size="8" fill="#1e3a8a">{escape(nama[:10])}</text>'
                "</g>"
            )
        parts.append("</g>")

    if not zona:
        parts.append(
            f'<text x="{kiri + lebar_kanvas / 2:.1f}" y="{atas + tinggi_kanvas / 2:.1f}" '
            'text-anchor="middle" font-family="sans-serif" font-size="14" fill="#6b7280">'
            "Belum ada zona. Tambahkan zona untuk mengelompokkan unit.</text>"
        )
    if unit_tanpa_zona:
        daftar = ", ".join(f"{nama} (#{pid})" for pid, nama in unit_tanpa_zona)
        parts.append(
            f'<text x="{kiri}" y="{tinggi - 42}" font-family="sans-serif" font-size="11" '
            f'fill="#374151">Unit belum berzona: {escape(daftar[:150])}</text>'
        )

    parts.append("</svg>")
    return "\n".join(parts)


__all__ = [
    "RingkasanKawasan",
    "RingkasanUnit",
    "RingkasanZona",
    "buat_ringkasan_kawasan_markdown",
    "gambar_peta_kawasan_svg",
    "hitung_ringkasan_kawasan",
    "hitung_ringkasan_per_zona",
]
