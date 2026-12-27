"""Kalkulator material berbasis rumus geometri dan asumsi yang bisa diubah.

Semua angka adalah **perkiraan awal**. Tidak ada koefisien di sini yang
diklaim sebagai ketentuan SNI; asumsi yang dipakai disebut di setiap baris.
"""

from __future__ import annotations

import math

from structcollapse.estimate.estimate import PERKIRAAN_AWAL, EstimateLine

_ASUMSI_DIMENSI = (
    f"Dimensi adalah input pengguna; hasil adalah {PERKIRAAN_AWAL}, "
    "bukan desain final dan wajib diverifikasi insinyur sipil berwenang."
)


def _angka_positif(nilai: float, nama: str) -> float:
    """Pastikan angka berhingga dan > 0."""
    if not isinstance(nilai, (int, float)) or isinstance(nilai, bool):
        raise ValueError(f"{nama} harus berupa angka.")
    if not math.isfinite(nilai) or nilai <= 0:
        raise ValueError(f"{nama} harus lebih dari 0.")
    return float(nilai)


def _angka_tidak_negatif(nilai: float, nama: str) -> float:
    """Pastikan angka berhingga dan >= 0."""
    if not isinstance(nilai, (int, float)) or isinstance(nilai, bool):
        raise ValueError(f"{nama} harus berupa angka.")
    if not math.isfinite(nilai) or nilai < 0:
        raise ValueError(f"{nama} tidak boleh negatif.")
    return float(nilai)


def _jumlah_bulat(nilai: int, nama: str = "jumlah") -> int:
    """Pastikan jumlah bilangan bulat >= 1."""
    if not isinstance(nilai, int) or isinstance(nilai, bool) or nilai < 1:
        raise ValueError(f"{nama} harus bilangan bulat minimal 1.")
    return nilai


def _pastikan_berhingga(nilai: float, nama: str) -> float:
    """Pastikan hasil hitungan berhingga (bukan ``inf``/``nan``)."""
    if not math.isfinite(nilai):
        raise ValueError(f"Hasil {nama} terlalu besar atau tidak valid; periksa input.")
    return nilai


def _volume_beton(
    komponen: str,
    rumus_simbol: str,
    rumus_angka: str,
    volume: float,
) -> EstimateLine:
    """Rakit satu baris volume beton."""
    volume = _pastikan_berhingga(volume, f"volume {komponen}")
    return EstimateLine(
        komponen=komponen,
        material="beton",
        volume=volume,
        satuan="m³",
        rumus=f"{rumus_simbol} = {rumus_angka}",
        asumsi=_ASUMSI_DIMENSI,
    )


def hitung_volume_kolom(b_m: float, h_m: float, tinggi_m: float, jumlah: int = 1) -> EstimateLine:
    """Volume beton kolom: ``V = b x h x tinggi x n`` (m³)."""
    b = _angka_positif(b_m, "lebar kolom (b)")
    h = _angka_positif(h_m, "tinggi penampang kolom (h)")
    tinggi = _angka_positif(tinggi_m, "tinggi kolom")
    n = _jumlah_bulat(jumlah)
    volume = b * h * tinggi * n
    return _volume_beton(
        "kolom",
        "V = b x h x tinggi x n",
        f"{b} x {h} x {tinggi} x {n} = {volume:.4f} m³",
        volume,
    )


def hitung_volume_balok(b_m: float, h_m: float, panjang_m: float, jumlah: int = 1) -> EstimateLine:
    """Volume beton balok: ``V = b x h x L x n`` (m³)."""
    b = _angka_positif(b_m, "lebar balok (b)")
    h = _angka_positif(h_m, "tinggi balok (h)")
    panjang = _angka_positif(panjang_m, "panjang balok")
    n = _jumlah_bulat(jumlah)
    volume = b * h * panjang * n
    return _volume_beton(
        "balok",
        "V = b x h x L x n",
        f"{b} x {h} x {panjang} x {n} = {volume:.4f} m³",
        volume,
    )


def hitung_volume_sloof(b_m: float, h_m: float, panjang_m: float, jumlah: int = 1) -> EstimateLine:
    """Volume beton sloof: ``V = b x h x L x n`` (m³)."""
    b = _angka_positif(b_m, "lebar sloof (b)")
    h = _angka_positif(h_m, "tinggi sloof (h)")
    panjang = _angka_positif(panjang_m, "panjang sloof")
    n = _jumlah_bulat(jumlah)
    volume = b * h * panjang * n
    return _volume_beton(
        "sloof",
        "V = b x h x L x n",
        f"{b} x {h} x {panjang} x {n} = {volume:.4f} m³",
        volume,
    )


def hitung_volume_pelat(luas_m2: float, tebal_m: float) -> EstimateLine:
    """Volume beton pelat: ``V = A x t`` (m³)."""
    luas = _angka_positif(luas_m2, "luas pelat")
    tebal = _angka_positif(tebal_m, "tebal pelat")
    volume = luas * tebal
    return _volume_beton(
        "pelat",
        "V = A x t",
        f"{luas} x {tebal} = {volume:.4f} m³",
        volume,
    )


def hitung_volume_pondasi(p_m: float, l_m: float, t_m: float, jumlah: int = 1) -> EstimateLine:
    """Volume beton pondasi telapak: ``V = p x l x t x n`` (m³)."""
    p = _angka_positif(p_m, "panjang pondasi")
    lebar = _angka_positif(l_m, "lebar pondasi")
    t = _angka_positif(t_m, "tebal pondasi")
    n = _jumlah_bulat(jumlah)
    volume = p * lebar * t * n
    return _volume_beton(
        "pondasi",
        "V = p x l x t x n",
        f"{p} x {lebar} x {t} x {n} = {volume:.4f} m³",
        volume,
    )


def hitung_berat_besi(diameter_mm: float, panjang_m: float, jumlah: int = 1) -> EstimateLine:
    """Berat besi beton dengan rumus pendekatan ``d² / 162`` kg/m.

    Args:
        diameter_mm: Diameter besi dalam mm.
        panjang_m: Panjang total per batang dalam m.
        jumlah: Jumlah batang.
    """
    diameter = _angka_positif(diameter_mm, "diameter besi")
    panjang = _angka_positif(panjang_m, "panjang besi")
    n = _jumlah_bulat(jumlah)
    berat = _pastikan_berhingga((diameter**2 / 162.0) * panjang * n, "berat besi")
    return EstimateLine(
        komponen="besi",
        material="besi",
        volume=berat,
        satuan="kg",
        rumus=(f"berat = d² / 162 x L x n = {diameter}² / 162 x {panjang} x {n} = {berat:.3f} kg"),
        asumsi=(
            "Rumus pendekatan berat besi beton d²/162 kg/m (d dalam mm) adalah "
            "pendekatan praktis, bukan pengganti tabel berat produsen. "
            f"Hasil adalah {PERKIRAAN_AWAL}."
        ),
    )


def hitung_jumlah_bata(
    luas_dinding_m2: float,
    panjang_bata_mm: float = 200.0,
    tinggi_bata_mm: float = 100.0,
    tebal_mortar_mm: float = 10.0,
) -> EstimateLine:
    """Jumlah bata dari luas dinding dan ukuran bata + tebal nat.

    ``n = luas / ((p + nat) x (t + nat))`` dengan ukuran dikonversi ke meter.
    """
    luas = _angka_positif(luas_dinding_m2, "luas dinding")
    p = _angka_positif(panjang_bata_mm, "panjang bata")
    t = _angka_positif(tinggi_bata_mm, "tinggi bata")
    nat = _angka_tidak_negatif(tebal_mortar_mm, "tebal mortar")
    bidang_efektif = (p / 1000.0 + nat / 1000.0) * (t / 1000.0 + nat / 1000.0)
    jumlah = _pastikan_berhingga(luas / bidang_efektif, "jumlah bata")
    return EstimateLine(
        komponen="bata",
        material="bata",
        volume=jumlah,
        satuan="buah",
        rumus=(
            f"n = luas / ((p + nat) x (t + nat)) = {luas} / "
            f"(({p}/1000 + {nat}/1000) x ({t}/1000 + {nat}/1000)) = {jumlah:.2f} buah"
        ),
        asumsi=(
            "Ukuran bata dan tebal nat adalah asumsi yang bisa diubah; dihitung "
            "pasangan utuh tanpa memperhitungkan potongan/boros. "
            f"Hasil adalah {PERKIRAAN_AWAL}."
        ),
    )


def hitung_mortar(  # noqa: PLR0917 - argumen campuran eksplisit agar mudah diuji
    volume_mortar_m3: float,
    rasio_semen: float = 1.0,
    rasio_pasir: float = 4.0,
    faktor_kembang: float = 1.3,
    berat_semen_kg_per_m3: float = 1300.0,
    berat_sak_kg: float = 40.0,
) -> list[EstimateLine]:
    """Kebutuhan semen dan pasir dari volume mortar dan rasio campuran.

    Rumus:
        V_kering = V_mortar x faktor_kembang
        m_semen = V_kering x r_s/(r_s + r_p) x rho_semen
        V_pasir = V_kering x r_p/(r_s + r_p)
    """
    volume = _angka_positif(volume_mortar_m3, "volume mortar")
    rs = _angka_tidak_negatif(rasio_semen, "rasio semen")
    rp = _angka_tidak_negatif(rasio_pasir, "rasio pasir")
    if rs + rp <= 0:
        raise ValueError("rasio semen dan pasir tidak boleh keduanya nol.")
    faktor = _angka_positif(faktor_kembang, "faktor kembang")
    rho_semen = _angka_positif(berat_semen_kg_per_m3, "berat semen per m³")
    sak = _angka_positif(berat_sak_kg, "berat per sak")

    kering = volume * faktor
    bagian_semen = rs / (rs + rp)
    bagian_pasir = rp / (rs + rp)
    semen_kg = _pastikan_berhingga(kering * bagian_semen * rho_semen, "kebutuhan semen")
    pasir_m3 = _pastikan_berhingga(kering * bagian_pasir, "kebutuhan pasir")
    jumlah_sak = _pastikan_berhingga(semen_kg / sak, "jumlah sak semen")

    asumsi_umum = (
        f"Rasio {rs:g}:{rp:g}, faktor kembang {faktor:g}, massa jenis semen lepas "
        f"{rho_semen:g} kg/m³, dan 1 sak {sak:g} kg adalah asumsi awal yang bisa "
        f"diubah (bukan ketentuan SNI). Hasil adalah {PERKIRAAN_AWAL}."
    )
    return [
        EstimateLine(
            komponen="mortar",
            material="semen",
            volume=semen_kg,
            satuan="kg",
            rumus=(
                f"m_semen = V x faktor x r_s/(r_s+r_p) x rho = {volume} x {faktor} x "
                f"{rs:g}/({rs:g}+{rp:g}) x {rho_semen:g} = {semen_kg:.2f} kg "
                f"(= {jumlah_sak:.2f} sak @ {sak:g} kg)"
            ),
            asumsi=asumsi_umum,
        ),
        EstimateLine(
            komponen="mortar",
            material="pasir",
            volume=pasir_m3,
            satuan="m³",
            rumus=(
                f"V_pasir = V x faktor x r_p/(r_s+r_p) = {volume} x {faktor} x "
                f"{rp:g}/({rs:g}+{rp:g}) = {pasir_m3:.3f} m³"
            ),
            asumsi=asumsi_umum,
        ),
    ]


__all__ = [
    "hitung_berat_besi",
    "hitung_jumlah_bata",
    "hitung_mortar",
    "hitung_volume_balok",
    "hitung_volume_kolom",
    "hitung_volume_pelat",
    "hitung_volume_pondasi",
    "hitung_volume_sloof",
]
