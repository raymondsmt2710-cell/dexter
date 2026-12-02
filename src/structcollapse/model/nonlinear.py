"""Model nonlinear: konfigurasi elemen inelastis untuk analisis pushover.

Apa yang dilakukan modul ini
============================
Mendefinisikan **strategi pemodelan nonlinear** yang dipakai mesin simulasi.
Ini adalah keputusan teknik penting yang dicatat secara eksplisit, bukan
disembunyikan di dalam kode solver.

STRATEGI YANG DIPAKAI: SENDI PLASTIS TERKONSENTRASI
===================================================
Lihat ADR-0009. Ringkasnya:

  - Elemen `forceBeamColumn` dengan integrasi `HingeRadau` (Scott & Fenves,
    2006). Plastisitas dilokalisasi di ujung-ujung elemen (sendi plastis)
    sepanjang `lp`, sementara bagian tengah elemen tetap elastis.
  - Section sendi: `Aggregator` dari tiga material uniaxial:
      * P  (aksial)   : elastis
      * Vy (geser)    : elastis
      * Mz (lentur)   : elastis-perfectly-plastic dengan hardening kecil
  - Section interior: elastis penuh.

MENGAPA BUKAN FIBER SECTION (yang lebih "canggih")?
---------------------------------------------------
1. **Mesin 4 core.** Fiber section dengan integrasi terdistribusi jauh
   lebih lambat. Untuk ribuan skenario (Fase 7), perbedaan ini menentukan.
2. **Fase 1 targetnya kurva kapasitas global**, bukan distribusi regangan
   serat. Sendi plastis sudah cukup untuk itu.
3. **Fiber section masuk Fase 4** ketika kita butuh interaksi M-P, beton
   bertulang, degradasi, korosi, dan kebakaran. Saat itu kita juga akan
   punya lebih banyak anggaran waktu untuk verifikasi.

CATATAN PENTING TENTANG HARDENING
=================================
Hardening TIDAK boleh nol (perfectly plastic). Penyebabnya numerik:
pada kondisi perfectly plastic, matriks fleksibilitas section menjadi
**singular** dan `forceBeamColumn` gagal membaliknya
("SectionAggregator::getSectionFlexibility -- singular section stiffness").
Ini ditemukan lewat pengujian, bukan dugaan.

Nilai hardening kecil (1% dari E) juga realistis: baja nyata mengalami
strain hardening, dan beton tidak langsung runtuh setelah leleh.

TANDA DAN KONVENSI
==================
  - Momen Mz positif: sesuai konvensi lokal elemen OpenSees.
  - Rotasi/tegangan pada material hinge: "strain" = kurvatur, "stress" = momen.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class NonlinearModel(StrEnum):
    """Strategi pemodelan nonlinear yang tersedia."""

    ELASTIC = "elastic"
    """Elastis linier (`elasticBeamColumn`). Untuk analisis gravitasi dan
    verifikasi awal. Tidak bisa menunjukkan kegagalan."""

    PLASTIC_HINGE = "plastic_hinge"
    """Sendi plastis terkonsentrasi (`forceBeamColumn` + `HingeRadau`).
    Strategi utama Fase 1-3."""

    FIBER = "fiber"
    """Fiber section terdistribusi. Direncanakan untuk Fase 4."""


@dataclass(frozen=True)
class PlasticHingeConfig:
    """Parameter untuk model sendi plastis.

    Attributes:
        hardening_ratio_iso: Rasio hardening isotropik terhadap kekakuan
            lentur E*I. Default 1.0e-4 (0.01%).

            PENTING - nilai default ini ditentukan lewat KALIBRASI TERHADAP
            TEORI, bukan dikarang. Untuk kantilever uji dengan My/H = 40 kN:
                rasio 1e-2   -> V_max = 199 kN  (5x teori: terlalu keras)
                rasio 1e-3   -> V_max =  56 kN  (41% di atas teori)
                rasio 1e-4   -> V_max = 41.7 kN (4% di atas teori)  <-- dipakai
                rasio 1e-5   -> V_max = 40.2 kN (0.5% di atas teori, tapi
                                lebih rawan masalah numerik)
            Nilai 1e-4 memberi kenaikan kekuatan pasca-leleh yang kecil
            (sesuai baja nyata yang strain-hardening) sekaligus menjaga
            matriks fleksibilitas tidak singular.

            Mengapa TIDAK nol: perfectly plastic membuat section singular
            dan analisis gagal (sudah diverifikasi lewat pengujian).

            Jika Anda ingin lebih dekat ke perfectly plastic, turunkan ke
            1e-5, tetapi siap-siap menurunkan `initial_step` pushover.

        hardening_ratio_kin: Rasio hardening kinematik terhadap E*I.
            Default 0.0. Untuk beban siklik (gempa time history, Fase 8+),
            kinematic hardening > 0 lebih realistis (efek Bauschinger).
        hinge_length_ratio: Pengali panjang sendi plastis relatif terhadap
            `plastic_hinge_length_estimate`. Default 1.0.
        max_plastic_rotation_ratio: Rasio rotasi plastis maksimum sebelum
            elemen dinyatakan gagal. Default 6.0.

            PERLU VERIFIKASI: batas rotasi plastis bergantung tingkat
            daktilitas detail, dan harus diambil dari standar yang berlaku
            (mis. FEMA 356 Tabel 5-1 untuk berbagai tingkat kinerja: IO, LS,
            CP). Nilai 6.0 hanyalah asumsi awal untuk penampang dengan
            detail sedang, BUKAN nilai standar.
    """

    hardening_ratio_iso: float = 1.0e-4
    hardening_ratio_kin: float = 0.0
    hinge_length_ratio: float = 1.0
    max_plastic_rotation_ratio: float = 6.0

    def __post_init__(self) -> None:
        if self.hardening_ratio_iso < 0.0:
            raise ValueError("hardening_ratio_iso tidak boleh negatif")
        if self.hardening_ratio_iso == 0.0 and self.hardening_ratio_kin == 0.0:
            raise ValueError(
                "hardening_ratio_iso dan hardening_ratio_kin tidak boleh keduanya nol. "
                "Kondisi perfectly plastic membuat matriks fleksibilitas section "
                "singular dan analisis gagal secara numerik (sudah diverifikasi)."
            )
        if self.hardening_ratio_kin < 0.0:
            raise ValueError("hardening_ratio_kin tidak boleh negatif")
        if self.hinge_length_ratio <= 0.0:
            raise ValueError("hinge_length_ratio harus > 0")
        if self.max_plastic_rotation_ratio <= 0.0:
            raise ValueError("max_plastic_rotation_ratio harus > 0")


__all__ = ["NonlinearModel", "PlasticHingeConfig"]
