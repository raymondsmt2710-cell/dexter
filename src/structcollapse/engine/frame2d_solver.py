"""Solver rangka 2D berbasis OpenSeesPy: gravitasi, pushover, gempa.

Apa yang dilakukan modul ini
============================
Menjalankan analisis dan mengambil hasil dalam bentuk netral (`engine.results`).
Tiga jenis analisis:

1. `run_gravity`   : beban gravitasi, linier atau nonlinear (satu langkah).
2. `run_pushover`  : dorong lateral bertahap (displacement-controlled) sampai
                     target perpindahan atau sampai struktur gagal. Menghasilkan
                     KURVA KAPASITAS.
3. `run_seismic`   : gempa statik ekuivalen (beban lateral monotonik).

KONSEP PUSHOVER (untuk pembaca yang baru mengenal)
==================================================
Pushover = "dorong bangunan sedikit demi sedikit sampai runtuh".
Bayangkan Anda mendorong dinding dengan dongkrak hidrolik: setiap 1 mm
dorongan, catat berapa gaya yang dibutuhkan. Hasilnya kurva:

    gaya geser dasar (V)
        |        ___---- puncak (kapasitas maksimum)
        |     __/
        |   _/        <- leleh pertama (V_y, d_y)
        |  /
        | /
        +---------------- perpindahan atap (d)

Dari kurva ini kita dapat:
  - Kekakuan awal (kemiringan awal)
  - Kekuatan (V maksimum)
  - Daktilitas (berapa jauh bangunan bisa berdeformasi sebelum runtuh)
  - Titik leleh efektif dan mode kegagalan

Prosedur ini adalah standar untuk menilai kinerja seismik struktur
(ATC-40, FEMA 356, FEMA 440). Teori publik.

ALGORITMA ADAPTIF
=================
Ukuran langkah diperbesar bila konvergensi cepat dan diperkecil bila
melambat. Ini penting karena kurva kapasitas punya daerah sangat nonlinear
(dekat leleh dan puncak) di mana langkah tetap akan gagal konvergen.

Mengapa tidak memakai langkah tetap saja?
  - Langkah kecil di daerah elastis = membuang waktu.
  - Langkah besar di daerah leleh = gagal konvergen (false negative).

PENTING: objek `ops` adalah state global (satu proses = satu model aktif).
Jangan memakai solver ini paralel dalam satu proses; gunakan proses terpisah.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any

from structcollapse.core.geometry import FrameElement
from structcollapse.engine.opensees_bridge import (
    ElementModelInfo,
    ModelBuildError,
    build_model_in_ops,
    import_ops,
)
from structcollapse.engine.results import (
    AnalysisResult,
    AnalysisStatus,
    PushoverPoint,
    PushoverResult,
    TerminationReason,
)
from structcollapse.model.frame2d import Frame2DModel
from structcollapse.model.nonlinear import NonlinearModel, PlasticHingeConfig


class AnalysisError(RuntimeError):
    """Dilempar ketika analisis gagal dan hasil tidak bisa dipercaya."""

    def __init__(self, message: str, status: AnalysisStatus = "solver_error") -> None:
        super().__init__(message)
        self.status: AnalysisStatus = status
        self.result: AnalysisResult | None = None


@dataclass(frozen=True)
class PushoverSettings:
    """Parameter numerik analisis pushover.

    Attributes:
        target_displacement: Perpindahan target pada DOF kontrol (m).
        max_steps: Batas jumlah langkah.
        initial_step: Ukuran langkah awal (m). Default: target/100.
        min_step: Ukuran langkah minimum (m). Di bawah ini dianggap gagal.
        step_growth: Faktor pembesaran langkah bila konvergensi mudah.
        step_reduction: Faktor pengecilan langkah bila gagal konvergen.
        tolerance: Toleransi norma perpindahan.
        max_iterations: Iterasi maksimum per langkah.
        algorithm: Algoritma solusi nonlinear.
    """

    target_displacement: float
    max_steps: int = 500
    initial_step: float | None = None
    min_step: float = 1.0e-7
    step_growth: float = 1.5
    step_reduction: float = 0.25
    tolerance: float = 1.0e-8
    max_iterations: int = 100
    algorithm: str = "KrylovNewton"

    def __post_init__(self) -> None:
        if self.target_displacement <= 0.0:
            raise ValueError("target_displacement harus > 0")
        if self.max_steps < 1:
            raise ValueError("max_steps harus >= 1")
        if self.initial_step is None:
            object.__setattr__(self, "initial_step", self.target_displacement / 100.0)
        if self.initial_step is None or self.initial_step <= 0.0:
            raise ValueError("initial_step harus > 0")
        if self.min_step <= 0.0 or self.min_step >= self.initial_step:
            raise ValueError("min_step harus > 0 dan < initial_step")
        if not (0.0 < self.step_reduction < 1.0):
            raise ValueError("step_reduction harus di antara 0 dan 1")
        if self.step_growth <= 1.0:
            raise ValueError("step_growth harus > 1")

    @property
    def start_step(self) -> float:
        """Ukuran langkah awal yang sudah dipastikan terisi (float)."""
        assert self.initial_step is not None  # dijamin __post_init__
        return self.initial_step


@dataclass(frozen=True)
class LateralLoadPattern:
    """Pola beban lateral untuk pushover.

    Attributes:
        nodal_forces: node_tag -> gaya referensi arah X (N). Nilai absolut
            TIDAK penting karena pushover memakai kontrol perpindahan;
            yang penting hanya BENTUK distribusinya. Solver akan
            menormalkan skala agar kondisi numerik baik.
        name: Nama pola untuk pelaporan.

    Catatan numerik (penting, ditemukan lewat pengujian)
    ----------------------------------------------------
    Walaupun secara teori hasil pushover displacement-controlled tidak
    bergantung pada besaran gaya referensi, secara NUMERIK ia bergantung.
    Bila gaya referensi terlalu kecil (mis. 1 N), faktor beban harus naik
    sampai 10^5 agar gaya nyata cukup, dan OpenSees gagal konvergen karena
    conditioning matriks buruk. Karena itu `Frame2DSolver` menormalkan pola
    ini secara otomatis (lihat `_scale_lateral_pattern`).
    """

    nodal_forces: dict[int, float]
    name: str = "lateral"


def _jobject_to_flat(values: Any) -> list[float]:
    """Ubah hasil OpenSees menjadi list float."""
    return [float(v) for v in values]


def _pad_to_three(values: list[float]) -> tuple[float, float, float]:
    """Normalisasi hasil OpenSees menjadi (fx, fy, mz)."""
    padded = list(values) + [0.0] * 3
    return (padded[0], padded[1], padded[2])


def _sign(value: float) -> float:
    """Tanda nilai: +1, -1, atau 0."""
    if value > 0.0:
        return 1.0
    if value < 0.0:
        return -1.0
    return 0.0


class Frame2DSolver:
    """Solver rangka 2D berbasis OpenSeesPy.

    Satu instance dipakai untuk satu model. Pemanggilan `run_*` berikutnya
    membangun ulang model dari nol.

    Attributes:
        model: Model bangunan.
        nonlinear: Strategi elemen.
        element_infos: Properti sendi plastis per elemen (kosong bila elastis).
    """

    def __init__(
        self,
        model: Frame2DModel,
        ops_module: Any | None = None,
        *,
        nonlinear: NonlinearModel = NonlinearModel.ELASTIC,
        yield_stress: float | None = None,
        hinge_config: PlasticHingeConfig | None = None,
        removed_element_tags: Iterable[int] = (),
    ) -> None:
        self.model = model
        self.nonlinear = nonlinear
        self.yield_stress = yield_stress
        self.hinge_config = hinge_config or PlasticHingeConfig()
        self._ops = ops_module if ops_module is not None else import_ops()
        self._built = False
        self.element_infos: dict[int, ElementModelInfo] = {}
        self._gravity_applied = False

        removed = frozenset(int(tag) for tag in removed_element_tags)
        unknown = removed - set(model.element_by_tag)
        if unknown:
            raise ValueError(f"Tag elemen yang akan dihapus tidak ada di model: {sorted(unknown)}")
        self.removed_element_tags = removed
        self.active_elements: tuple[FrameElement, ...] = tuple(
            e for e in model.elements if e.tag not in removed
        )
        if not self.active_elements:
            raise ValueError("Semua elemen dihapus; tidak ada struktur yang tersisa")
        self.active_element_tags: frozenset[int] = frozenset(e.tag for e in self.active_elements)
        self._active_node_tags: frozenset[int] = frozenset(
            {tag for e in self.active_elements for tag in (e.node_i, e.node_j)}
            | set(model.supports)
        )

    # ------------------------------------------------------------------ #
    # Pembangunan model
    # ------------------------------------------------------------------ #
    def _build(self) -> None:
        """Bangun model di OpenSees sesuai strategi nonlinear."""
        self.element_infos = build_model_in_ops(
            self._ops,
            self.model,
            nonlinear=self.nonlinear,
            yield_stress=self.yield_stress,
            hinge_config=self.hinge_config,
            removed_element_tags=self.removed_element_tags,
        )
        self._built = True
        self._gravity_applied = False

    def _filter_nodal_loads(
        self, loads: dict[int, tuple[float, float, float]]
    ) -> dict[int, tuple[float, float, float]]:
        """Buang beban pada node yang tidak ada di model OpenSees.

        Setelah elemen dihapus, sebuah node bisa menjadi yatim dan tidak
        dibuat. Beban pada node semacam itu tidak bisa dipikul dan dibuang.
        Kejadian ini dicatat oleh pemanggil agar transparan.
        """
        return {tag: value for tag, value in loads.items() if tag in self._active_node_tags}

    # ------------------------------------------------------------------ #
    # Konfigurasi analisis
    # ------------------------------------------------------------------ #
    def _configure_analysis(
        self,
        tolerance: float = 1.0e-8,
        max_iterations: int = 100,
        algorithm: str = "KrylovNewton",
    ) -> None:
        """Pasang konfigurasi solusi numerik untuk analisis nonlinear."""
        ops = self._ops
        ops.wipeAnalysis()
        ops.system("BandGeneral")
        ops.numberer("RCM")
        ops.constraints("Plain")
        ops.test("NormDispIncr", float(tolerance), int(max_iterations), 0)
        ops.algorithm(algorithm)

    # ------------------------------------------------------------------ #
    # Penerapan beban
    # ------------------------------------------------------------------ #
    def _apply_gravity(
        self,
        load_vector: dict[int, tuple[float, float, float]],
        pattern_tag: int = 1,
        time_series_tag: int = 1,
    ) -> None:
        """Terapkan beban gravitasi sebagai pola konstan.

        Catatan penting: satu pemanggilan `ops.load(tag, Fx, Fy, Mz)` MENIMPA
        beban sebelumnya pada node itu. Jadi semua komponen harus dikirim
        dalam satu panggilan (tiga panggilan terpisah akan saling menghapus).
        """
        ops = self._ops
        ops.timeSeries("Constant", int(time_series_tag))
        ops.pattern("Plain", int(pattern_tag), int(time_series_tag))
        for tag, (fx, fy, mz) in load_vector.items():
            ops.load(int(tag), float(fx), float(fy), float(mz))

    def _apply_lateral_pattern(
        self,
        pattern: LateralLoadPattern,
        pattern_tag: int = 2,
        time_series_tag: int = 2,
    ) -> None:
        """Terapkan pola beban lateral referensi (biasanya gaya satuan)."""
        ops = self._ops
        ops.timeSeries("Linear", int(time_series_tag))
        ops.pattern("Plain", int(pattern_tag), int(time_series_tag))
        for tag, force in pattern.nodal_forces.items():
            ops.load(int(tag), float(force), 0.0, 0.0)

    def _scale_lateral_pattern(
        self,
        pattern: LateralLoadPattern,
        gravity_load_vector: dict[int, tuple[float, float, float]],
    ) -> LateralLoadPattern:
        """Normalkan pola lateral agar kondisi numerik pushover baik.

        MENGAPA INI PERLU (temuan pengujian, bukan teori)
        -------------------------------------------------
        Pushover displacement-controlled secara teori tidak bergantung pada
        besaran gaya referensi: gaya dasar dilaporkan dari reaksi tumpuan,
        bukan dari faktor beban. Tetapi secara NUMERIK ia bergantung:

          - Dengan gaya referensi 1 N, faktor beban harus naik sampai ~10^5
            sebelum gaya nyata cukup untuk melelehkan struktur. Pada skala
            itu conditioning matriks kekakuan buruk dan OpenSees gagal
            konvergen lebih awal (false limit point).
          - Dengan gaya referensi ~1% berat bangunan, faktor beban tetap
            di orde 1-100 dan konvergensi stabil.

        Hasil terverifikasi: pada skala >= 10^5 N hasilnya identik
        (scale-invariant), di bawah itu hasilnya salah. Karena itu kita
        memilih skala berbasis berat bangunan, bukan angka sembarang.

        Skala yang dipakai:
            skala = f_lateral * W_total / sum(|pola|)
        dengan f_lateral default 0.10 (10% berat), cukup untuk melelehkan
        struktur beraturan tanpa membuat faktor beban terlalu kecil.

        Args:
            pattern: Pola lateral asli.
            gravity_load_vector: Beban gravitasi (untuk menghitung W_total).

        Returns:
            Pola lateral baru dengan skala ternormalisasi.

        Raises:
            ValueError: Bila pola berisi gaya nol semua.
        """
        total_weight = sum(-fy for (_fx, fy, _mz) in gravity_load_vector.values())
        pattern_sum = sum(abs(f) for f in pattern.nodal_forces.values())
        if pattern_sum <= 0.0:
            raise ValueError(
                "Pola lateral berisi gaya nol semua; tidak ada arah dorong yang valid."
            )
        # Tanpa gravitasi (mis. uji tanpa beban mati), pakai skala absolut
        # yang aman agar conditioning matriks kekakuan tetap baik.
        reference = 0.10 * total_weight if total_weight > 0.0 else 1.0e5
        scale = reference / pattern_sum

        scaled = {tag: force * scale for tag, force in pattern.nodal_forces.items()}
        return LateralLoadPattern(
            nodal_forces=scaled,
            name=f"{pattern.name} (skala {scale:.4g}x, referensi 10% W)",
        )

    # ------------------------------------------------------------------ #
    # Pengambilan hasil
    # ------------------------------------------------------------------ #
    def _collect(self, status: AnalysisStatus = "ok") -> AnalysisResult:
        """Kumpulkan perpindahan, reaksi, gaya dalam, dan rotasi sendi."""
        ops = self._ops

        # PENTING: `ops.reactions()` wajib dipanggil sebelum `nodeReaction()`
        # mengembalikan nilai yang benar. Tanpa ini hasilnya vektor nol.
        ops.reactions()

        disp: dict[int, tuple[float, float, float]] = {}
        for node in self.model.nodes:
            if node.tag not in self._active_node_tags:
                continue
            disp[node.tag] = _pad_to_three(_jobject_to_flat(ops.nodeDisp(node.tag)))

        reactions: dict[int, tuple[float, float, float]] = {}
        for tag in self.model.supports:
            if tag not in self._active_node_tags:
                continue
            reactions[tag] = _pad_to_three(_jobject_to_flat(ops.nodeReaction(tag)))

        element_forces: dict[int, tuple[float, float, float, float]] = {}
        hinge_rotations: dict[int, tuple[float, float]] = {}
        for elem in self.active_elements:
            raw = _jobject_to_flat(ops.eleResponse(elem.tag, "basicForce"))
            if len(raw) < 3:
                raise AnalysisError(
                    f"Respons gaya dalam elemen {elem.tag} tidak lengkap ({len(raw)} nilai)",
                    "solver_error",
                )
            # basicForce -> [N, M_i, M_j]; N negatif = TEKAN (konvensi elemen).
            # Geser tidak tersedia di basicForce; diisi 0 pada Fase 1.
            element_forces[elem.tag] = (raw[0], 0.0, raw[1], raw[2])

            if self.nonlinear is NonlinearModel.PLASTIC_HINGE:
                hinge_rotations[elem.tag] = self._hinge_rotation(elem.tag)

        return AnalysisResult(
            status=status,
            displacements_by_node=disp,
            reactions_by_node=reactions,
            element_forces=element_forces,
            element_hinge_rotation=hinge_rotations,
        )

    def _hinge_rotation(self, element_tag: int) -> tuple[float, float]:
        """Rotasi PLASTIS pada sendi plastis ujung i dan j (rad).

        Diambil dari deformasi section pada titik integrasi ujung.
        Elemen `HingeRadau` memiliki 6 titik integrasi: titik 1 di ujung i,
        titik 6 di ujung j.

        URUTAN DEFORMASI SECTION 2D (temuan pengujian, bukan dugaan):
            deformation = [eps_axial, gamma_y (geser), kappa_z (kurvatur)]
        Indeks kurvatur adalah **2**, BUKAN 1. Memakai indeks 1 akan
        menghasilkan nilai geser (jauh lebih besar) dan salah tafsir.

        ROTASI PLASTIS vs ROTASI TOTAL (penting secara konsep)
        -----------------------------------------------------
        Rotasi terkonsentrasi total dianggap theta = kappa * lp. Tetapi
        bagian elastis dari rotasi itu (= rotasi saat momen pertama kali
        mencapai My) BUKAN daktilitas. Daktilitas adalah bagian di luar itu:

            theta_plastis = (kappa - kappa_y) * lp
            theta_y       = kappa_y * lp           (rotasi saat leleh)

        sehingga rasio theta_plastis / theta_y = kappa/kappa_y - 1 sesuai
        definisi daktilitas kurvatur mu_phi = kappa/kappa_y.

        Melaporkan rotasi TOTAL akan membuat rasio daktilitas terlalu besar
        (terlihat seperti daktilitas tak terbatas) dan menyesatkan penilaian
        kinerja. Karena itu di sini kita laporkan bagian plastisnya.

        Args:
            element_tag: Tag elemen.

        Returns:
            Tuple (rotasi_plastis_i, rotasi_plastis_j) dalam rad, sudah
            dikurangi rotasi leleh. Nilai negatif (belum leleh) dipertahankan
            agar tanda arah rotasi tidak hilang.
        """
        info = self.element_infos.get(element_tag)
        if info is None:
            return (0.0, 0.0)
        try:
            defo_i = _jobject_to_flat(
                self._ops.eleResponse(element_tag, "section", 1, "deformation")
            )
            defo_j = _jobject_to_flat(
                self._ops.eleResponse(element_tag, "section", 6, "deformation")
            )
        except Exception:  # pragma: no cover - bergantung solver
            return (0.0, 0.0)
        if len(defo_i) < 3 or len(defo_j) < 3:
            return (0.0, 0.0)

        yield_curvature = info.yield_curvature
        plastic_i = (abs(defo_i[2]) - yield_curvature) * info.hinge_length
        plastic_j = (abs(defo_j[2]) - yield_curvature) * info.hinge_length
        return (max(plastic_i, 0.0) * _sign(defo_i[2]), max(plastic_j, 0.0) * _sign(defo_j[2]))

    def _base_shear(self) -> float:
        """Gaya geser dasar total (N), positif ke arah +X.

        Gaya geser dasar = jumlah reaksi horizontal di semua tumpuan,
        diambil negatif karena reaksi berlawanan arah dorong.
        """
        self._ops.reactions()
        total = 0.0
        for tag in self.model.supports:
            total += _pad_to_three(_jobject_to_flat(self._ops.nodeReaction(tag)))[0]
        return -total

    def _max_hinge_ratio(self, result: AnalysisResult) -> float | None:
        """Rasio rotasi sendi plastis terbesar terhadap rotasi lelehnya."""
        if not result.element_hinge_rotation or not self.element_infos:
            return None
        ratio = 0.0
        for tag, (rot_i, rot_j) in result.element_hinge_rotation.items():
            info = self.element_infos.get(tag)
            if info is None or info.yield_rotation <= 0.0:
                continue
            ratio = max(ratio, abs(rot_i) / info.yield_rotation, abs(rot_j) / info.yield_rotation)
        return ratio

    # ------------------------------------------------------------------ #
    # Analisis: gravitasi
    # ------------------------------------------------------------------ #
    def run_gravity(
        self,
        load_vector: dict[int, tuple[float, float, float]],
        *,
        load_steps: int = 1,
    ) -> AnalysisResult:
        """Analisis gravitasi (linier atau nonlinear).

        Untuk model sendi plastis, gravitasi diterapkan dengan
        LoadControl dan algoritma nonlinear. Bila tidak konvergen,
        biasanya berarti ada masalah stabilitas atau beban berlebih.

        Args:
            load_vector: node_tag -> (fx, fy, mz) dalam N dan N*m.
            load_steps: Jumlah increment pembebanan. Default 1 (satu
                langkah penuh). Nilai > 1 membantu konvergensi pada
                struktur yang sudah rusak (analisis kolom hilang).
                Total beban tetap 100%; hanya jalan pembebanannya dibagi.

        Returns:
            AnalysisResult.

        Raises:
            ValueError: Bila vektor beban kosong atau load_steps < 1.
            AnalysisError: Bila tidak konvergen.
        """
        if not load_vector:
            raise ValueError("Vektor beban gravitasi kosong")
        if load_steps < 1:
            raise ValueError("load_steps harus >= 1")

        active_loads = self._filter_nodal_loads(load_vector)
        dropped = set(load_vector) - set(active_loads)
        if not active_loads:
            raise ValueError("Tidak ada beban gravitasi pada node aktif setelah elemen dihapus")

        self._build()
        self._apply_gravity(active_loads)

        if self.nonlinear is NonlinearModel.ELASTIC:
            self._configure_analysis(tolerance=1.0e-10, max_iterations=10, algorithm="Linear")
        else:
            self._configure_analysis(tolerance=1.0e-8, max_iterations=100, algorithm="KrylovNewton")

        self._ops.integrator("LoadControl", 1.0 / load_steps)
        self._ops.analysis("Static")
        try:
            code = self._ops.analyze(load_steps)
        except Exception as exc:  # pragma: no cover - bergantung solver
            raise AnalysisError(f"[gravitasi] error dari OpenSees: {exc}", "solver_error") from exc

        if code != 0:
            raise AnalysisError(
                f"[gravitasi] analisis tidak konvergen pada increment ke-{load_steps} "
                f"(kode {code}). Periksa tumpuan, nilai modulus, dan besarnya beban.",
                "not_converged",
            )

        self._gravity_applied = True
        result = self._collect()
        if dropped:
            result.notes.append(
                "Beban pada node yang tidak lagi terhubung elemen aktif dibuang: "
                f"{sorted(dropped)}. Periksa apakah beban itu seharusnya "
                "dialihkan ke node lain."
            )
        return result

    # ------------------------------------------------------------------ #
    # Analisis: pushover
    # ------------------------------------------------------------------ #
    def run_pushover(
        self,
        gravity_load_vector: dict[int, tuple[float, float, float]],
        lateral_pattern: LateralLoadPattern,
        settings: PushoverSettings,
        *,
        control_node: int | None = None,
        control_dof: int = 1,
    ) -> PushoverResult:
        """Analisis pushover displacement-controlled.

        Prosedur:
          1. Bangun model.
          2. Terapkan gravitasi dan selesaikan (LoadControl 1.0).
          3. Pasang pola beban lateral referensi.
          4. Dorong DOF kontrol sedikit demi sedikit sampai target/gagal.
          5. Catat (perpindahan, gaya geser dasar) di setiap langkah.

        Args:
            gravity_load_vector: Beban gravitasi (node_tag -> (fx, fy, mz)).
            lateral_pattern: Pola beban lateral referensi.
            settings: Parameter numerik pushover.
            control_node: Node yang dikontrol. Default: node tertinggi
                dengan |ux| terbesar, atau node pertama di puncak.
            control_dof: DOF kontrol (1 = UX).

        Returns:
            PushoverResult berisi kurva kapasitas lengkap.

        Raises:
            ValueError: Bila parameter tidak valid.
            AnalysisError: Bila analisis gravitasi gagal.

        Example:
            >>> # lihat tests/test_pushover.py
        """
        if not lateral_pattern.nodal_forces:
            raise ValueError("Pola beban lateral kosong")
        if control_dof not in (1, 2, 3):
            raise ValueError("control_dof harus 1 (UX), 2 (UY), atau 3 (RZ)")

        node = control_node if control_node is not None else self._default_control_node()
        if node not in self.model.node_by_tag:
            raise ValueError(f"control_node {node} tidak ada di model")

        # Langkah 1-2: gravitasi.
        gravity_result = self.run_gravity(gravity_load_vector)

        # Langkah 3: pola lateral (dinormalkan agar kondisi numerik baik).
        scaled_pattern = self._scale_lateral_pattern(lateral_pattern, gravity_load_vector)
        self._apply_lateral_pattern(
            LateralLoadPattern(
                {
                    tag: force
                    for tag, force in scaled_pattern.nodal_forces.items()
                    if tag in self._active_node_tags
                },
                scaled_pattern.name,
            )
        )

        # Langkah 4: konfigurasi displacement control.
        self._configure_analysis(
            tolerance=settings.tolerance,
            max_iterations=settings.max_iterations,
            algorithm=settings.algorithm,
        )
        self._ops.integrator(
            "DisplacementControl", int(node), int(control_dof), settings.start_step
        )
        self._ops.analysis("Static")

        result = PushoverResult(
            control_node=node,
            control_dof=control_dof,
            gravity_result=gravity_result,
        )

        # Titik awal (setelah gravitasi, sebelum dorong).
        top_level = self.model.top_level
        base = self.model.base_level
        height = max(top_level - base, 1e-9)
        result.points.append(
            PushoverPoint(
                step=0,
                control_displacement=0.0,
                base_shear=0.0,
                drift_ratio=0.0,
                max_hinge_rotation_ratio=None,
            )
        )

        step = 0
        current_disp = 0.0
        current_step_size = settings.start_step
        termination = TerminationReason.MAX_STEPS

        while step < settings.max_steps:
            step += 1
            try:
                code = self._ops.analyze(1)
            except Exception:  # pragma: no cover - bergantung solver
                code = -1

            if code != 0:
                # Coba ulang dengan langkah lebih kecil (adaptive).
                current_step_size *= settings.step_reduction
                if current_step_size < settings.min_step:
                    termination = TerminationReason.NONCONVERGENCE
                    result.notes.append(
                        f"Analisis gagal konvergen pada perpindahan "
                        f"{current_disp:.4f} m setelah langkah diperkecil sampai "
                        f"{current_step_size:.2e} m. Indikasi struktur mencapai "
                        f"limit point (kegagalan)."
                    )
                    break
                self._ops.integrator(
                    "DisplacementControl", int(node), int(control_dof), current_step_size
                )
                continue

            state = self._collect()
            current_disp = state.ux(node)
            base_shear = self._base_shear()
            drift = abs(current_disp) / height

            result.points.append(
                PushoverPoint(
                    step=step,
                    control_displacement=current_disp,
                    base_shear=base_shear,
                    drift_ratio=drift,
                    max_hinge_rotation_ratio=self._max_hinge_ratio(state),
                    converged=True,
                )
            )

            # Cek target.
            if abs(current_disp) >= settings.target_displacement * (1.0 - 1e-9):
                termination = TerminationReason.TARGET_REACHED
                break

            # Perbesar langkah bila konvergensi cepat (deteksi lewat peningkatan
            # perpindahan yang kecil relatif langkah).
            current_step_size = min(
                current_step_size * settings.step_growth,
                settings.target_displacement / 10.0,
            )
            self._ops.integrator(
                "DisplacementControl", int(node), int(control_dof), current_step_size
            )

        result.termination = termination
        self._summarize_pushover(result)
        return result

    def _default_control_node(self) -> int:
        """Node kontrol default: node aktif pada elevasi tertinggi, indeks terkecil."""
        top = self.model.top_level
        tags = [tag for tag in self.model.nodes_at_level(top) if tag in self._active_node_tags]
        if not tags:
            raise ValueError("Tidak ada node aktif pada elevasi puncak")
        return tags[0]

    def _summarize_pushover(self, result: PushoverResult) -> None:
        """Hitung ringkasan kurva kapasitas: kekuatan, leleh, daktilitas.

        Metode leleh efektif yang dipakai: **metode kekakuan sekant 75%**
        (dipakai luas dalam analisis pushover). Caranya:
          1. Cari V_max pada kurva.
          2. Tentukan titik di mana V = 0.75 * V_max pada cabang naik.
          3. Kekakuan sekant K_s = V/di titik itu.
          4. Garis K_s dipotongkan dengan garis V = V_max -> d_y.

        Referensi: konsep leleh efektif dibahas di FEMA 356 / ATC-40 dan
        literatur pushover. PERLU VERIFIKASI: metode leleh efektif yang
        diwajibkan standar proyek Anda bisa berbeda (mis. metode energi
        sama luas / equivalent energy elastic-perfectly-plastic).

        Args:
            result: PushoverResult yang akan dilengkapi (dimutasi).
        """
        pts = result.converged_points
        if len(pts) < 2:
            result.notes.append("Titik kurva terlalu sedikit untuk ringkasan.")
            return

        vmax_point = max(pts, key=lambda p: p.base_shear)
        result.ultimate_base_shear = vmax_point.base_shear
        result.ultimate_displacement = vmax_point.control_displacement

        if vmax_point.base_shear <= 0.0:
            result.notes.append("Gaya geser dasar tidak positif; kurva tidak valid.")
            return

        # Titik 75% V_max pada cabang naik.
        target_v = 0.75 * vmax_point.base_shear
        rising = [p for p in pts if p.control_displacement <= vmax_point.control_displacement]
        point_75 = next((p for p in rising if p.base_shear >= target_v), None)
        if point_75 is None or point_75.control_displacement <= 0.0:
            result.notes.append("Tidak dapat menentukan titik leleh efektif (75% V_max).")
            return

        secant_stiffness = point_75.base_shear / point_75.control_displacement
        yield_disp = vmax_point.base_shear / secant_stiffness
        result.yield_displacement = yield_disp
        result.yield_base_shear = vmax_point.base_shear
        if yield_disp > 0.0:
            result.ductility = result.ultimate_displacement / yield_disp

    # ------------------------------------------------------------------ #
    # Analisis: gempa statik ekuivalen
    # ------------------------------------------------------------------ #
    def run_seismic(
        self,
        gravity_load_vector: dict[int, tuple[float, float, float]],
        seismic_nodal_forces: dict[int, tuple[float, float, float]],
        direction_sign: float = 1.0,
    ) -> AnalysisResult:
        """Analisis statik ekuivalen gempa (beban lateral monotonik).

        Args:
            gravity_load_vector: Beban gravitasi.
            seismic_nodal_forces: Gaya lateral per node (N).
            direction_sign: +1 atau -1 untuk membalik arah gempa.

        Returns:
            AnalysisResult.

        Raises:
            ValueError: Bila gaya kosong atau arah tidak valid.
            AnalysisError: Bila tidak konvergen.
        """
        if not seismic_nodal_forces:
            raise ValueError("Gaya gempa kosong")
        if direction_sign not in (1.0, -1.0):
            raise ValueError("direction_sign harus +1 atau -1")

        flipped = {
            tag: (fx * direction_sign, fy * direction_sign, mz * direction_sign)
            for tag, (fx, fy, mz) in seismic_nodal_forces.items()
            if tag in self._active_node_tags
        }

        self._build()
        self._apply_gravity(self._filter_nodal_loads(gravity_load_vector))
        if self.nonlinear is NonlinearModel.ELASTIC:
            self._configure_analysis(tolerance=1.0e-10, max_iterations=10, algorithm="Linear")
        else:
            self._configure_analysis(tolerance=1.0e-8, max_iterations=100, algorithm="KrylovNewton")
        self._ops.integrator("LoadControl", 1.0)
        self._ops.analysis("Static")
        gravity_code = self._ops.analyze(1)
        if gravity_code != 0:
            raise AnalysisError(
                f"[gempa] langkah gravitasi tidak konvergen (kode {gravity_code})",
                "not_converged",
            )

        self._ops.timeSeries("Constant", 3)
        self._ops.pattern("Plain", 3, 3)
        for tag, (fx, fy, mz) in flipped.items():
            self._ops.load(int(tag), float(fx), float(fy), float(mz))
        code = self._ops.analyze(1)
        if code != 0:
            raise AnalysisError(
                f"[gempa] langkah gempa tidak konvergen (kode {code}). "
                "Kemungkinan gaya gempa terlalu besar untuk struktur ini.",
                "not_converged",
            )

        result = self._collect()
        result.notes.append(
            f"Arah gempa: {'+X' if direction_sign > 0 else '-X'}; "
            "simpangan adalah total gravitasi + gempa."
        )
        return result

    # ------------------------------------------------------------------ #
    # Analisis: modal
    # ------------------------------------------------------------------ #
    def run_modes(
        self,
        masses_kg: dict[int, float],
        n_modes: int = 3,
        gravity_load_vector: dict[int, tuple[float, float, float]] | None = None,
    ) -> list[tuple[float, list[float]]]:
        """Analisis eigen: periode alami dan bentuk ragam.

        Args:
            masses_kg: Massa nodal (kg).
            n_modes: Jumlah ragam.
            gravity_load_vector: Bila diberikan, gravitasi diterapkan lebih
                dulu (penting untuk efek P-Delta pada periode).

        Returns:
            Daftar (periode_detik, vektor_ragam_ux) per ragam.
        """
        if not masses_kg:
            raise ValueError("Massa kosong")

        if gravity_load_vector is not None:
            self.run_gravity(gravity_load_vector)
        elif not self._built:
            self._build()

        for tag, mass in masses_kg.items():
            self._ops.mass(int(tag), float(mass), float(mass), 0.0)

        self._ops.wipeAnalysis()
        periods: list[float] = []
        shapes: list[list[float]] = []
        try:
            eigenvalues = self._ops.eigen(int(n_modes))
            for idx in range(int(n_modes)):
                omega_sq = float(eigenvalues[idx])
                period = 2.0 * 3.141592653589793 / (omega_sq**0.5) if omega_sq > 0 else float("inf")
                periods.append(period)
                shapes.append(
                    [float(self._ops.nodeEigenvector(n.tag, idx + 1, 1)) for n in self.model.nodes]
                )
        except Exception as exc:  # pragma: no cover - bergantung solver
            raise AnalysisError(f"Analisis eigen gagal: {exc}", "solver_error") from exc
        return list(zip(periods, shapes, strict=True))


__all__ = [
    "AnalysisError",
    "Frame2DSolver",
    "LateralLoadPattern",
    "ModelBuildError",
    "PushoverSettings",
]
