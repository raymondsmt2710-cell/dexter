"""Analisis hasil: simpangan antar lantai (drift) dan gaya dalam elemen.

DEFINISI DRIFT (penting, sering salah dipahami)
===============================================
1. Perpindahan lateral lantai (story displacement) delta_i: perpindahan
   horizontal rata-rata node pada lantai i.

2. Simpangan antar lantai (story drift) D_i:
       D_i = delta_i - delta_(i-1)
   yaitu selisih perpindahan lateral lantai i dengan lantai di bawahnya.

3. Rasio simpangan (drift ratio) = D_i / h_i, dengan h_i tinggi lantai.

Batas drift izin bergantung standar, jenis struktur, dan kategori risiko.
Kami TIDAK menetapkan nilai batas bawaan; lihat `check_drift_against_limits`
yang memerlukan batas dari pengguna. SNI 1726 memuat tabel simpangan izin
antar lantai. PERLU VERIFIKASI: nilai batas harus diambil dari tabel SNI 1726
edisi yang berlaku (nilai tipikal untuk struktur umum berkisar 0,020-0,025
kali tinggi lantai untuk bahaya gempa desain, tetapi JANGAN memakai angka ini
tanpa memeriksa tabel resmi).

CATATAN: rasio simpangan dihitung dari simpangan TOTAL (gravitasi + gempa).
Kontribusi gravitasi pada simpangan lateral biasanya kecil untuk struktur
simetris, tetapi untuk ketelitian, pemisahan dua langkah (gravitasi dulu,
lalu gempa saja) dapat dilakukan di Fase 4.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal

from structcollapse.engine.frame2d_solver import AnalysisResult
from structcollapse.model.frame2d import Frame2DModel

SignConvention = Literal["sagging_positive", "hogging_positive"]


@dataclass(frozen=True)
class StoryDisplacement:
    """Perpindahan lateral satu lantai.

    Attributes:
        story_index: Indeks lantai (0 = lantai 1).
        level: Elevasi lantai (m).
        displacement_x: Perpindahan lateral rata-rata (m). Positif = arah +X.
        node_tags: Node yang dirata-rata.
    """

    story_index: int
    level: float
    displacement_x: float
    node_tags: tuple[int, ...]


@dataclass(frozen=True)
class StoryDrift:
    """Simpangan antar lantai satu tingkat.

    Attributes:
        story_index: Indeks lantai (0 = lantai 1).
        level: Elevasi lantai (m).
        height: Tinggi lantai (m).
        drift: Simpangan antar lantai D_i = delta_i - delta_(i-1) (m).
        drift_ratio: D_i / h_i (tanpa satuan).
    """

    story_index: int
    level: float
    height: float
    drift: float
    drift_ratio: float


def story_displacements(
    model: Frame2DModel,
    result: AnalysisResult,
) -> list[StoryDisplacement]:
    """Hitung perpindahan lateral rata-rata untuk setiap lantai.

    Lantai dasar (base) disertakan sebagai referensi, sehingga daftar
    memiliki n_stories + 1 entri. Untuk bangunan dengan tumpuan jepit,
    perpindahan dasar nol.

    Args:
        model: Model bangunan.
        result: Hasil analisis.

    Returns:
        Daftar StoryDisplacement terurut dari bawah.
    """
    base = model.base_level
    levels = [base] + [lv for lv in model.stories if lv > base]
    output: list[StoryDisplacement] = []
    for idx, level in enumerate(levels):
        tags = tuple(model.nodes_at_level(level))
        if not tags:
            raise ValueError(f"Tidak ada node pada elevasi {level}")
        ux_avg = sum(result.ux(tag) for tag in tags) / len(tags)
        story_index = idx - 1  # lantai dasar -> -1, lantai 1 -> 0
        output.append(
            StoryDisplacement(
                story_index=story_index,
                level=level,
                displacement_x=ux_avg,
                node_tags=tags,
            )
        )
    return output


def compute_story_drifts(
    model: Frame2DModel,
    result: AnalysisResult,
) -> list[StoryDrift]:
    """Hitung simpangan antar lantai dan rasionya.

    Args:
        model: Model bangunan.
        result: Hasil analisis.

    Returns:
        Daftar StoryDrift untuk setiap lantai di atas dasar.
    """
    disps = story_displacements(model, result)
    drifts: list[StoryDrift] = []
    for i in range(1, len(disps)):
        lower = disps[i - 1]
        upper = disps[i]
        height = upper.level - lower.level
        if height <= 0.0:
            raise ValueError(f"Tinggi lantai tidak positif di elevasi {upper.level}")
        drift = upper.displacement_x - lower.displacement_x
        drifts.append(
            StoryDrift(
                story_index=i - 1,
                level=upper.level,
                height=height,
                drift=drift,
                drift_ratio=drift / height,
            )
        )
    return drifts


def max_drift_ratio(drifts: Sequence[StoryDrift]) -> float:
    """Rasio simpangan maksimum (nilai absolut) di antara semua lantai."""
    if not drifts:
        return 0.0
    return max(abs(d.drift_ratio) for d in drifts)


@dataclass(frozen=True)
class DriftLimit:
    """Batas simpangan antar lantai yang DIBERIKAN PENGGUNA.

    Attributes:
        limit_ratio: Batas rasio simpangan (tanpa satuan), mis. 0.020.
        source: Sumber nilai. WAJIB diisi karena nilai batas tidak boleh
            dikarang. Contoh: "SNI 1726 (edisi X), Tabel Y, kategori risiko II".
    """

    limit_ratio: float
    source: str

    def __post_init__(self) -> None:
        if self.limit_ratio <= 0.0:
            raise ValueError("limit_ratio harus > 0")
        if not self.source.strip():
            raise ValueError(
                "Sumber batas simpangan wajib diisi (mis. 'SNI 1726 Tabel 20'). "
                "StructCollapse tidak menyediakan nilai batas bawaan."
            )


@dataclass(frozen=True)
class DriftCheck:
    """Hasil pemeriksaan simpangan satu lantai.

    Attributes:
        story_index: Indeks lantai.
        drift_ratio: Rasio simpangan aktual.
        limit_ratio: Batas.
        passed: True bila rasio <= batas.
    """

    story_index: int
    drift_ratio: float
    limit_ratio: float
    passed: bool


def check_drift_against_limits(
    drifts: Sequence[StoryDrift],
    limit: DriftLimit,
) -> list[DriftCheck]:
    """Bandingkan setiap rasio simpangan dengan batas.

    Args:
        drifts: Daftar drift per lantai.
        limit: Batas simpangan berisi nilai dan sumbernya.

    Returns:
        Daftar DriftCheck per lantai.
    """
    return [
        DriftCheck(
            story_index=d.story_index,
            drift_ratio=abs(d.drift_ratio),
            limit_ratio=limit.limit_ratio,
            passed=abs(d.drift_ratio) <= limit.limit_ratio,
        )
        for d in drifts
    ]


# ---------------------------------------------------------------------- #
# Gaya dalam elemen
# ---------------------------------------------------------------------- #
@dataclass(frozen=True)
class MemberForces:
    """Gaya dalam satu elemen di kedua ujungnya (koordinat lokal elemen).

    Konvensi OpenSees `localForce`: [N, V, M] pada ujung i dan [N, V, M] pada
    ujung j, dalam sistem koordinat lokal elemen (x' sepanjang elemen, y'
    transversal).

    Attributes:
        element_tag: Tag elemen.
        axial_i: Gaya aksial ujung i (N). Negatif = tekan (konvensi OpenSees:
            gaya tarik positif).
        shear_i: Gaya geser ujung i (N).
        moment_i: Momen ujung i (N*m).
        axial_j: Gaya aksial ujung j (N).
        shear_j: Gaya geser ujung j (N).
        moment_j: Momen ujung j (N*m).

    Catatan tanda: momen lentur di tengah bentang M_mid = (M_i + M_j)/2 untuk
    elemen dengan beban transversal merata. Lihat `midspan_moment`.
    """

    element_tag: int
    axial_i: float
    shear_i: float
    moment_i: float
    axial_j: float
    shear_j: float
    moment_j: float

    @property
    def is_tension(self) -> bool:
        """True bila elemen tertarik (aksial ujung i positif)."""
        return self.axial_i > 0.0

    @property
    def is_compression(self) -> bool:
        """True bila elemen tertekan (aksial ujung i negatif)."""
        return self.axial_i < 0.0

    @property
    def max_abs_moment(self) -> float:
        """Momen terbesar di ujung (nilai absolut, N*m)."""
        return max(abs(self.moment_i), abs(self.moment_j))

    @property
    def max_abs_shear(self) -> float:
        """Geser terbesar di ujung (nilai absolut, N)."""
        return max(abs(self.shear_i), abs(self.shear_j))

    @property
    def max_abs_axial(self) -> float:
        """Gaya aksial terbesar di ujung (nilai absolut, N)."""
        return max(abs(self.axial_i), abs(self.axial_j))


def extract_member_forces(result: AnalysisResult) -> dict[int, MemberForces]:
    """Ubah `AnalysisResult.element_forces` menjadi objek MemberForces.

    Konvensi OpenSees `localForce` untuk elemen balok-kolom 2D:
        [N_i, V_i, M_i, N_j, V_j, M_j]  (koordinat lokal elemen)
    Dengan definisi tanda OpenSees, untuk elemen tanpa beban aksial luar
    berlaku N_j = -N_i, sehingga N_i > 0 berarti TARIK pada ujung i.
    Untuk elemen vertikal (kolom), N_i > 0 berarti kolom TERTARIK dan
    N_i < 0 berarti kolom TERTEKAN.

    `AnalysisResult.element_forces` menyimpan (N_i, V_i, M_i, M_j).
    Karena aksial pada kedua ujung berlawanan tanda, `axial_j` di sini
    adalah -N_i agar maknanya konsisten sebagai "aksial pada ujung j".

    Args:
        result: Hasil analisis.

    Returns:
        Pemetaan element_tag -> MemberForces.
    """
    output: dict[int, MemberForces] = {}
    for tag, (axial_i, shear_i, moment_i, moment_j) in result.element_forces.items():
        output[tag] = MemberForces(
            element_tag=tag,
            axial_i=axial_i,
            shear_i=shear_i,
            moment_i=moment_i,
            axial_j=-axial_i,
            shear_j=-shear_i,
            moment_j=moment_j,
        )
    return output


def midspan_moment(forces: MemberForces, uniform_load_N_per_m: float, length_m: float) -> float:
    """Momen di tengah bentang elemen (N*m).

    Teori (superposisi statika dasar, Hibbeler "Structural Analysis"):
    untuk balok dengan momen ujung M_i, M_j dan beban merata w ke bawah,
        M_mid = (M_i + M_j) / 2 + w * L^2 / 8

    Bukti untuk balok sendi-sendi (M_i = M_j = 0) dengan beban w ke bawah:
        M_mid = w * L^2 / 8   (positif = momen positif/sagging)
    sehingga suku beban merata harus BERTANDA POSITIF ketika w > 0.

    PENTING - KONVENSI TANDA:
    Momen ujung dari OpenSees mengikuti konvensi lokal elemen, yang umumnya
    berlawanan tanda dengan konvensi "sagging positif". Karena itu nilai
    momen tengah bentang dari fungsi ini paling andal dipakai untuk
    membandingkan RELATIF antar elemen, atau setelah dikalibrasi terhadap
    kasus uji balok sederhana. PERLU VERIFIKASI: kalibrasi tanda dengan
    tests/test_engine_opensees.py::test_simple_beam_midspan_moment.

    Args:
        forces: Gaya dalam elemen.
        uniform_load_N_per_m: Beban merata transversal (N/m), positif ke bawah.
        length_m: Panjang elemen (m).

    Returns:
        Momen di tengah bentang (N*m).
    """
    return (forces.moment_i + forces.moment_j) / 2.0 + uniform_load_N_per_m * length_m**2 / 8.0


def reaction_equilibrium_check(
    result: AnalysisResult,
    total_vertical_load_N: float,
    tolerance_ratio: float = 1.0e-6,
) -> tuple[bool, float]:
    """Periksa keseimbangan vertikal: jumlah reaksi = total beban gravitasi.

    Ini pemeriksaan wajib setelah simulasi: bila tidak seimbang, ada bug di
    pemasangan beban atau model tidak stabil.

    Args:
        result: Hasil analisis.
        total_vertical_load_N: Total beban vertikal ke bawah (N, positif).
        tolerance_ratio: Toleransi relatif.

    Returns:
        Tuple (lulus, selisih_N). Selisih = reaksi_total - beban_total.
    """
    reaction_sum = sum(ry for (_rx, ry, _mz) in result.reactions_by_node.values())
    difference = reaction_sum - total_vertical_load_N
    scale = max(abs(total_vertical_load_N), 1.0)
    return (abs(difference) / scale <= tolerance_ratio), difference
