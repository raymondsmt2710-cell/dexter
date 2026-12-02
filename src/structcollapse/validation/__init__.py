"""Validasi independen dan benchmark (Fase 3).

Paket ini menjawab satu pertanyaan: **apakah hasil simulasi bisa dipercaya?**
Ia tidak menambah fitur analisis baru. Isinya:

  - `reference`: solver elastis independen (direct stiffness, NumPy).
  - `benchmarks`: kasus uji dengan jawaban analitik/pembanding.
  - `runner`: menjalankan kasus dan menilai selisih terhadap toleransi.
  - `report`: laporan Markdown yang jujur (termasuk kegagalan).

Prinsip: **kegagalan validasi adalah temuan, bukan aib.** Laporan harus
menampilkan selisih apa adanya, bukan menyembunyikannya.
"""

from __future__ import annotations

from structcollapse.validation.reference import (
    ReferenceSolution,
    ReferenceSolverError,
    solve_linear_frame,
)

__all__ = [
    "ReferenceSolution",
    "ReferenceSolverError",
    "solve_linear_frame",
]
