"""Cek awal SNI berbasis aturan Dexter.

Modul ini **tidak** mengutip nomor pasal atau angka standar yang belum
diverifikasi. Setiap butir hanya menyebut kode standar, status edisinya, dan
apakah data minimum untuk pemeriksaan awal sudah tersedia. Hasil ``lulus``
berarti data minimum terisi, bukan pernyataan bahwa desain memenuhi SNI.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Literal

PrecheckStatus = Literal["lulus", "perlu_diperiksa", "belum_cukup_data"]

_STATUS_RUJUKAN = "perlu_konfirmasi"
_CATATAN = (
    "Cek awal ini hanya memeriksa kelengkapan data dan cakupan model elastis "
    "linier Dexter. Nomor pasal dan edisi SNI belum diverifikasi, sehingga "
    "hasilnya bukan pernyataan kepatuhan standar."
)


@dataclass(frozen=True)
class PrecheckItem:
    """Satu butir cek awal.

    Attributes:
        kode: Kode unik butir.
        judul: Judul singkat.
        status: ``lulus`` (data minimum terisi), ``perlu_diperiksa`` (di luar
            cakupan model/butuh kajian lanjut), atau ``belum_cukup_data``.
        pesan: Penjelasan berbasis data yang diberikan.
        rujukan: Kode standar dan status verifikasi edisinya.
        status_rujukan: ``perlu_konfirmasi`` selama edisi belum diverifikasi.
    """

    kode: str
    judul: str
    status: PrecheckStatus
    pesan: str
    rujukan: str
    status_rujukan: str = _STATUS_RUJUKAN


@dataclass(frozen=True)
class PrecheckResult:
    """Hasil cek awal SNI untuk satu model analisis."""

    items: tuple[PrecheckItem, ...]
    ringkasan: str
    catatan: str = _CATATAN


def _angka_berhingga(nilai: float) -> bool:
    return isinstance(nilai, (int, float)) and not isinstance(nilai, bool) and math.isfinite(nilai)


def periksa_awal_sni(
    *,
    n_bays_x: int,
    n_bays_z: int,
    n_stories: int,
    bay_width_x: float,
    bay_width_z: float,
    story_height: float,
    gravity_per_floor_node: float,
    lateral_top: float,
    lateral_direction: str = "X",
    support_type: str = "fixed",
) -> PrecheckResult:
    """Susun butir cek awal SNI dari parameter model rangka 3D.

    Semua butir memakai status dan rujukan yang eksplisit. Tidak ada angka
    faktor beban, koefisien, atau nomor pasal yang dikarang.
    """
    items: list[PrecheckItem] = []

    gravitasi_ok = _angka_berhingga(gravity_per_floor_node) and gravity_per_floor_node > 0.0
    items.append(
        PrecheckItem(
            kode="beban-gravitasi",
            judul="Beban gravitasi terisi",
            status="lulus" if gravitasi_ok else "belum_cukup_data",
            pesan=(
                f"Beban gravitasi per node {gravity_per_floor_node:,.2f} N."
                if gravitasi_ok
                else "Beban gravitasi belum diisi atau bernilai nol; analisis tidak bermakna."
            ),
            rujukan=(
                "SNI 1727 - beban desain minimum (edisi perlu dikonfirmasi; "
                "pasal belum diverifikasi)."
            ),
        )
    )

    lateral_ok = (
        _angka_berhingga(lateral_top) and lateral_top > 0.0 and lateral_direction in {"X", "Z"}
    )
    items.append(
        PrecheckItem(
            kode="beban-lateral",
            judul="Beban lateral terisi",
            status="lulus" if lateral_ok else "belum_cukup_data",
            pesan=(
                f"Beban lateral {lateral_top:,.2f} N arah {lateral_direction} di atap."
                if lateral_ok
                else (
                    "Beban lateral atau arahnya belum valid; pemeriksaan gempa "
                    "tidak dapat ditinjau."
                )
            ),
            rujukan=(
                "SNI 1726 - ketahanan gempa bangunan gedung (edisi perlu dikonfirmasi; "
                "pasal belum diverifikasi)."
            ),
        )
    )

    kombinasi_ok = gravitasi_ok and lateral_ok
    items.append(
        PrecheckItem(
            kode="kombinasi-beban",
            judul="Kombinasi beban terfaktor",
            status="belum_cukup_data",
            pesan=(
                "Analisis memakai beban input pengguna secara langsung; kombinasi "
                "beban terfaktor dan faktor keutamaan belum dihitung Dexter."
                if kombinasi_ok
                else "Kombinasi beban belum dapat ditinjau karena beban dasar belum lengkap."
            ),
            rujukan="SNI 1727 dan SNI 1726 (edisi perlu dikonfirmasi; pasal belum diverifikasi).",
        )
    )

    torsi_sederhana = n_bays_x == 1 and n_bays_z == 1
    items.append(
        PrecheckItem(
            kode="diafragma-torsi",
            judul="Diafragma pelat dan torsi",
            status="perlu_diperiksa",
            pesan=(
                "Model grid hanya satu bentang di kedua arah; asumsi diafragma kaku "
                "dan pengaruh torsi perlu ditinjau insinyur struktur."
                if torsi_sederhana
                else "Model grid elastis belum memiliki diafragma pelat, eksentrisitas "
                "massa, atau peninjauan torsi; perlu kajian insinyur struktur."
            ),
            rujukan=(
                "SNI 1726 - ketahanan gempa bangunan gedung (edisi perlu dikonfirmasi; "
                "pasal belum diverifikasi)."
            ),
        )
    )

    tinggi_review = n_stories >= 3
    rasio_bentang = 0.0
    if story_height > 0:
        rasio_bentang = max(bay_width_x, bay_width_z) / story_height
    rasio_review = rasio_bentang > 5.0
    if tinggi_review or rasio_review:
        alasan = []
        if tinggi_review:
            alasan.append(f"jumlah lantai {n_stories} (>= 3)")
        if rasio_review:
            alasan.append(f"rasio bentang/tinggi {rasio_bentang:.2f} (> 5)")
        status_model: PrecheckStatus = "perlu_diperiksa"
        pesan_model = (
            "Analisis elastis linier tanpa P-Delta/nonlinearitas; "
            + ", ".join(alasan)
            + " memerlukan pemeriksaan lanjutan oleh insinyur struktur."
        )
    else:
        status_model = "lulus"
        pesan_model = (
            f"Jumlah lantai {n_stories} dan rasio bentang/tinggi {rasio_bentang:.2f} "
            "berada dalam cakupan contoh elastis linier Dexter (bukan batas SNI)."
        )
    items.append(
        PrecheckItem(
            kode="cakupan-elastis",
            judul="Cakupan model elastis linier",
            status=status_model,
            pesan=pesan_model,
            rujukan=("SNI 1726 dan SNI 2847 (edisi perlu dikonfirmasi; pasal belum diverifikasi)."),
        )
    )

    items.append(
        PrecheckItem(
            kode="penampang-seragam",
            judul="Kebutuhan penampang beton/baja",
            status="perlu_diperiksa",
            pesan=(
                "Satu penampang persegi seragam dipakai untuk semua elemen; "
                "kebutuhan lentur, geser, tulangan, dan stabilitas elemen belum dihitung."
            ),
            rujukan=(
                "SNI 2847 untuk beton atau SNI 1729 untuk baja (edisi perlu "
                "dikonfirmasi; pasal belum diverifikasi)."
            ),
        )
    )

    if support_type not in {"fixed", "pinned"}:
        items.append(
            PrecheckItem(
                kode="tumpuan",
                judul="Jenis tumpuan dikenali",
                status="belum_cukup_data",
                pesan=f"Jenis tumpuan '{support_type}' tidak dikenali model Dexter.",
                rujukan="Pemodelan struktur - bukan kutipan SNI.",
            )
        )

    jumlah_lulus = sum(1 for item in items if item.status == "lulus")
    jumlah_review = sum(1 for item in items if item.status == "perlu_diperiksa")
    jumlah_kurang = sum(1 for item in items if item.status == "belum_cukup_data")
    ringkasan = (
        f"{jumlah_lulus} lulus data minimum, {jumlah_review} perlu diperiksa, "
        f"{jumlah_kurang} belum cukup data. Bukan sertifikasi kepatuhan SNI."
    )
    return PrecheckResult(items=tuple(items), ringkasan=ringkasan)


__all__ = ["PrecheckItem", "PrecheckResult", "PrecheckStatus", "periksa_awal_sni"]
