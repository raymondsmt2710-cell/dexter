"""Laporan perkiraan awal proyek dalam format PDF dan Excel.

Isi laporan: data proyek, estimasi material (rumus, asumsi, satuan), RAB dengan
jejak harga (wilayah, sumber, tanggal), total, dan disclaimer.
"""

from __future__ import annotations

import re
from io import BytesIO
from typing import Any
from xml.sax.saxutils import escape

from openpyxl import Workbook
from openpyxl.styles import Font
from openpyxl.worksheet.worksheet import Worksheet
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from structcollapse import DISCLAIMER_ID
from structcollapse.assessment.project import ProjectInput
from structcollapse.estimate.estimate import PERKIRAAN_AWAL, EstimateLine
from structcollapse.estimate.rab import RabLine

_CATATAN_SNI = (
    "Edisi SNI 1727/1726/2847/1729 belum terverifikasi; laporan ini tidak "
    "menampilkan angka standar. Dimensi, tulangan, dan keputusan desain wajib "
    "dihitung dan disahkan insinyur sipil berwenang."
)

# Karakter kontrol selain tab/baris baru tidak aman di PDF/Excel.
_KARAKTER_TIDAK_AMAN = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_BATAS_SEL_PDF = 1000
_BATAS_SEL_EXCEL = 32000  # batas sel Excel 32767 karakter


def _bersihkan_teks(teks: str) -> str:
    """Ganti karakter kontrol yang tidak aman dengan spasi."""
    return _KARAKTER_TIDAK_AMAN.sub(" ", teks)


def _teks_pdf(nilai: object) -> str:
    """Siapkan teks aman dan terbatas panjangnya untuk sel PDF."""
    teks = _bersihkan_teks(str(nilai))
    if len(teks) > _BATAS_SEL_PDF:
        return teks[:_BATAS_SEL_PDF] + " ... (dipotong)"
    return teks


def _teks_excel(nilai: object) -> object:
    """Siapkan nilai aman untuk sel Excel (tanpa karakter kontrol)."""
    if isinstance(nilai, str):
        return _bersihkan_teks(nilai)[:_BATAS_SEL_EXCEL]
    return nilai


def _tulis_baris(ws: Worksheet, values: list[object]) -> None:
    """Tulis satu baris Excel dan paksa semua sel teks bertipe string.

    Teks pengguna yang diawali ``=``, ``+``, ``-``, atau ``@`` tidak boleh
    ditafsirkan sebagai formula oleh Excel (formula injection). Semua nilai
    string ditulis dengan ``data_type = "s"``.
    """
    aman = [_teks_excel(v) for v in values]
    ws.append(aman)
    for cell, nilai in zip(ws[ws.max_row], aman, strict=False):
        if isinstance(nilai, str):
            cell.data_type = "s"


def _rupiah(nilai: float) -> str:
    """Format angka rupiah sederhana, mis. ``Rp1.234.567``."""
    bulat = f"{nilai:,.0f}".replace(",", ".")
    return f"Rp{bulat}"


def _teks(nilai: object) -> str:
    """Format angka/teks untuk laporan tanpa notasi ilmiah yang membingungkan."""
    if isinstance(nilai, float):
        return f"{nilai:,.4f}".rstrip("0").rstrip(".").replace(",", ".")
    return str(nilai)


def _p(teks: str, style: ParagraphStyle) -> Paragraph:
    """Buat paragraf ReportLab dengan teks yang aman (di-escape dan dibatasi)."""
    return Paragraph(escape(_teks_pdf(teks)), style)


def buat_laporan_pdf(
    project: ProjectInput,
    lines: list[EstimateLine],
    rab: list[RabLine],
    total: float,
) -> bytes:
    """Rakit laporan PDF berisi data proyek, estimasi material, dan RAB."""
    styles = getSampleStyleSheet()
    judul = styles["Title"]
    h2 = ParagraphStyle(
        "DexterH2", parent=styles["Heading2"], fontSize=11, spaceBefore=8, spaceAfter=4
    )
    body = ParagraphStyle("DexterBody", parent=styles["BodyText"], fontSize=8.5, leading=11)
    kecil = ParagraphStyle("DexterSmall", parent=styles["BodyText"], fontSize=7, leading=9)

    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=14 * mm,
        rightMargin=14 * mm,
        topMargin=14 * mm,
        bottomMargin=14 * mm,
        title=_teks_pdf(f"Laporan Perkiraan Awal - {project.nama}"),
        author="Dexter",
    )

    def tabel(header: list[str], baris: list[list[str]], lebar: list[float]) -> Table:
        data: list[list[Any]] = [[_p(h, kecil) for h in header]]
        data.extend([_p(sel, kecil) for sel in row] for row in baris)
        t = Table(data, colWidths=lebar, repeatRows=1)
        t.setStyle(
            TableStyle(
                [
                    ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e2e8f0")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 3),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 3),
                    ("TOPPADDING", (0, 0), (-1, -1), 2),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
                ]
            )
        )
        return t

    story: list[Any] = [
        _p(f"Laporan {PERKIRAAN_AWAL.title()} - {project.nama}", judul),
        Spacer(1, 4),
        _p(f"Disclaimer: {DISCLAIMER_ID}", body),
        Spacer(1, 4),
        _p("Data Proyek", h2),
        tabel(
            ["Field", "Nilai"],
            [
                ["Nama", project.nama],
                ["Fungsi", project.fungsi],
                ["Lokasi", f"{project.kabupaten}, {project.provinsi}"],
                ["Luas lantai", f"{_teks(project.luas_m2)} m²"],
                ["Jumlah lantai", str(project.jumlah_lantai)],
                ["Tinggi lantai", f"{_teks(project.tinggi_lantai_m)} m"],
                ["Sistem struktur", project.sistem_struktur],
                ["Catatan", project.catatan or "-"],
            ],
            [38 * mm, 144 * mm],
        ),
        _p(f"Estimasi Material ({PERKIRAAN_AWAL})", h2),
        tabel(
            ["Material", "Volume", "Satuan", "Rumus", "Asumsi"],
            [
                [
                    line.material,
                    _teks(line.volume),
                    line.satuan,
                    line.rumus,
                    line.asumsi,
                ]
                for line in lines
            ],
            [20 * mm, 20 * mm, 13 * mm, 57 * mm, 72 * mm],
        ),
        _p(f"RAB ({PERKIRAAN_AWAL})", h2),
        tabel(
            ["Material", "Volume", "Satuan", "Harga", "Subtotal", "Wilayah", "Sumber", "Tanggal"],
            [
                [
                    r.material,
                    _teks(r.volume),
                    r.satuan,
                    _rupiah(r.harga),
                    _rupiah(r.subtotal),
                    r.wilayah,
                    r.sumber,
                    r.tanggal,
                ]
                for r in rab
            ],
            [18 * mm, 18 * mm, 12 * mm, 23 * mm, 25 * mm, 20 * mm, 40 * mm, 26 * mm],
        ),
        Spacer(1, 6),
        _p(f"Total RAB ({PERKIRAAN_AWAL}): {_rupiah(total)}", h2),
        _p(_CATATAN_SNI, body),
        Spacer(1, 4),
        _p(
            "Rumus dan asumsi tiap baris RAB sama dengan baris estimasi material di atas. "
            "Harga satuan wajib disurvei ulang sesuai wilayah dan tanggal pemakaian.",
            kecil,
        ),
    ]
    doc.build(story)
    hasil: bytes = buffer.getvalue()
    return hasil


def buat_laporan_excel(
    project: ProjectInput,
    lines: list[EstimateLine],
    rab: list[RabLine],
    total: float,
) -> bytes:
    """Rakit laporan Excel (.xlsx) berisi data proyek, estimasi, dan RAB."""
    wb = Workbook()
    ws = wb.active
    ws.title = "Laporan"

    tebal = Font(bold=True)
    _tulis_baris(ws, [f"Laporan {PERKIRAAN_AWAL.title()} - {project.nama}"])
    ws["A1"].font = Font(bold=True, size=14)
    _tulis_baris(ws, ["Disclaimer", DISCLAIMER_ID])
    _tulis_baris(ws, [])

    _tulis_baris(ws, ["Data Proyek"])
    ws.cell(row=ws.max_row, column=1).font = tebal
    for label, nilai in [
        ("Nama", project.nama),
        ("Fungsi", project.fungsi),
        ("Lokasi", f"{project.kabupaten}, {project.provinsi}"),
        ("Luas lantai (m²)", project.luas_m2),
        ("Jumlah lantai", project.jumlah_lantai),
        ("Tinggi lantai (m)", project.tinggi_lantai_m),
        ("Sistem struktur", project.sistem_struktur),
        ("Catatan", project.catatan),
    ]:
        _tulis_baris(ws, [label, nilai])
    _tulis_baris(ws, [])

    _tulis_baris(ws, [f"Estimasi Material ({PERKIRAAN_AWAL})"])
    ws.cell(row=ws.max_row, column=1).font = tebal
    _tulis_baris(ws, ["Material", "Volume", "Satuan", "Rumus", "Asumsi"])
    for cell in ws[ws.max_row]:
        cell.font = tebal
    for line in lines:
        _tulis_baris(ws, [line.material, line.volume, line.satuan, line.rumus, line.asumsi])
    _tulis_baris(ws, [])

    _tulis_baris(ws, [f"RAB ({PERKIRAAN_AWAL})"])
    ws.cell(row=ws.max_row, column=1).font = tebal
    _tulis_baris(
        ws,
        [
            "Material",
            "Volume",
            "Satuan",
            "Harga",
            "Subtotal",
            "Wilayah",
            "Sumber",
            "Tanggal",
            "Rumus",
            "Asumsi",
        ],
    )
    for cell in ws[ws.max_row]:
        cell.font = tebal
    for r in rab:
        _tulis_baris(
            ws,
            [
                r.material,
                r.volume,
                r.satuan,
                r.harga,
                r.subtotal,
                r.wilayah,
                r.sumber,
                r.tanggal,
                r.rumus,
                r.asumsi,
            ],
        )
    _tulis_baris(ws, ["Total RAB", total])
    ws.cell(row=ws.max_row, column=1).font = tebal
    _tulis_baris(ws, [])
    _tulis_baris(ws, [_CATATAN_SNI])

    lebar = {"A": 22, "B": 14, "C": 10, "D": 18, "E": 18, "F": 16, "G": 30, "H": 14}
    for kolom, nilai in lebar.items():
        ws.column_dimensions[kolom].width = nilai
    for kolom in ("I", "J"):
        ws.column_dimensions[kolom].width = 45

    buffer = BytesIO()
    wb.save(buffer)
    hasil: bytes = buffer.getvalue()
    return hasil


__all__ = ["buat_laporan_excel", "buat_laporan_pdf"]
