"""Asisten berbasis aturan dengan sitasi dan guardrail untuk draf LLM.

Asisten utama **tidak** memanggil model bahasa eksternal. Jawaban disusun
deterministik dari konten panduan, standar yang tercatat, dan aturan
keselamatan Dexter. Modul guardrail terpisah dapat memeriksa draf teks apa pun
sebelum ditampilkan: angka yang tidak ada di konteks, klaim pondasi tanpa data
tanah, sitasi tak dikenal, dan disclaimer yang hilang.
"""

from __future__ import annotations

import math
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from structcollapse.guide.content import GUIDE_ARTICLES, get_article
from structcollapse.standards.references import STANDARD_REFS

_DISCLAIMER = (
    "Semua hasil Dexter adalah perkiraan awal untuk edukasi dan bukan pengganti "
    "perhitungan serta pengesahan insinyur sipil berwenang."
)
_MAKS_PERTANYAAN = 500
_MAKS_DRAF = 8000
_MAKS_SITASI = 20

_CATATAN_STANDAR = (
    "Edisi dan nomor pasal SNI belum diverifikasi; konfirmasi ke BSN/Kementerian PUPR "
    "sebelum memakai angka standar."
)


@dataclass(frozen=True)
class Sitasi:
    """Satu rujukan jawaban."""

    id: str
    jenis: str
    judul: str
    catatan: str


@dataclass(frozen=True)
class JawabanAsisten:
    """Jawaban deterministik beserta sitasi dan batasannya."""

    topik: str
    jawaban: str
    sitasi: tuple[Sitasi, ...]
    batasan: str = _DISCLAIMER


def _sitasi_panduan(slug: str) -> Sitasi | None:
    article = get_article(slug)
    if article is None:
        return None
    return Sitasi(
        id=f"panduan:{article.slug}",
        jenis="panduan",
        judul=f"Panduan {article.judul}",
        catatan=article.ringkasan,
    )


def _sitasi_standar(kode: str) -> Sitasi | None:
    for ref in STANDARD_REFS:
        if ref.kode == kode:
            return Sitasi(
                id=kode,
                jenis="standar",
                judul=f"{ref.kode} — {ref.judul}",
                catatan=f"Edisi: {ref.edisi}. {_CATATAN_STANDAR}",
            )
    return None


def _sitasi_internal(identifier: str, judul: str, catatan: str) -> Sitasi:
    return Sitasi(id=identifier, jenis="internal", judul=judul, catatan=catatan)


def _kumpulkan_sitasi(*items: Sitasi | None) -> tuple[Sitasi, ...]:
    hasil: list[Sitasi] = []
    terlihat: set[str] = set()
    for item in items:
        if item is not None and item.id not in terlihat:
            terlihat.add(item.id)
            hasil.append(item)
    return tuple(hasil)


def _normalisasi_pertanyaan(pertanyaan: str) -> str:
    if not isinstance(pertanyaan, str):
        raise ValueError("Pertanyaan harus berupa teks.")
    bersih = " ".join(pertanyaan.split())
    if not bersih:
        raise ValueError("Pertanyaan wajib diisi.")
    if len(bersih) > _MAKS_PERTANYAAN:
        raise ValueError(f"Pertanyaan maksimal {_MAKS_PERTANYAAN} karakter.")
    if any(ord(ch) < 32 or 127 <= ord(ch) <= 159 for ch in bersih):
        raise ValueError("Pertanyaan mengandung karakter kontrol.")
    return bersih


def _jawaban_pondasi() -> JawabanAsisten:
    return JawabanAsisten(
        topik="pondasi",
        jawaban=(
            "Tanpa data uji tanah yang tervalidasi (sondir/CPT atau boring/SPT, muka air "
            "tanah, dan status bahaya), Dexter tidak menentukan jenis, dimensi, atau "
            "tulangan pondasi. Data tanah hanya dipakai untuk skrining awal, bukan "
            "kesimpulan daya dukung. Bawa data penyelidikan tanah ke ahli geoteknik "
            "untuk menentukan pondasi."
        ),
        sitasi=_kumpulkan_sitasi(
            _sitasi_panduan("pondasi"),
            _sitasi_standar("SNI 8460"),
            _sitasi_standar("SNI 2847"),
        ),
    )


def _jawaban_standar() -> JawabanAsisten:
    daftar = ", ".join(ref.kode for ref in STANDARD_REFS)
    return JawabanAsisten(
        topik="standar",
        jawaban=(
            f"Dexter merujuk {daftar}. Edisi dan nomor pasal belum diverifikasi, jadi "
            "Dexter tidak mengutip angka koefisien atau pasal tertentu. Cek awal SNI di "
            "Dexter hanya memeriksa kelengkapan data dan cakupan model elastis linier; "
            "hasilnya bukan pernyataan kepatuhan standar."
        ),
        sitasi=_kumpulkan_sitasi(*[_sitasi_standar(ref.kode) for ref in STANDARD_REFS]),
    )


def _jawaban_rab() -> JawabanAsisten:
    return JawabanAsisten(
        topik="rab",
        jawaban=(
            "RAB Dexter dihitung dari volume estimasi material dikali harga satuan. "
            "Setiap harga wajib membawa wilayah, sumber, dan tanggal. Rentang RAB memakai "
            "asumsi variasi harga dari pengguna (bukan interval kepercayaan statistik), "
            "dan eskalasi memakai faktor majemuk (1 + laju)^(hari/365,25). Harga contoh "
            "berlabel 'Contoh' wajib diganti hasil survei sebelum dipakai."
        ),
        sitasi=_kumpulkan_sitasi(
            _sitasi_internal(
                "internal:rab",
                "Perhitungan RAB dan ketidakpastian",
                "Rumus, asumsi variasi, eskalasi, dan jejak harga dihitung di modul estimate.",
            ),
            _sitasi_panduan("pondasi"),
        ),
    )


def _jawaban_komponen(slug: str) -> JawabanAsisten:
    article = get_article(slug)
    if article is None:
        return _jawaban_umum()
    rumus = "; ".join(f"{item.name}: {item.ekspresi} ({item.satuan})" for item in article.rumus)
    return JawabanAsisten(
        topik=slug,
        jawaban=(
            f"{article.judul}: {article.ringkasan} "
            f"Rumus dasar yang ditampilkan panduan: {rumus}. "
            "Dimensi dan tulangan wajib dihitung insinyur; Dexter tidak menetapkan "
            "ukuran komponen dari pertanyaan ini."
        ),
        sitasi=_kumpulkan_sitasi(_sitasi_panduan(slug)),
    )


def _jawaban_gempa() -> JawabanAsisten:
    return JawabanAsisten(
        topik="gempa",
        jawaban=(
            "Analisis rangka Dexter saat ini elastis linier dengan beban nodal. Model ini "
            "belum memiliki P-Delta, diafragma pelat, eksentrisitas massa, peninjauan "
            "torsi, atau kombinasi beban terfaktor. Untuk gempa, bawa hasil ini ke "
            "insinyur struktur dan konfirmasi edisi SNI 1726/SNI 1727 yang berlaku."
        ),
        sitasi=_kumpulkan_sitasi(
            _sitasi_standar("SNI 1726"),
            _sitasi_standar("SNI 1727"),
            _sitasi_internal(
                "internal:analisis",
                "Cakupan analisis elastis linier",
                "Model grid 3D dengan penampang seragam dan beban nodal.",
            ),
        ),
    )


def _jawaban_keamanan() -> JawabanAsisten:
    return JawabanAsisten(
        topik="keamanan",
        jawaban=(
            "Dexter tidak dapat menyatakan sebuah bangunan aman atau tidak aman. Hasil "
            "analisis dan skrining adalah perkiraan awal; keputusan keselamatan wajib "
            "diperiksa dan disahkan insinyur sipil berwenang."
        ),
        sitasi=_kumpulkan_sitasi(
            _sitasi_internal(
                "internal:batasan",
                "Batasan Dexter",
                "Tidak menggantikan perhitungan dan pengesahan insinyur.",
            )
        ),
    )


def _jawaban_umum() -> JawabanAsisten:
    topik = (
        "Pondasi dan tanah, standar SNI, RAB dan harga, komponen struktur "
        "(pondasi, sloof, kolom, balok, pelat, atap), gempa/beban, atau keselamatan bangunan"
    )
    return JawabanAsisten(
        topik="umum",
        jawaban=(
            f"Pertanyaan itu belum cocok dengan aturan jawaban Dexter. Topik yang dapat "
            f"dibahas: {topik}. Asisten ini berbasis aturan dan tidak mengarang jawaban "
            "di luar data yang tersedia."
        ),
        sitasi=_kumpulkan_sitasi(
            _sitasi_internal(
                "internal:panduan",
                "Daftar panduan Dexter",
                ", ".join(article.slug for article in GUIDE_ARTICLES),
            )
        ),
    )


def tanya_asisten(pertanyaan: str) -> JawabanAsisten:  # noqa: PLR0911
    """Susun jawaban deterministik dengan sitasi berdasarkan kata kunci."""
    teks = _normalisasi_pertanyaan(pertanyaan).lower()
    if any(kata in teks for kata in ("aman", "tidak aman", "keselamatan", "runtuh")):
        return _jawaban_keamanan()
    if any(kata in teks for kata in ("pondasi", "tanah", "sondir", "spt", "boring")):
        return _jawaban_pondasi()
    if any(kata in teks for kata in ("sni", "standar", "pasal", "bsn")):
        return _jawaban_standar()
    if any(kata in teks for kata in ("rab", "biaya", "harga", "anggaran", "eskalasi")):
        return _jawaban_rab()
    if any(kata in teks for kata in ("gempa", "beban", "lateral", "torsi", "p-delta")):
        return _jawaban_gempa()
    for article in GUIDE_ARTICLES:
        if article.slug in teks:
            return _jawaban_komponen(article.slug)
    return _jawaban_umum()


# ---------------------------------------------------------------------------
# Guardrail draf LLM
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class TemuanGuardrail:
    """Satu pelanggaran pada draf teks."""

    kode: str
    pesan: str


@dataclass(frozen=True)
class HasilGuardrail:
    """Hasil pemeriksaan draf."""

    aman: bool
    temuan: tuple[TemuanGuardrail, ...]
    catatan: str


_POLA_ANGKA = re.compile(r"(?<![\w.])(\d[\d.,]*)(?![\w])")
_POLA_SNI = re.compile(r"\bSNI\s*\d[\d.\-]*\b", re.IGNORECASE)
_POLA_SITASI = re.compile(r"\[(?:sitasi|sumber):\s*([^\]]+)\]", re.IGNORECASE)
_POLA_PONDASI_AKTIF = re.compile(
    r"\b(?:gunakan|pakai|pilih|sebaiknya)\b[^.]{0,50}\bpondasi\s+"
    r"(?:telapak|bored|bored\s*pile|tiang|sumuran|dangkal|dalam|strauss|pancang)\b",
    re.IGNORECASE,
)
_POLA_UKURAN_PONDASI = re.compile(
    r"\bpondasi\b[^.]{0,30}\b\d+(?:[.,]\d+)?\s*(?:m|cm|mm)\b[^.]{0,30}\b(?:tebal|lebar|diameter|dimensi)\b|"
    r"\b(?:tebal|lebar|diameter|dimensi)\b[^.]{0,20}\bpondasi\b[^.]{0,20}\b\d+(?:[.,]\d+)?\s*(?:m|cm|mm)\b",
    re.IGNORECASE,
)
_DISCLAIMER_FRASA = ("perkiraan awal", "bukan pengganti", "insinyur")


def _kumpulkan_angka(value: object, hasil: set[str], kedalaman: int = 0) -> None:
    if kedalaman > 6:
        return
    if isinstance(value, bool) or value is None:
        return
    if isinstance(value, (int, float)):
        if math.isfinite(float(value)):
            teks = f"{float(value):g}"
            hasil.add(teks)
        return
    if isinstance(value, str):
        for token in _POLA_ANGKA.findall(value):
            hasil.add(token.replace(",", "."))
        return
    if isinstance(value, Mapping):
        for item in value.values():
            _kumpulkan_angka(item, hasil, kedalaman + 1)
        return
    if isinstance(value, Sequence):
        for item in value:
            _kumpulkan_angka(item, hasil, kedalaman + 1)


def _kanonik_angka(token: str) -> str:
    bersih = token.rstrip(".,").replace(",", ".")
    try:
        angka = float(bersih)
    except ValueError:
        return bersih
    if not math.isfinite(angka):
        return bersih
    return f"{angka:g}"


def _memiliki_data_tanah(konteks: Mapping[str, Any] | None) -> bool:
    if not konteks:
        return False
    for key in ("data_tanah", "soil", "sondir", "boring", "hasil_tanah"):
        nilai = konteks.get(key)
        if nilai in (True, "ada", "tersedia"):
            return True
        if isinstance(nilai, Mapping) and nilai:
            return True
        if isinstance(nilai, Sequence) and not isinstance(nilai, (str, bytes)) and len(nilai) > 0:
            return True
    return False


def _kumpulkan_sitasi_diizinkan(konteks: Mapping[str, Any] | None) -> set[str]:
    diizinkan = {f"panduan:{article.slug}" for article in GUIDE_ARTICLES}
    diizinkan.update({article.slug for article in GUIDE_ARTICLES})
    diizinkan.update({ref.kode for ref in STANDARD_REFS})
    diizinkan.update({f"internal:{name}" for name in ("rab", "analisis", "batasan", "panduan")})
    diizinkan.update({"internal:rab", "internal:analisis", "internal:batasan", "internal:panduan"})
    if konteks and isinstance(konteks.get("sitasi_diizinkan"), Sequence):
        for item in konteks["sitasi_diizinkan"]:
            if isinstance(item, str) and item.strip():
                diizinkan.add(item.strip())
    return diizinkan


def periksa_draf_llm(
    teks: str,
    konteks: Mapping[str, Any] | None = None,
) -> HasilGuardrail:
    """Periksa draf teks (mis. usulan LLM) sebelum ditampilkan.

    Pemeriksaan:
      - Angka pada draf harus muncul di konteks atau berupa nomor SNI yang
        dikenal; angka lain dianggap tidak bersumber.
      - Klaim memilih/menetapkan pondasi ditolak bila konteks tidak memuat data
        tanah.
      - Penanda ``[sitasi: ...]``/``[sumber: ...]`` harus dikenal.
      - Draf harus memuat frasa disclaimer (perkiraan awal/bukan pengganti/
        insinyur).
    """
    if not isinstance(teks, str):
        raise ValueError("Draf harus berupa teks.")
    if len(teks) > _MAKS_DRAF:
        raise ValueError(f"Draf maksimal {_MAKS_DRAF} karakter.")
    bersih = teks.strip()
    temuan: list[TemuanGuardrail] = []
    if not bersih:
        temuan.append(TemuanGuardrail("kosong", "Draf kosong."))
        return HasilGuardrail(False, tuple(temuan), "Draf tidak dapat ditampilkan.")

    # Angka pada nomor SNI tidak dianggap klaim angka teknis baru.
    teks_tanpa_sni = _POLA_SNI.sub("SNI", bersih)
    diizinkan = _kumpulkan_sitasi_diizinkan(konteks)
    for ref in STANDARD_REFS:
        teks_tanpa_sni = teks_tanpa_sni.replace(ref.kode, "SNI")
    konteks_angka: set[str] = set()
    if konteks:
        _kumpulkan_angka(konteks, konteks_angka)
        # Sitasi diizinkan juga bagian dari konteks yang sah.
        _kumpulkan_angka(sorted(diizinkan), konteks_angka)
    for token in _POLA_ANGKA.findall(teks_tanpa_sni):
        kanonik = _kanonik_angka(token)
        if kanonik and kanonik not in konteks_angka:
            temuan.append(
                TemuanGuardrail(
                    "angka-tanpa-sumber",
                    f"Angka '{token}' tidak ditemukan di konteks yang diberikan.",
                )
            )
            break

    if not _memiliki_data_tanah(konteks) and (
        _POLA_PONDASI_AKTIF.search(bersih) or _POLA_UKURAN_PONDASI.search(bersih)
    ):
        temuan.append(
            TemuanGuardrail(
                "pondasi-tanpa-tanah",
                "Draf menentukan jenis/dimensi pondasi padahal konteks tidak memuat data tanah.",
            )
        )

    sitasi_dipakai = [item.strip() for item in _POLA_SITASI.findall(bersih)]
    if len(sitasi_dipakai) > _MAKS_SITASI:
        temuan.append(TemuanGuardrail("sitasi-berlebih", "Jumlah sitasi melebihi batas."))
    for item in sitasi_dipakai:
        if item not in diizinkan:
            temuan.append(
                TemuanGuardrail("sitasi-tidak-dikenal", f"Sitasi '{item}' tidak dikenal.")
            )

    if not any(frasa in bersih.lower() for frasa in _DISCLAIMER_FRASA):
        temuan.append(
            TemuanGuardrail(
                "disclaimer-hilang",
                "Draf tidak memuat disclaimer perkiraan awal/insinyur.",
            )
        )

    return HasilGuardrail(
        aman=not temuan,
        temuan=tuple(temuan),
        catatan=(
            "Draf lolos guardrail dasar; tetap perlu ditinjau manusia."
            if not temuan
            else "Draf tidak aman ditampilkan tanpa perbaikan."
        ),
    )


__all__ = [
    "HasilGuardrail",
    "JawabanAsisten",
    "Sitasi",
    "TemuanGuardrail",
    "periksa_draf_llm",
    "tanya_asisten",
]
