"""Keputusan Fase 2: skenario kolom hilang dan kriteria kegagalan.

Modul ini mencatat keputusan teknik Fase 2 di SATU tempat, sehingga
pengguna bisa mengubahnya tanpa menyentuh logika analisis.

KEPUTUSAN YANG DIPAKAI (dengan alasan):

1. METODE PENGHAPUSAN KOLOM: seketika (instant removal), sesuai konsep
   *alternate load path* GSA / UFC 4-023-03. Prosedur standar untuk
   menilai ketahanan struktural dan lebih mudah diverifikasi daripada
   penghapusan bertahap dengan waktu.

   CATATAN PENTING (kejujuran ilmiah): penghapusan seketika memicu efek
   DINAMIS (redistribusi gaya dengan amplifikasi inersia). Analisis statik
   tidak menangkapnya. GSA mengatasinya dengan FAKTOR PEMBESARAN DINAMIS
   (DLF) pada beban. Default di sini 2.0.
   PERLU VERIFIKASI: nilai DLF harus diambil dari GSA (2003/2016)
   "Progressive Collapse Analysis and Design Guidelines" atau
   UFC 4-023-03 edisi yang berlaku. Nilai 2.0 adalah konvensi yang banyak
   dikutip, tetapi WAJIB dicek untuk proyek Anda.

2. KRITERIA KEGAGALAN ELEMEN: demand/capacity ratio (DCR) sebagai utama,
   dengan rotasi plastis sebagai kriteria sekunder (COMBINED).
   DCR lentur = max(|M_i|, |M_j|) / Mp.
   Bila DCR > 1.0 -> kapasitas lentur terlampaui.
   Bila rotasi plastis > 6 x rotasi leleh -> daktilitas lokal terlampaui.
   Keduanya adalah asumsi awal; lihat docs/PHASE2_LIMITATIONS.md.

3. URUTAN ANALISIS: iteratif (analisis ulang setelah setiap kegagalan).
   Ini yang membedakan "kegagalan lokal" dari "KERUNTUHAN PROGRESIF":
   kegagalan yang menjalar ke elemen lain dalam iterasi berikutnya.

4. DETEKSI KERUNTUHAN GLOBAL: (a) analisis tidak konvergen, (b) jumlah
   elemen gagal melebihi ambang relatif, atau (c) batas iterasi tercapai
   tanpa kestabilan.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum


class RemovalMethod(StrEnum):
    """Metode penghapusan elemen untuk skenario kolom hilang."""

    INSTANT = "instant"
    """Elemen dihapus seketika, lalu struktur dianalisis ulang.
    Sesuai konsep GSA/UFC alternate load path (dengan faktor dinamis)."""

    GRADUAL = "gradual"
    """Elemen dilemahkan bertahap. BELUM diimplementasikan (butuh
    analisis bertahap / time history, direncanakan Fase 8)."""


class FailureCriterion(StrEnum):
    """Kriteria yang dipakai untuk menyatakan satu elemen gagal."""

    DCR = "dcr"
    """Demand/capacity ratio melebihi ambang. Kriteria utama."""

    PLASTIC_ROTATION = "plastic_rotation"
    """Rotasi plastis melebihi batas yang diizinkan."""

    COMBINED = "combined"
    """Gagal bila DCR melebihi ambang ATAU rotasi plastis melebihi batas."""


@dataclass(frozen=True)
class ColumnLossConfig:
    """Konfigurasi analisis kolom hilang dan keruntuhan progresif.

    Attributes:
        removal_method: Metode penghapusan. Default INSTANT.
        failure_criterion: Kriteria kegagalan elemen. Default COMBINED.
        dynamic_load_factor: Faktor pembesaran beban untuk mengganti efek
            dinamis penghapusan seketika dalam analisis statik.

            Default 2.0. PERLU VERIFIKASI: ambil dari GSA 2016 atau
            UFC 4-023-03 edisi yang berlaku. Set 1.0 bila Anda ingin
            analisis statik murni (tanpa amplifikasi dinamis); hasilnya
            akan LEBIH OPTIMISTIS dan tidak sesuai prosedur GSA.

        max_iterations: Jumlah maksimum iterasi kegagalan berantai.
            Setiap iterasi = satu analisis ulang penuh. Default 10.
        collapse_fraction: Fraksi elemen yang gagal (relatif terhadap
            jumlah seluruh elemen model) yang menandakan keruntuhan
            global. Default 0.20 (20%). PERLU VERIFIKASI: tidak ada nilai
            baku universal; 20% adalah pilihan konservatif untuk
            mendeteksi kegagalan yang meluas.
        dcr_threshold: Ambang DCR untuk kegagalan. Default 1.0 (kapasitas
            terlampaui). Nilai > 1.0 membuat kriteria lebih longgar.
        include_dynamic_factor_in_gravity: Terapkan DLF pada vektor beban
            gravitasi. Default True (prosedur GSA statik).
            PERLU VERIFIKASI terhadap standar yang Anda pakai.
        gravity_load_steps: Jumlah increment pembebanan gravitasi per
            analisis ulang. Default 10. Pembebanan bertahap membantu
            konvergensi setelah elemen dihapus; nilai 1 berarti satu
            langkah penuh (lebih cepat, lebih rawan gagal konvergen).
        max_displacement_ratio: Batas perpindahan nodal maksimum relatif
            terhadap tinggi bangunan. Default 0.10 (10%). Bila terlampaui,
            hasil dianggap tidak dapat dipercaya dan skenario dinyatakan
            runtuh, meskipun solver mengembalikan kode konvergen.
            PERLU VERIFIKASI: batas drift/perpindahan harus mengikuti
            standar atau kriteria kinerja proyek Anda (mis. FEMA 356).
            Nilai 10% tinggi sangat longgar dan hanya untuk menangkap
            hasil yang jelas tidak fisik (mis. sway 14 m).
    """

    removal_method: RemovalMethod = RemovalMethod.INSTANT
    failure_criterion: FailureCriterion = FailureCriterion.COMBINED
    dynamic_load_factor: float = 2.0
    max_iterations: int = 10
    collapse_fraction: float = 0.20
    dcr_threshold: float = 1.0
    include_dynamic_factor_in_gravity: bool = True
    gravity_load_steps: int = 10
    max_displacement_ratio: float = 0.10

    def __post_init__(self) -> None:
        if self.dynamic_load_factor < 1.0:
            raise ValueError(
                "dynamic_load_factor harus >= 1.0. Nilai < 1.0 akan mereduksi "
                "beban, yang tidak sesuai prosedur GSA dan tidak konservatif."
            )
        if self.max_iterations < 1:
            raise ValueError("max_iterations harus >= 1")
        if not (0.0 < self.collapse_fraction <= 1.0):
            raise ValueError("collapse_fraction harus di antara 0 dan 1")
        if self.dcr_threshold <= 0.0:
            raise ValueError("dcr_threshold harus > 0")
        if self.gravity_load_steps < 1:
            raise ValueError("gravity_load_steps harus >= 1")
        if self.max_displacement_ratio <= 0.0:
            raise ValueError("max_displacement_ratio harus > 0")
        if self.removal_method is RemovalMethod.GRADUAL:
            raise NotImplementedError(
                "Metode GRADUAL belum diimplementasikan (butuh analisis "
                "bertahap/time history, direncanakan Fase 8). "
                "Gunakan RemovalMethod.INSTANT."
            )


@dataclass(frozen=True)
class ColumnLossScenario:
    """Satu skenario kolom hilang.

    Attributes:
        removed_element_tags: Tag elemen kolom yang dihilangkan.
        name: Nama skenario untuk pelaporan.
        description: Keterangan tambahan (mis. "kolom sudut lantai 1").
        config: Konfigurasi analisis (boleh berbeda per skenario).
    """

    removed_element_tags: tuple[int, ...]
    name: str = "kolom hilang"
    description: str = ""
    config: ColumnLossConfig = field(default_factory=ColumnLossConfig)

    def __post_init__(self) -> None:
        if not self.removed_element_tags:
            raise ValueError("removed_element_tags tidak boleh kosong")
        if len(set(self.removed_element_tags)) != len(self.removed_element_tags):
            raise ValueError("removed_element_tags mengandung tag duplikat")


__all__ = [
    "ColumnLossConfig",
    "ColumnLossScenario",
    "FailureCriterion",
    "RemovalMethod",
]
