"""Beban gravitasi dan massa seismik.

SATUAN: gaya dalam N, jarak dalam m, massa dalam kg.

TENTANG ANGKA BEBAN
===================
Modul ini TIDAK memberi angka beban mati/hidup bawaan. Angka beban harus
berasal dari pengguna berdasarkan standar yang berlaku (SNI 1727 untuk beban
minimum, SNI 1726 untuk kombinasi dan gempa). Yang disediakan di sini hanya
MEKANIKA mengubah beban permukaan menjadi beban nodal, dan massa menjadi
gaya gempa statik ekuivalen.

KONVERSI BEBAN LUAS -> BEBAN NODAL
==================================
Untuk balok yang menopang beban merata q (N/m), reaksi ujung pada balok
menerus adalah q*L/2 di masing-masing ujung. Jadi beban nodal dari beban
merata pada balok bentang L adalah q*L/2 (N).

Konsep ini adalah statika dasar (lihat Hibbeler, "Structural Analysis",
bab reaksi balok). Bukan salinan prosedur program komersial mana pun.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field

from structcollapse.core.units import GRAVITY
from structcollapse.model.frame2d import Frame2DModel


@dataclass(frozen=True)
class NodalLoad:
    """Beban terpusat pada satu node, dalam koordinat global.

    Attributes:
        node_tag: Tag node target.
        fx: Gaya arah X (N). Positif = ke kanan.
        fy: Gaya arah Y (N). Positif = ke atas (jadi beban gravitasi negatif).
        mz: Momen terhadap sumbu Z (N*m). Positif = CCW.
    """

    node_tag: int
    fx: float = 0.0
    fy: float = 0.0
    mz: float = 0.0

    def as_vector(self) -> tuple[float, float, float]:
        """Kembalikan (fx, fy, mz)."""
        return (self.fx, self.fy, self.mz)


@dataclass(frozen=True)
class DistributedLoad:
    """Beban merata sepanjang elemen, dalam arah global.

    Untuk Fase 1 kita mendukung beban merata dalam arah Y (gravitasi).
    Beban merata dikonversi menjadi beban nodal ujung sebelum dikirim ke
    solver, sehingga solver cukup menerima beban nodal. Ini sederhana dan
    mudah diverifikasi.

    Attributes:
        element_tag: Tag elemen target.
        w_y: Intensitas beban arah Y per meter panjang elemen (N/m).
            Negatif = ke bawah.
        w_x: Intensitas beban arah X per meter (N/m). Positif = ke kanan.
    """

    element_tag: int
    w_y: float = 0.0
    w_x: float = 0.0


@dataclass(frozen=True)
class GravityLoadCase:
    """Satu kasus beban gravitasi.

    Attributes:
        name: Nama kasus (mis. "DEAD", "LIVE").
        nodal_loads: Beban terpusat langsung pada node.
        distributed_loads: Beban merata pada elemen.
        load_factor: Faktor pengali seluruh beban kasus ini (untuk kombinasi).
    """

    name: str
    nodal_loads: Sequence[NodalLoad] = field(default_factory=tuple)
    distributed_loads: Sequence[DistributedLoad] = field(default_factory=tuple)
    load_factor: float = 1.0


def distributed_to_nodal(
    model: Frame2DModel,
    loads: Sequence[DistributedLoad],
) -> list[NodalLoad]:
    """Konversi beban merata pada elemen menjadi beban nodal ujung.

    Untuk elemen dengan panjang L dan intensitas merata w (N/m), gaya ujung
    adalah w*L/2 di tiap node. Momen ujung (w*L^2/12 untuk balok jepit-jepit)
    TIDAK dikonversi ke beban nodal di sini, karena momen itu adalah hasil
    kompatibilitas internal elemen, bukan beban luar. Kontribusi itu otomatis
    ditangani solver ketika beban merata diterapkan pada elemen. Di Fase 1
    kita memakai pendekatan beban nodal ekivalen statik (reaksi sederhana),
    yang tepat untuk balok sendi-sendi; untuk balok menerus, momen ujung
    tetap akan muncul dari kekakuan elemen karena beban nodal ditempatkan
    di titik simpul. PERLU VERIFIKASI: bandingkan dengan model beban merata
    pada elemen untuk kasus balok menerus.

    Args:
        model: Model bangunan (untuk panjang elemen).
        loads: Daftar beban merata.

    Returns:
        Daftar beban nodal hasil konversi (bisa digabung oleh pemanggil).
    """
    nodal: list[NodalLoad] = []
    for load in loads:
        elem = model.get_element(load.element_tag)
        length = model.element_length(load.element_tag)
        half = length / 2.0
        nodal.append(NodalLoad(node_tag=elem.node_i, fx=load.w_x * half, fy=load.w_y * half))
        nodal.append(NodalLoad(node_tag=elem.node_j, fx=load.w_x * half, fy=load.w_y * half))
    return nodal


def combine_nodal_loads(loads: Sequence[NodalLoad]) -> dict[int, tuple[float, float, float]]:
    """Gabungkan beberapa beban nodal pada node yang sama.

    Returns:
        Pemetaan node_tag -> (fx, fy, mz) dengan nilai sudah dijumlahkan.
    """
    acc: dict[int, list[float]] = {}
    for load in loads:
        entry = acc.setdefault(load.node_tag, [0.0, 0.0, 0.0])
        entry[0] += load.fx
        entry[1] += load.fy
        entry[2] += load.mz
    return {tag: (v[0], v[1], v[2]) for tag, v in acc.items()}


def gravity_load_vector(
    model: Frame2DModel,
    load_case: GravityLoadCase,
) -> dict[int, tuple[float, float, float]]:
    """Bangun vektor beban gravitasi lengkap (N) untuk satu kasus.

    Beban merata dikonversi ke nodal, lalu digabung dengan beban nodal
    langsung, lalu dikalikan `load_factor`.

    Args:
        model: Model bangunan.
        load_case: Kasus beban gravitasi.

    Returns:
        Pemetaan node_tag -> (fx, fy, mz) dalam N dan N*m.
        Node tanpa beban tidak muncul di pemetaan.
    """

    all_nodal = list(load_case.nodal_loads)
    all_nodal.extend(distributed_to_nodal(model, load_case.distributed_loads))
    combined = combine_nodal_loads(all_nodal)

    factor = load_case.load_factor
    result: dict[int, tuple[float, float, float]] = {}
    for tag, (fx, fy, mz) in combined.items():
        if tag not in model.node_by_tag:
            raise ValueError(f"Beban pada node {tag} yang tidak ada di model")
        scaled = (fx * factor, fy * factor, mz * factor)
        if any(abs(v) > 0.0 for v in scaled):
            result[tag] = scaled
    return result


def total_gravity_load_N(load_vector: dict[int, tuple[float, float, float]]) -> float:
    """Total beban gravitasi (N, positif ke bawah) dari vektor beban.

    Dipakai untuk memeriksa keseimbangan: jumlah reaksi vertikal harus sama
    dengan total beban gravitasi.
    """
    return -sum(fy for (_fx, fy, _mz) in load_vector.values())


# ---------------------------------------------------------------------- #
# Massa seismik dan gaya gempa statik ekuivalen
# ---------------------------------------------------------------------- #
@dataclass(frozen=True)
class SeismicMass:
    """Massa terkonsentrasi pada satu nodal untuk analisis seismik.

    Attributes:
        node_tag: Tag node.
        mass_kg: Massa (kg). Untuk translasi 2D, massa horizontal kecil
            pengaruhnya, tetapi massa vertikal penting untuk mode lokal.
    """

    node_tag: int
    mass_kg: float


def compute_seismic_mass(
    model: Frame2DModel,
    dead_load_tributary_N: dict[int, float],
    live_load_tributary_N: dict[int, float] | None = None,
    live_mass_fraction: float = 0.0,
) -> dict[int, float]:
    """Hitung massa seismik per node dari beban gravitasi.

    Konsep: dalam analisis seismik, massa efektif bangunan diambil dari
    beban gravitasi yang mengenai lantai. SNI 1726 (dan ASCE 7) umumnya
    memakai beban mati ditambah sebagian beban hidup (faktor bergantung
    fungsi bangunan). Konvensi
        W_efektif = W_mati + f_live * W_hidup
    adalah rumus umum yang dipakai luas (ASCE 7 §12.7.2 / SNI 1726 pasal
    sejenis).

    PENTING - PERLU VERIFIKASI: nilai `live_mass_fraction` (faktor beban
    hidup untuk massa seismik) HARUS diambil dari SNI 1726 edisi yang berlaku
    di proyek Anda; nilai yang sah biasanya dalam rentang 0 sampai 0,5
    tergantung jenis hunian. Kami TIDAK menetapkan nilai bawaan karena itu
    akan menjadi rekomendasi teknik yang tidak berdasar.

    Dan beban massa yang dibutuhkan OpenSees dalam satuan gaya (N), sedangkan
    `mass` di OpenSees menerima massa (kg). Konversi:
        massa_kg = berat_N / g

    Args:
        model: Model bangunan.
        dead_load_tributary_N: Beban mati yang dipikul tiap node (N, positif).
        live_load_tributary_N: Beban hidup yang dipikul tiap node (N, positif).
        live_mass_fraction: Fraksi beban hidup yang ikut massa seismik.

    Returns:
        Pemetaan node_tag -> massa (kg), hanya node dengan massa > 0.
    """
    if not (0.0 <= live_mass_fraction <= 1.0):
        raise ValueError("live_mass_fraction harus antara 0 dan 1")

    live = live_load_tributary_N or {}
    masses: dict[int, float] = {}
    for tag, weight_dead in dead_load_tributary_N.items():
        if tag not in model.node_by_tag:
            raise ValueError(f"Massa pada node {tag} yang tidak ada di model")
        weight_total = weight_dead + live_mass_fraction * live.get(tag, 0.0)
        mass = weight_total / GRAVITY
        if mass > 0.0:
            masses[tag] = mass
    return masses


def gravity_weights_from_load_vector(
    load_vector: dict[int, tuple[float, float, float]],
) -> dict[int, float]:
    """Ambil berat gravitasi per node (N, positif) dari vektor beban.

    Beban gravitasi di vektor beban bernilai negatif (ke bawah), sehingga
    beratnya adalah -fy. Ini memudahkan rantai:
        beban gravitasi -> berat per node -> massa seismik -> gaya gempa.

    Args:
        load_vector: Pemetaan node_tag -> (fx, fy, mz).

    Returns:
        Pemetaan node_tag -> berat (N, positif). Node dengan berat nol dibuang.
    """
    weights: dict[int, float] = {}
    for tag, (_fx, fy, _mz) in load_vector.items():
        weight = -fy
        if weight > 0.0:
            weights[tag] = weight
    return weights


@dataclass(frozen=True)
class StoryWeight:
    """Berat seismik terkonsentrasi di satu lantai.

    Attributes:
        level: Elevasi lantai (m).
        weight_N: Berat efektif lantai (N, positif).
    """

    level: float
    weight_N: float


def compute_story_weights(
    model: Frame2DModel,
    dead_load_tributary_N: dict[int, float],
    live_load_tributary_N: dict[int, float] | None = None,
    live_mass_fraction: float = 0.0,
) -> list[StoryWeight]:
    """Jumlahkan berat per lantai, terurut dari bawah ke atas.

    Berat dari node pada elevasi dasar diabaikan (massa dasar tidak
    berpartisipasi pada ragam goyangan inversi pertama).

    Returns:
        Daftar StoryWeight untuk setiap elevasi di atas base.
    """
    live = live_load_tributary_N or {}
    by_level: dict[float, float] = {}
    base = model.base_level
    for tag, weight_dead in dead_load_tributary_N.items():
        node = model.get_node(tag)
        if abs(node.y - base) <= 1.0e-9:
            continue
        weight_total = weight_dead + live_mass_fraction * live.get(tag, 0.0)
        if weight_total <= 0.0:
            continue
        key = round(node.y, 6)
        by_level[key] = by_level.get(key, 0.0) + weight_total
    return [StoryWeight(level=lv, weight_N=w) for lv, w in sorted(by_level.items())]
