"""Mesin simulasi: abstraksi, implementasi OpenSees, dan objek hasil.

Struktur paket ini mengikuti ADR-0002:

    results.py          objek hasil netral (tidak tahu solver)
    opensees_bridge.py  terjemahan model -> perintah OpenSees
    frame2d_solver.py   orkestrasi analisis + pengambilan hasil
    engine.py           protokol antarmuka mesin simulasi
"""

from structcollapse.engine.engine import SimulationEngine, engine_for
from structcollapse.engine.frame2d_solver import (
    AnalysisError,
    Frame2DSolver,
    LateralLoadPattern,
    PushoverSettings,
)
from structcollapse.engine.opensees_bridge import (
    ElementModelInfo,
    ModelBuildError,
    SolverUnavailableError,
    compute_element_infos,
    import_ops,
    is_solver_available,
)
from structcollapse.engine.results import (
    AnalysisResult,
    AnalysisStatus,
    PushoverPoint,
    PushoverResult,
    TerminationReason,
)

__all__ = [
    "AnalysisError",
    "AnalysisResult",
    "AnalysisStatus",
    "ElementModelInfo",
    "Frame2DSolver",
    "LateralLoadPattern",
    "ModelBuildError",
    "PushoverPoint",
    "PushoverResult",
    "PushoverSettings",
    "SimulationEngine",
    "SolverUnavailableError",
    "TerminationReason",
    "compute_element_infos",
    "engine_for",
    "import_ops",
    "is_solver_available",
]
