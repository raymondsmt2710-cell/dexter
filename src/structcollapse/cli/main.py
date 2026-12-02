"""CLI Fase 1: jalankan analisis gravitasi dan gempa statik ekuivalen.

Pemakaian (dari akar proyek, dengan virtual environment aktif):

    python -m structcollapse.cli.main --out results

Menghasilkan:
    results/drift_gravitasi.csv
    results/drift_gempa.csv
    results/gaya_dalam_gravitasi.csv
    results/gaya_dalam_gempa.csv
    results/ringkasan.txt
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

from structcollapse import DISCLAIMER_ID
from structcollapse.analysis.results import (
    compute_story_drifts,
    extract_member_forces,
    reaction_equilibrium_check,
)
from structcollapse.engine.frame2d_solver import AnalysisError, Frame2DSolver
from structcollapse.engine.opensees_bridge import SolverUnavailableError
from structcollapse.loads.gravity import total_gravity_load_N
from structcollapse.output.reports import (
    AnalysisBundle,
    format_summary,
    write_drift_csv,
    write_member_forces_csv,
)


def _example_builders() -> Any:
    """Impor modul contoh dari folder examples/ tanpa menjadikannya paket.

    Returns:
        Modul `phase1_example`. Diberi tipe `Any` karena modul ini berada di
        luar paket dan sengaja tidak dijadikan bagian distribusi (hanya
        contoh yang bisa dijalankan).
    """
    root = Path(__file__).resolve().parents[3]
    examples_dir = root / "examples"
    if str(examples_dir) not in sys.path:
        sys.path.insert(0, str(examples_dir))
    import phase1_example

    return phase1_example


def run_phase1(out_dir: Path) -> int:
    """Jalankan seluruh alur Fase 1 dan tulis keluaran.

    Args:
        out_dir: Direktori keluaran.

    Returns:
        Kode keluar (0 = sukses).
    """
    example = _example_builders()
    model = example.build_example_model()
    gravity_vector, seismic_vector, base_shear, period = example.build_example_load_vectors(model)

    total_load = total_gravity_load_N(gravity_vector)
    solver = Frame2DSolver(model)

    print(f"Membangun solver untuk: {model.name}")
    print(f"Total beban gravitasi: {total_load / 1000.0:.2f} kN")
    print(f"Gaya geser dasar gempa: {base_shear / 1000.0:.2f} kN (Ta = {period:.4f} s)")

    bundles: list[AnalysisBundle] = []

    # --- Kasus 1: gravitasi ------------------------------------------- #
    result_g = solver.run_gravity(gravity_vector)
    ok, diff = reaction_equilibrium_check(result_g, total_load)
    print(f"[gravitasi] keseimbangan vertikal: {'OK' if ok else 'GAGAL'} (selisih {diff:.3e} N)")

    bundles.append(
        AnalysisBundle(
            label="GRAVITASI",
            drifts=compute_story_drifts(model, result_g),
            member_forces=extract_member_forces(result_g),
            notes=[f"Keseimbangan vertikal: {'OK' if ok else 'TIDAK SEIMBANG'}"],
        )
    )

    # --- Kasus 2: gempa statik ekuivalen ------------------------------ #
    result_s = solver.run_seismic(gravity_vector, seismic_vector, direction_sign=1.0)
    bundles.append(
        AnalysisBundle(
            label="GEMPA +X",
            drifts=compute_story_drifts(model, result_s),
            member_forces=extract_member_forces(result_s),
            base_shear_N=base_shear,
            period_s=period,
            notes=["Gempa statik ekuivalen, arah +X, simpangan total."],
        )
    )

    # --- Tulis keluaran ----------------------------------------------- #
    out_dir.mkdir(parents=True, exist_ok=True)
    for bundle in bundles:
        suffix = "gravitasi" if "GRAVITASI" in bundle.label else "gempa"
        write_drift_csv(out_dir / f"drift_{suffix}.csv", bundle)
        write_member_forces_csv(out_dir / f"gaya_dalam_{suffix}.csv", bundle)

    summary = format_summary(model, bundles)
    summary_path = out_dir / "ringkasan.txt"
    summary_path.write_text(summary, encoding="utf-8")
    print()
    print(summary)
    print()
    print(f"Keluaran ditulis ke: {out_dir.resolve()}")
    print(DISCLAIMER_ID)
    return 0


def main(argv: list[str] | None = None) -> int:
    """Entry point CLI."""
    parser = argparse.ArgumentParser(
        prog="structcollapse",
        description="StructCollapse AI - analisis rangka 2D Fase 1 (gravitasi + gempa).",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=Path("results"),
        help="Direktori keluaran CSV dan ringkasan (default: results)",
    )
    args = parser.parse_args(argv)

    try:
        return run_phase1(args.out)
    except SolverUnavailableError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    except AnalysisError as exc:
        print(f"ERROR ANALISIS: {exc}", file=sys.stderr)
        return 3


if __name__ == "__main__":
    raise SystemExit(main())
