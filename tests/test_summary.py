"""Tes ringkasan keputusan dan lembar diskusi insinyur."""

from __future__ import annotations

from structcollapse import DISCLAIMER_ID
from structcollapse.report.summary import (
    buat_lembar_diskusi_markdown,
    buat_ringkasan_markdown,
)

PROYEK = {
    "nama": "Rumah Uji",
    "fungsi": "rumah_tinggal",
    "provinsi": "Jawa Tengah",
    "kabupaten": "Semarang",
    "luas_m2": 100.0,
    "jumlah_lantai": 2,
    "tinggi_lantai_m": 3.2,
    "sistem_struktur": "rangka_beton",
    "catatan": "",
}


def test_ringkasan_memuat_data_dan_tidak_mengarang() -> None:
    teks = buat_ringkasan_markdown(
        project=PROYEK,
        decisions=[
            {
                "judul": "Struktur utama",
                "keputusan": "Rangka beton",
                "status": "diterapkan",
                "alasan": "Diskusi keluarga",
            }
        ],
        timeline=[{"kode": "denah", "label": "Denah", "selesai": True, "catatan": ""}],
        parameters={"zona_gempa": "belum dicek"},
        jumlah_revisi=2,
        updated_at="2026-12-30T10:00:00+00:00",
        peringatan=["Harga contoh bawaan masih dipakai."],
    )
    assert "perkiraan awal" in teks.lower()
    assert "Rumah Uji" in teks
    assert "Rangka beton" in teks
    assert "Jumlah revisi parameter: 2" in teks
    assert "Harga contoh bawaan masih dipakai." in teks
    assert "Belum ada" not in teks.split("## Keputusan desain")[1].split("##")[0]
    assert "[data tidak tersedia]" not in teks


def test_ringkasan_kosong_menulis_belum_ada() -> None:
    teks = buat_ringkasan_markdown(project=PROYEK)
    assert "Belum ada keputusan yang dicatat." in teks
    assert "Belum ada checklist tahap yang tersimpan." in teks
    assert "Belum ada parameter yang disimpan." in teks


def test_lembar_diskusi_memuat_pertanyaan_dan_data_kurang() -> None:
    teks = buat_lembar_diskusi_markdown(
        project=PROYEK,
        decisions=[
            {
                "judul": "Pondasi",
                "keputusan": "Tunda sampai data tanah",
                "status": "catatan",
                "alasan": "Belum sondir",
            }
        ],
        timeline=[{"kode": "tanah", "label": "Uji tanah", "selesai": False, "catatan": ""}],
        parameters={"tinggi": 3.2},
        data_hilang=["Data uji tanah."],
        peringatan=["Harga contoh."],
    )
    assert "Lembar Diskusi Insinyur" in teks
    assert "Data uji tanah." in teks
    assert "Harga contoh." in teks
    assert "Pertanyaan untuk insinyur" in teks
    assert "Belum ada tahap yang dicentang selesai." in teks
    assert DISCLAIMER_ID in teks
    assert "perkiraan awal" in teks.lower()


def test_markdown_menetralkan_pipa_dan_kontrol() -> None:
    teks = buat_ringkasan_markdown(
        project={**PROYEK, "nama": "Rumah | A\x00B"},
        decisions=[{"judul": "A|B", "keputusan": "x\ny", "status": "catatan", "alasan": ""}],
    )
    assert "Rumah \\| A B" in teks
    assert "A\\|B" in teks
