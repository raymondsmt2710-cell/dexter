"""Antarmuka abstrak mesin simulasi (ADR-0002).

Apa yang dilakukan modul ini
============================
Mendefinisikan **kontrak** yang harus dipenuhi mesin simulasi apa pun.
Tujuannya: aplikasi tidak terikat pada OpenSees, sehingga mesin lain
(mis. mesin FE original berbasis NumPy) bisa ditambahkan tanpa menulis
ulang modul analisis dan pelaporan.

Mengapa `Protocol` dan bukan kelas abstrak?
-------------------------------------------
`Protocol` (PEP 544) memungkinkan *structural typing*: sebuah kelas cukup
memiliki method yang sama untuk dianggap memenuhi kontrak, tanpa harus
mewarisi kelas dasar. Ini lebih fleksibel dan tidak menambah ketergantungan.

Kontrak ini sengaja MINIMAL (hanya yang dibutuhkan saat ini). Menambah
method memaksa semua implementasi mengikutinya, jadi kontrak tumbuh
bersama kebutuhan (ADR-0002).

Pemakaian:

    from structcollapse.engine.engine import engine_for
    engine = engine_for("opensees", model, nonlinear=..., yield_stress=...)
    curve = engine.run_pushover(gravity, lateral, settings)
"""

from __future__ import annotations

from typing import Any, Protocol, runtime_checkable

from structcollapse.engine.results import AnalysisResult, PushoverResult
from structcollapse.model.frame2d import Frame2DModel


@runtime_checkable
class SimulationEngine(Protocol):
    """Kontrak minimal mesin simulasi rangka.

    Implementasi saat ini: `Frame2DSolver` (OpenSeesPy).
    """

    model: Frame2DModel

    def run_gravity(self, load_vector: dict[int, tuple[float, float, float]]) -> AnalysisResult:
        """Analisis gravitasi, mengembalikan perpindahan dan gaya dalam."""
        ...

    def run_pushover(
        self,
        gravity_load_vector: dict[int, tuple[float, float, float]],
        lateral_pattern: Any,
        settings: Any,
    ) -> PushoverResult:
        """Analisis pushover displacement-controlled, mengembalikan kurva kapasitas."""
        ...

    def run_seismic(
        self,
        gravity_load_vector: dict[int, tuple[float, float, float]],
        seismic_nodal_forces: dict[int, tuple[float, float, float]],
        direction_sign: float = 1.0,
    ) -> AnalysisResult:
        """Analisis gempa statik ekuivalen."""
        ...


def engine_for(backend: str, model: Frame2DModel, **kwargs: Any) -> SimulationEngine:
    """Buat instance mesin simulasi berdasarkan nama backend.

    Args:
        backend: Nama backend. Saat ini hanya "opensees".
        model: Model bangunan.
        **kwargs: Diteruskan ke konstruktor backend (mis. `nonlinear`,
            `yield_stress`, `hinge_config`).

    Returns:
        Instance mesin yang memenuhi `SimulationEngine`.

    Raises:
        ValueError: Bila backend tidak dikenal.

    Example:
        >>> # engine = engine_for("opensees", model, nonlinear=NonlinearModel.ELASTIC)
    """
    normalized = backend.strip().lower()
    if normalized == "opensees":
        # Impor di dalam fungsi agar aplikasi bisa diimpor tanpa OpenSees
        # terpasang (impor lazy, lihat ADR-0003).
        from structcollapse.engine.frame2d_solver import Frame2DSolver

        return Frame2DSolver(model, **kwargs)

    raise ValueError(
        f"Backend mesin simulasi tidak dikenal: {backend!r}. "
        "Tersedia: 'opensees'. (Mesin alternatif direncanakan untuk jalur "
        "lisensi komersial, lihat docs/adr/0003-licensing-strategy.md.)"
    )


__all__ = ["SimulationEngine", "engine_for"]
