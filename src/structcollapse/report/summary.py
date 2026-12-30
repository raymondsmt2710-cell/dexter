"""Ringkasan keputusan proyek dan lembar diskusi insinyur (Markdown).

Kedua dokumen hanya merangkum data yang diberikan pemanggil. Tidak ada angka
atau kesimpulan baru yang ditambahkan. Semua bagian yang belum lengkap
ditulis eksplisit sebagai data yang perlu dilengkapi.
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from typing import Any

from structcollapse import DISCLAIMER_ID
from structcollapse.estimate.estimate import PERKIRAAN_AWAL

_KARAKTER_KONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_MAKS_TEKS = 2000


def _bersih(nilai: object) -> str:
    teks = _KARAKTER_KONTROL.sub(" ", str(nilai)).replace("\r\n", "\n").replace("\r", "\n")
    teks = teks.strip()
    if len(teks) > _MAKS_TEKS:
        return teks[:_MAKS_TEKS] + " ... (dipotong)"
    return teks


def _sel(nilai: object, kosong: str = "-") -> str:
    teks = _bersih(nilai)
    return teks if teks else kosong


def _baris_tabel(header: Sequence[str], rows: Sequence[Sequence[object]]) -> list[str]:
    lines = [
        "| " + " | ".join(header) + " |",
        "| " + " | ".join("---" for _ in header) + " |",
    ]
    for row in rows:
        cells = [_sel(cell).replace("|", "\\|").replace("\n", " ") for cell in row]
        lines.append("| " + " | ".join(cells) + " |")
    return lines


def _project_dict(project: Any) -> dict[str, Any]:
    if isinstance(project, Mapping):
        return {str(key): value for key, value in project.items()}
    if hasattr(project, "model_dump"):
        return dict(project.model_dump())
    if hasattr(project, "__dataclass_fields__"):
        from dataclasses import asdict

        return dict(asdict(project))
    raise TypeError("project harus berupa mapping atau model data.")


def _list_of_dicts(value: object) -> list[dict[str, Any]]:
    if not isinstance(value, Sequence) or isinstance(value, (str, bytes)):
        return []
    hasil: list[dict[str, Any]] = []
    for item in value:
        if isinstance(item, Mapping):
            hasil.append({str(key): val for key, val in item.items()})
    return hasil


def buat_ringkasan_markdown(
    *,
    project: Any,
    decisions: Sequence[Mapping[str, Any]] = (),
    timeline: Sequence[Mapping[str, Any]] = (),
    parameters: Mapping[str, Any] | None = None,
    jumlah_revisi: int = 0,
    updated_at: str | None = None,
    peringatan: Sequence[str] = (),
) -> str:
    """Rakit ringkasan keputusan proyek dalam Markdown.

    Args:
        project: Data proyek (``ProjectInput``, model, atau mapping).
        decisions: Daftar keputusan berisi ``judul``, ``keputusan``,
            ``alasan``, dan ``status``.
        timeline: Daftar tahap berisi ``kode``, ``label``, ``selesai``,
            dan ``catatan``.
        parameters: Parameter ruang kerja yang tersimpan.
        jumlah_revisi: Banyaknya revisi parameter tersimpan.
        updated_at: Waktu pembaruan terakhir (ISO), bila ada.
        peringatan: Peringatan konsistensi dari data lain.

    Returns:
        Teks Markdown siap diunduh.
    """
    data = _project_dict(project)
    lines: list[str] = [
        f"# Ringkasan Keputusan Proyek — {_sel(data.get('nama'), 'Tanpa nama')}",
        "",
        f"> **Status: {PERKIRAAN_AWAL}.** {DISCLAIMER_ID}",
        "",
        "## Data proyek",
        "",
    ]
    lines.extend(
        _baris_tabel(
            ["Field", "Nilai"],
            [
                ["Nama", data.get("nama")],
                ["Fungsi", data.get("fungsi")],
                ["Provinsi", data.get("provinsi")],
                ["Kabupaten/kota", data.get("kabupaten")],
                ["Luas lantai (m2)", data.get("luas_m2")],
                ["Jumlah lantai", data.get("jumlah_lantai")],
                ["Tinggi lantai (m)", data.get("tinggi_lantai_m")],
                ["Sistem struktur", data.get("sistem_struktur")],
                ["Catatan", data.get("catatan")],
            ],
        )
    )
    lines.extend(["", "## Keputusan desain", ""])
    keputusan = _list_of_dicts(decisions)
    if keputusan:
        lines.extend(
            _baris_tabel(
                ["Judul", "Keputusan", "Status", "Alasan"],
                [
                    [
                        item.get("judul"),
                        item.get("keputusan"),
                        item.get("status"),
                        item.get("alasan"),
                    ]
                    for item in keputusan
                ],
            )
        )
    else:
        lines.append("Belum ada keputusan yang dicatat.")

    lines.extend(["", "## Checklist tahap", ""])
    tahap = _list_of_dicts(timeline)
    if tahap:
        lines.extend(
            _baris_tabel(
                ["Kode", "Tahap", "Selesai", "Catatan"],
                [
                    [
                        item.get("kode"),
                        item.get("label"),
                        "ya" if item.get("selesai") else "belum",
                        item.get("catatan"),
                    ]
                    for item in tahap
                ],
            )
        )
    else:
        lines.append("Belum ada checklist tahap yang tersimpan.")

    lines.extend(["", "## Parameter tersimpan", ""])
    if parameters:
        lines.extend(
            _baris_tabel(
                ["Parameter", "Nilai"],
                [[key, value] for key, value in sorted(parameters.items(), key=lambda kv: kv[0])],
            )
        )
    else:
        lines.append("Belum ada parameter yang disimpan.")

    lines.extend(
        [
            "",
            "## Jejak revisi",
            "",
            f"- Jumlah revisi parameter: {int(jumlah_revisi)}",
            f"- Terakhir diperbarui: {_sel(updated_at, 'belum tercatat')}",
            "",
            "## Peringatan konsistensi",
            "",
        ]
    )
    peringatan_bersih = [_bersih(item) for item in peringatan if _bersih(item)]
    if peringatan_bersih:
        lines.extend(f"- {item}" for item in peringatan_bersih)
    else:
        lines.append("- Tidak ada peringatan tambahan yang diberikan saat ringkasan dibuat.")
    lines.extend(
        [
            "",
            "## Batasan",
            "",
            "- Ringkasan ini hanya menyalin data yang tercatat di Dexter.",
            "- Keputusan akhir, dimensi, tulangan, dan keselamatan bangunan wajib "
            "diperiksa dan disahkan insinyur sipil berwenang.",
            "- Tanpa penyelidikan tanah yang tervalidasi, Dexter tidak menentukan "
            "jenis, dimensi, atau tulangan pondasi.",
            "",
        ]
    )
    return "\n".join(lines)


def buat_lembar_diskusi_markdown(  # noqa: PLR0912 - susunan bagian markdown
    *,
    project: Any,
    decisions: Sequence[Mapping[str, Any]] = (),
    timeline: Sequence[Mapping[str, Any]] = (),
    parameters: Mapping[str, Any] | None = None,
    data_hilang: Sequence[str] = (),
    peringatan: Sequence[str] = (),
) -> str:
    """Rakit lembar diskusi insinyur berisi pertanyaan dan data yang perlu dibawa."""
    data = _project_dict(project)
    lines: list[str] = [
        f"# Lembar Diskusi Insinyur — {_sel(data.get('nama'), 'Tanpa nama')}",
        "",
        f"> **Status: {PERKIRAAN_AWAL}.** Lembar ini adalah bahan diskusi, bukan "
        "desain final dan bukan pernyataan aman/tidak aman.",
        "",
        "## Ringkasan data untuk dibawa",
        "",
    ]
    lines.extend(
        _baris_tabel(
            ["Field", "Nilai"],
            [
                ["Fungsi bangunan", data.get("fungsi")],
                [
                    "Lokasi",
                    f"{_sel(data.get('kabupaten'), '-')}, {_sel(data.get('provinsi'), '-')}",
                ],
                ["Luas lantai (m2)", data.get("luas_m2")],
                ["Jumlah lantai", data.get("jumlah_lantai")],
                ["Tinggi lantai (m)", data.get("tinggi_lantai_m")],
                ["Sistem struktur tercatat", data.get("sistem_struktur")],
            ],
        )
    )
    lines.extend(["", "## Data yang tercatat", ""])
    if decisions:
        lines.append("### Keputusan pengguna")
        lines.append("")
        for item in _list_of_dicts(decisions):
            lines.append(
                f"- **{_sel(item.get('judul'))}** — {_sel(item.get('keputusan'))} "
                f"(status: {_sel(item.get('status'))}). Alasan: {_sel(item.get('alasan'), '-')}"
            )
        lines.append("")
    if timeline:
        lines.append("### Tahap yang sudah dicentang")
        lines.append("")
        selesai = [item for item in _list_of_dicts(timeline) if item.get("selesai")]
        if selesai:
            for item in selesai:
                lines.append(
                    f"- {_sel(item.get('kode'))} — {_sel(item.get('label'))}"
                    + (f" ({_sel(item.get('catatan'))})" if item.get("catatan") else "")
                )
        else:
            lines.append("- Belum ada tahap yang dicentang selesai.")
        lines.append("")
    if parameters:
        lines.append("### Parameter ruang kerja")
        lines.append("")
        for key, value in sorted(parameters.items(), key=lambda kv: kv[0]):
            lines.append(f"- {_sel(key)}: {_sel(value)}")
        lines.append("")

    lines.extend(["## Pertanyaan untuk insinyur", ""])
    pertanyaan = [
        "Apakah beban mati, hidup, angin, dan gempa sudah dihitung sesuai fungsi "
        "dan lokasi bangunan?",
        "Apakah kombinasi beban dan faktor keutamaan yang dipakai sudah sesuai "
        "standar yang berlaku?",
        "Apakah model rangka elastis linier sudah mewakili perilaku bangunan, "
        "termasuk bila jumlah lantai lebih dari dua?",
        "Apakah dimensi, tulangan, sambungan, dan stabilitas elemen sudah diperhitungkan?",
        "Apakah hasil penyelidikan tanah sudah cukup untuk menentukan jenis dan dimensi pondasi?",
        "Apakah biaya satuan, wilayah, sumber, dan tanggal harga sudah sesuai kondisi lapangan?",
    ]
    for nomor, teks in enumerate(pertanyaan, start=1):
        lines.append(f"{nomor}. {teks}")

    lines.extend(["", "## Data yang masih kurang", ""])
    kurang = [_bersih(item) for item in data_hilang if _bersih(item)]
    if kurang:
        lines.extend(f"- {item}" for item in kurang)
    else:
        lines.append(
            "- Tidak ada daftar data kurang yang dikirim; periksa ulang kelengkapan "
            "sebelum diskusi."
        )

    lines.extend(["", "## Peringatan yang perlu dibahas", ""])
    peringatan_bersih = [_bersih(item) for item in peringatan if _bersih(item)]
    if peringatan_bersih:
        lines.extend(f"- {item}" for item in peringatan_bersih)
    else:
        lines.append("- Tidak ada peringatan tambahan yang diberikan saat lembar dibuat.")

    lines.extend(
        [
            "",
            "## Catatan",
            "",
            DISCLAIMER_ID,
            "",
        ]
    )
    return "\n".join(lines)


__all__ = ["buat_lembar_diskusi_markdown", "buat_ringkasan_markdown"]
