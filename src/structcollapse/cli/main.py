"""CLI Fase 1 & 2: gravitasi, gempa, pushover, dan kolom hilang.

Pemakaian (dari akar proyek, dengan virtual environment aktif):

    structcollapse --out results
    structcollapse --out results --dlf 1.5
    python -m structcollapse.cli.main --out results

Menghasilkan di direktori keluaran:
    ringkasan.txt                  ringkasan gravitasi + gempa
    drift_gravitasi.csv            simpangan antar lantai (gravitasi)
    drift_gempa.csv                simpangan antar lantai (gempa)
    gaya_dalam_gravitasi.csv       gaya dalam elemen (gravitasi)
    gaya_dalam_gempa.csv           gaya dalam elemen (gempa)
    kurva_kapasitas.csv            kurva kapasitas pushover
    laporan_pushover.txt           laporan pushover lengkap
    laporan_keruntuhan.txt         laporan skenario kolom hilang
    keruntuhan_ringkasan.csv       ringkasan status per skenario
    keruntuhan_iterasi.csv         riwayat iterasi kegagalan
    keruntuhan_demand.csv          DCR setiap elemen per iterasi

Analisis pushover dan kolom hilang hanya dijalankan bila OpenSeesPy
terpasang.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

from structcollapse import DISCLAIMER_ID
from structcollapse.analysis.capacity import capacity_metrics
from structcollapse.analysis.column_loss_config import ColumnLossConfig
from structcollapse.analysis.progressive_collapse import run_progressive_collapse
from structcollapse.analysis.results import (
    compute_story_drifts,
    extract_member_forces,
    reaction_equilibrium_check,
)
from structcollapse.analysis.scenarios import generate_column_loss_scenarios
from structcollapse.core.plastic_section import equivalent_yield_stress_from_moment
from structcollapse.engine.frame2d_solver import (
    AnalysisError,
    Frame2DSolver,
    LateralLoadPattern,
    PushoverSettings,
)
from structcollapse.engine.opensees_bridge import SolverUnavailableError
from structcollapse.engine.results import PushoverResult
from structcollapse.loads.gravity import total_gravity_load_N
from structcollapse.model.nonlinear import NonlinearModel
from structcollapse.output.collapse_report import (
    format_collapse_report,
    write_collapse_demands_csv,
    write_collapse_iterations_csv,
    write_collapse_summary_csv,
)
from structcollapse.output.pushover_report import format_pushover_report
from structcollapse.output.reports import (
    AnalysisBundle,
    format_summary,
    write_drift_csv,
    write_member_forces_csv,
)


def _load_example_module() -> Any:
    """Impor modul contoh dari folder examples/ tanpa menjadikannya paket.

    Returns:
        Modul `phase1_example`. Diberi tipe `Any` karena modul ini berada di
        luar paket dan sengaja tidak dijadikan bagian distribusi.
    """
    root = Path(__file__).resolve().parents[3]
    examples_dir = root / "examples"
    if str(examples_dir) not in sys.path:
        sys.path.insert(0, str(examples_dir))
    import phase1_example

    return phase1_example


def _write_capacity_curve_csv(path: Path, result: PushoverResult) -> Path:
    """Tulis kurva kapasitas ke CSV.

    Args:
        path: Lokasi file.
        result: Hasil pushover.

    Returns:
        Path yang ditulis.
    """
    import csv

    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(
            [
                "langkah",
                "perpindahan_m",
                "gaya_geser_N",
                "drift_ratio",
                "rasio_rotasi_plastis",
                "konvergen",
            ]
        )
        for p in result.points:
            hinge = (
                "" if p.max_hinge_rotation_ratio is None else f"{p.max_hinge_rotation_ratio:.6f}"
            )
            writer.writerow(
                [
                    p.step,
                    f"{p.control_displacement:.9e}",
                    f"{p.base_shear:.9e}",
                    f"{p.drift_ratio:.9e}",
                    hinge,
                    int(p.converged),
                ]
            )
    return path


def run_phase1(out_dir: Path, *, dlf: float = 2.0) -> int:
    """Jalankan seluruh alur Fase 1 & 2 dan tulis keluaran.

    Args:
        out_dir: Direktori keluaran.
        dlf: Faktor pembebanan dinamis untuk skenario kolom hilang.
            Default 2.0 (konvensi GSA; PERLU VERIFIKASI).

    Returns:
        Kode keluar (0 = sukses).
    """
    example = _load_example_module()
    model = example.build_example_model()
    gravity_vector = example.example_gravity_vector(model)
    seismic_vector, base_shear, period = example.build_example_seismic_forces(model)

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

    # --- Tulis keluaran gravitasi & gempa ----------------------------- #
    out_dir.mkdir(parents=True, exist_ok=True)
    for bundle in bundles:
        suffix = "gravitasi" if "GRAVITASI" in bundle.label else "gempa"
        write_drift_csv(out_dir / f"drift_{suffix}.csv", bundle)
        write_member_forces_csv(out_dir / f"gaya_dalam_{suffix}.csv", bundle)

    summary = format_summary(model, bundles)
    (out_dir / "ringkasan.txt").write_text(summary, encoding="utf-8")
    print()
    print(summary)

    # --- Kasus 3: pushover (butuh model sendi plastis) ---------------- #
    exit_code = _run_pushover_case(example, model, gravity_vector, out_dir)

    # --- Kasus 4: skenario kolom hilang (Fase 2) ---------------------- #
    _run_column_loss_cases(example, model, gravity_vector, out_dir, dlf=dlf)

    print()
    print(f"Keluaran ditulis ke: {out_dir.resolve()}")
    print(DISCLAIMER_ID)
    return exit_code


def _run_pushover_case(
    example: Any,
    model: Any,
    gravity_vector: dict[int, tuple[float, float, float]],
    out_dir: Path,
) -> int:
    """Jalankan pushover dan tulis laporannya.

    Args:
        example: Modul contoh.
        model: Model bangunan.
        gravity_vector: Beban gravitasi.
        out_dir: Direktori keluaran.

    Returns:
        0 bila berhasil, kode non-nol bila gagal.
    """
    section = example.example_section()
    yield_moment = example.SECTION_YIELD_MOMENT_NM
    yield_stress = equivalent_yield_stress_from_moment(section, yield_moment)

    try:
        pushover_solver = Frame2DSolver(
            model, nonlinear=NonlinearModel.PLASTIC_HINGE, yield_stress=yield_stress
        )
        target = 0.02 * (model.top_level - model.base_level)
        result = pushover_solver.run_pushover(
            gravity_vector,
            LateralLoadPattern(example.example_lateral_pattern(model), "segitiga"),
            PushoverSettings(target_displacement=target, max_steps=300, initial_step=0.0005),
        )
    except (AnalysisError, SolverUnavailableError) as exc:
        print(f"\n[pushover] dilewati: {exc}", file=sys.stderr)
        return 0

    metrics = capacity_metrics(result.points)
    report = format_pushover_report(model, result, metrics, yield_stress_mpa=yield_stress / 1e6)
    (out_dir / "laporan_pushover.txt").write_text(report, encoding="utf-8")
    _write_capacity_curve_csv(out_dir / "kurva_kapasitas.csv", result)

    print()
    print("-" * 74)
    print("RINGKASAN PUSHOVER")
    print("-" * 74)
    print(f"Alasan berhenti : {result.termination.value}")
    print(f"Titik kurva     : {len(result.points)}")
    if metrics is not None:
        print(f"Kekuatan maks   : {metrics.max_base_shear / 1000.0:.2f} kN")
        print(f"Kekakuan awal   : {metrics.initial_stiffness / 1e6:.2f} MN/m")
        print(f"Daktilitas mu   : {metrics.ductility:.2f}")
        if metrics.is_brittle:
            print("Peringatan      : respons cenderung GETAS (mu < 2)")
    return 0


def _run_column_loss_cases(
    example: Any,
    model: Any,
    gravity_vector: dict[int, tuple[float, float, float]],
    out_dir: Path,
    *,
    dlf: float,
) -> None:
    """Jalankan semua skenario kolom hilang dan tulis laporan/CSV.

    Args:
        example: Modul contoh (menyediakan penampang & kapasitas momen).
        model: Model bangunan.
        gravity_vector: Beban gravitasi.
        out_dir: Direktori keluaran.
        dlf: Faktor pembebanan dinamis.
    """
    section = example.example_section()
    yield_moment = example.SECTION_YIELD_MOMENT_NM
    yield_stress = equivalent_yield_stress_from_moment(section, yield_moment)
    config = ColumnLossConfig(dynamic_load_factor=dlf)
    scenarios = generate_column_loss_scenarios(model, config=config)
    if not scenarios:
        print("\n[kolom hilang] dilewati: tidak ada kolom lantai dasar.")
        return

    results = []
    try:
        for scenario in scenarios:
            results.append(
                run_progressive_collapse(
                    model,
                    gravity_vector,
                    scenario,
                    yield_stress=yield_stress,
                )
            )
    except (AnalysisError, SolverUnavailableError) as exc:
        print(f"\n[kolom hilang] dilewati: {exc}", file=sys.stderr)
        return

    write_collapse_summary_csv(out_dir / "keruntuhan_ringkasan.csv", results)
    write_collapse_iterations_csv(out_dir / "keruntuhan_iterasi.csv", results)
    write_collapse_demands_csv(out_dir / "keruntuhan_demand.csv", results)
    report = format_collapse_report(model, results, yield_stress_mpa=yield_stress / 1e6)
    (out_dir / "laporan_keruntuhan.txt").write_text(report, encoding="utf-8")

    print()
    print("-" * 74)
    print("RINGKASAN KERUNTUHAN PROGRESIF (SKENARIO KOLOM HILANG)")
    print("-" * 74)
    print(f"DLF             : {dlf:.2f} (statik, bukan dinamis)")
    for result in results:
        print(
            f"{result.scenario.name:44s} -> {result.status.value:20s} "
            f"(gagal tambahan: {len(result.additional_failed_tags)})"
        )
    print("Laporan lengkap : laporan_keruntuhan.txt")


def main(argv: list[str] | None = None) -> int:
    """Entry point CLI."""
    parser = argparse.ArgumentParser(
        prog="structcollapse",
        description=(
            "StructCollapse AI - analisis rangka 2D: gravitasi, gempa statik "
            "ekuivalen, pushover, dan skenario kolom hilang. "
            "ALAT BANTU ANALISIS AWAL."
        ),
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=Path("results"),
        help="Direktori keluaran CSV dan laporan (default: results)",
    )
    parser.add_argument(
        "--dlf",
        type=float,
        default=2.0,
        help=(
            "Faktor pembebanan dinamis untuk skenario kolom hilang "
            "(default: 2.0; PERLU VERIFIKASI terhadap GSA/UFC)"
        ),
    )
    args = parser.parse_args(argv)
    if args.dlf < 1.0:
        parser.error("--dlf harus >= 1.0")

    try:
        return run_phase1(args.out, dlf=args.dlf)
    except SolverUnavailableError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    except AnalysisError as exc:
        print(f"ERROR ANALISIS: {exc}", file=sys.stderr)
        return 3


if __name__ == "__main__":
    raise SystemExit(main())
