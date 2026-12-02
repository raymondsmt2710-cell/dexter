"""Mesin simulasi: membungkus OpenSeesPy menjadi kelas yang bersih.

Pemakaian dasar:

    from structcollapse.engine.frame2d_solver import Frame2DSolver

    solver = Frame2DSolver(model)
    res_grav = solver.run_gravity(load_vector_n)
    res_seis = solver.run_seismic(seismic_nodal_forces)

Pemisahan tanggung jawab:
  - `opensees_bridge`: menerjemahkan model Python -> perintah OpenSees.
  - `frame2d_solver` : menjalankan analisis dan mengambil hasil.
  - `analysis.*`     : memproses hasil jadi drift, gaya dalam, dsb.

PENTING: objek `ops` adalah state global di OpenSees (satu proses = satu
model aktif). Karena itu setiap run memanggil `ops.wipe()` di awal. Jangan
memakai solver ini secara paralel dalam satu proses tanpa proses terpisah.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

from structcollapse.engine.opensees_bridge import build_model_in_ops, import_ops
from structcollapse.model.frame2d import Frame2DModel

AnalysisStatus = Literal["ok", "not_converged", "solver_error"]


class AnalysisError(RuntimeError):
    """Dilempar ketika analisis gagal dan hasil tidak bisa dipercaya."""

    def __init__(self, message: str, status: AnalysisStatus = "solver_error") -> None:
        super().__init__(message)
        self.status: AnalysisStatus = status
        self.result: AnalysisResult | None = None


@dataclass
class AnalysisResult:
    """Hasil satu analisis dalam bentuk yang netral terhadap solver.

    Attributes:
        status: "ok" bila analisis konvergen.
        displacements_by_node: node_tag -> (ux, uy, rz) dalam m dan rad.
        reactions_by_node: node_tag -> (rx, ry, mz) dalam N dan N*m,
            hanya node bertumpu.
        element_forces: elemen_tag -> (N, geser, M_i, M_j) di mana N adalah
            gaya aksial (positif = TARIK, negatif = TEKAN) dari respons
            `basicForce` OpenSees, dan M_i, M_j adalah momen ujung pada sistem
            basic elemen. Gaya geser diisi 0.0 pada Fase 1 karena `basicForce`
            tidak menyimpannya; lihat catatan di `_collect`.
        notes: Catatan tambahan (mis. pesan konvergensi).
    """

    status: AnalysisStatus
    displacements_by_node: dict[int, tuple[float, float, float]] = field(default_factory=dict)
    reactions_by_node: dict[int, tuple[float, float, float]] = field(default_factory=dict)
    element_forces: dict[int, tuple[float, float, float, float]] = field(default_factory=dict)
    notes: list[str] = field(default_factory=list)

    def ux(self, node_tag: int) -> float:
        """Perpindahan horizontal node (m)."""
        return self.displacements_by_node[node_tag][0]

    def uy(self, node_tag: int) -> float:
        """Perpindahan vertikal node (m)."""
        return self.displacements_by_node[node_tag][1]

    def rz(self, node_tag: int) -> float:
        """Rotasi node (rad)."""
        return self.displacements_by_node[node_tag][2]


def _jobject_to_flat(values: Any) -> list[float]:
    """Ubah hasil OpenSees (list atau numpy array) menjadi list float."""
    return [float(v) for v in values]


def _pad_to_three(values: list[float]) -> tuple[float, float, float]:
    """Normalisasi hasil OpenSees menjadi (fx, fy, mz).

    OpenSees mengembalikan jumlah komponen sesuai DOF model. Untuk model 2D
    dengan ndf=3 ia mengembalikan 3 nilai, tetapi ada situasi (mis. reaksi
    pada tahap sebelum beban terpasang, atau model ndf=2) di mana hasilnya
    lebih pendek. Fungsi ini menjaga kode pemanggil tetap aman.

    Args:
        values: Hasil `nodeDisp` atau `nodeReaction`.

    Returns:
        Tuple 3 nilai; komponen yang tidak ada diisi 0.0.
    """
    padded = list(values) + [0.0] * 3
    return (padded[0], padded[1], padded[2])


class Frame2DSolver:
    """Solver rangka 2D berbasis OpenSeesPy.

    Satu instance dipakai untuk satu model. Pemanggilan `run_*` berikutnya
    akan membangun ulang model dari nol.
    """

    def __init__(self, model: Frame2DModel, ops_module: Any | None = None) -> None:
        self.model = model
        self._ops = ops_module if ops_module is not None else import_ops()
        self._built = False

    # ------------------------------------------------------------------ #
    # Setup analisis
    # ------------------------------------------------------------------ #
    def _build(self) -> None:
        build_model_in_ops(self._ops, self.model)
        self._built = True

    def _apply_gravity(self, load_vector: dict[int, tuple[float, float, float]]) -> None:
        """Terapkan beban gravitasi sebagai `load` konstan (bukan time series).

        Catatan: satu pemanggilan `ops.load(nodetag, Fx, Fy, Mz)` menimpa
        beban sebelumnya pada node itu, jadi semua komponen dikirim sekaligus
        dalam satu panggilan (tiga panggilan terpisah akan saling menghapus).
        """
        ops = self._ops
        ops.timeSeries("Constant", 1)
        ops.pattern("Plain", 1, 1)
        for tag, (fx, fy, mz) in load_vector.items():
            ops.load(int(tag), float(fx), float(fy), float(mz))

    def _apply_nodal_forces(
        self,
        nodal_forces: dict[int, tuple[float, float, float]],
        pattern_tag: int = 2,
        time_series_tag: int = 2,
    ) -> None:
        """Terapkan beban nodal tambahan (mis. gempa) sebagai pola terpisah."""
        ops = self._ops
        ops.timeSeries("Constant", int(time_series_tag))
        ops.pattern("Plain", int(pattern_tag), int(time_series_tag))
        for tag, (fx, fy, mz) in nodal_forces.items():
            ops.load(int(tag), float(fx), float(fy), float(mz))

    def _run_static_step(self, label: str) -> None:
        """Jalankan satu langkah statik dengan uji konvergensi.

        Algoritma Newton dengan konvergensi berbasis energi dan norma
        perpindahan. Model elastis linier seharusnya konvergen dalam satu
        iterasi; kegagalan hampir selalu berarti model tidak stabil
        (mis. kurang tumpuan) atau material modulus nol.

        Args:
            label: Nama langkah untuk pesan error.

        Raises:
            AnalysisError: Bila analisis tidak konvergen.
        """
        ops = self._ops
        try:
            ops.system("BandGeneral")
            ops.numberer("RCM")
            ops.constraints("Plain")
            ops.test("NormDispIncr", 1.0e-10, 10, 0)
            # Model elastis linier: algoritma Linear adalah yang tepat dan
            # selalu konvergen dalam satu langkah (teori solusi langsung
            # K*u = F untuk sistem linier).
            ops.algorithm("Linear")
            ops.integrator("LoadControl", 1.0)
            ops.analysis("Static")
            code = ops.analyze(1)
        except Exception as exc:  # pragma: no cover - bergantung solver
            raise AnalysisError(f"[{label}] error dari OpenSees: {exc}", "solver_error") from exc

        if code != 0:
            raise AnalysisError(
                f"[{label}] analisis tidak konvergen (kode {code}). "
                "Periksa tumpuan, nilai modulus, dan beban nol.",
                "not_converged",
            )

    # ------------------------------------------------------------------ #
    # Pengambilan hasil
    # ------------------------------------------------------------------ #
    def _collect(self, status: AnalysisStatus = "ok") -> AnalysisResult:
        """Kumpulkan perpindahan, reaksi, dan gaya dalam elemen."""
        ops = self._ops

        # PENTING: `ops.reactions()` wajib dipanggil sekali sebelum
        # `nodeReaction()` dapat mengembalikan nilai yang benar. Tanpa ini,
        # OpenSees mengembalikan vektor reaksi nol (jebakan yang mudah
        # membuat pemeriksaan keseimbangan gagal secara keliru).
        ops.reactions()

        disp: dict[int, tuple[float, float, float]] = {}
        for node in self.model.nodes:
            disp[node.tag] = _pad_to_three(_jobject_to_flat(ops.nodeDisp(node.tag)))

        reactions: dict[int, tuple[float, float, float]] = {}
        for tag in self.model.supports:
            reactions[tag] = _pad_to_three(_jobject_to_flat(ops.nodeReaction(tag)))

        element_forces: dict[int, tuple[float, float, float, float]] = {}
        for elem in self.model.elements:
            raw = _jobject_to_flat(ops.eleResponse(elem.tag, "basicForce"))
            if len(raw) < 3:
                raise AnalysisError(
                    f"Respons gaya dalam elemen {elem.tag} tidak lengkap ({len(raw)} nilai)",
                    "solver_error",
                )
            # PENTING - PILIHAN RESPONS (sudah diverifikasi lewat pengujian):
            #   `localForce` -> [N_i, V_i, M_i, N_j, V_j, M_j]
            #       N_i BERNILAI POSITIF untuk gaya TEKAN (konvensi gaya nodal).
            #   `basicForce` -> [N, M_i, M_j] pada sistem "basic" elemen
            #       N BERNILAI NEGATIF untuk gaya TEKAN (konvensi elemen).
            # Kita memakai `basicForce` karena tandanya sesuai kebiasaan
            # literatur desain (tarik positif, tekan negatif). Kalibrasi ini
            # diuji di tests/test_engine_opensees.py::TestSingleColumnAxial.
            #
            # Catatan: `basicForce` tidak memberi gaya geser. Untuk Fase 1
            # gaya geser diset 0.0 dan akan diambil dari `localForce` pada
            # Fase 2 ketika kapasitas geser dibutuhkan.
            element_forces[elem.tag] = (raw[0], 0.0, raw[1], raw[2])
        return AnalysisResult(
            status=status,
            displacements_by_node=disp,
            reactions_by_node=reactions,
            element_forces=element_forces,
        )

    # ------------------------------------------------------------------ #
    # Analisis publik
    # ------------------------------------------------------------------ #
    def run_gravity(
        self,
        load_vector: dict[int, tuple[float, float, float]],
    ) -> AnalysisResult:
        """Analisis gravitasi linear.

        Args:
            load_vector: node_tag -> (fx, fy, mz) dalam N dan N*m.

        Returns:
            AnalysisResult untuk kasus gravitasi.
        """
        if not load_vector:
            raise ValueError("Vektor beban gravitasi kosong")
        try:
            self._build()
            self._apply_gravity(load_vector)
            self._run_static_step("gravitasi")
        except AnalysisError as exc:
            exc.result = AnalysisResult(status=exc.status)
            raise
        return self._collect()

    def run_seismic(
        self,
        gravity_load_vector: dict[int, tuple[float, float, float]],
        seismic_nodal_forces: dict[int, tuple[float, float, float]],
        direction_sign: float = 1.0,
    ) -> AnalysisResult:
        """Analisis statik ekuivalen gempa.

        Cara kerja: beban gravitasi diterapkan lebih dulu (tetap), lalu gaya
        lateral gempa ditambahkan. Simpangan yang dilaporkan adalah simpangan
        TOTAL (gravitasi + gempa). Untuk simpangan antar lantai, efek gravitasi
        saling menghapus karena struktur beraturan; Fase 2+ bisa memperhalus
        ini dengan dua langkah terpisah.

        Args:
            gravity_load_vector: Beban gravitasi.
            seismic_nodal_forces: Gaya lateral per node (N).
            direction_sign: +1 atau -1 untuk membalik arah gempa. Standar
                biasanya mensyaratkan gempa ditinjau dua arah berlawanan.

        Returns:
            AnalysisResult.
        """
        if not seismic_nodal_forces:
            raise ValueError("Gaya gempa kosong")
        if direction_sign not in (1.0, -1.0):
            raise ValueError("direction_sign harus +1 atau -1")

        flipped = {
            tag: (fx * direction_sign, fy * direction_sign, mz * direction_sign)
            for tag, (fx, fy, mz) in seismic_nodal_forces.items()
        }

        self._build()
        self._apply_gravity(gravity_load_vector)
        self._apply_nodal_forces(flipped)
        self._run_static_step("gempa statik ekuivalen")
        result = self._collect()
        result.notes.append(
            f"Arah gempa: {'+X' if direction_sign > 0 else '-X'}; "
            "simpangan adalah total gravitasi + gempa."
        )
        return result

    def run_modes(self, n_modes: int = 3) -> list[tuple[float, list[float]]]:
        """Analisis eigen untuk periode alami dan ragam goyangan.

        Massa harus sudah terpasang (lihat `_apply_masses`). Fungsi ini
        berguna untuk membandingkan periode aproksimasi Ta dengan periode
        aktual model, supaya pengguna tahu bila Ta terlalu jauh meleset.

        Args:
            n_modes: Jumlah ragam yang dicari.

        Returns:
            Daftar (periode_detik, partisipasi_massa_arah_X) per ragam.
            PERLU VERIFIKASI: verifikasi selera partisipasi massa modal
            (biasanya 90%) terhadap SNI 1726.
        """
        ops = self._ops
        if not self._built:
            raise AnalysisError("Model belum dibangun; jalankan run_gravity dulu", "solver_error")
        ops.wipeAnalysis()
        periods: list[float] = []
        shapes: list[list[float]] = []
        try:
            eigen = ops.eigen(n_modes)
            for idx in range(n_modes):
                omega = float(eigen[idx])
                period = 2.0 * 3.141592653589793 / (omega**0.5) if omega > 0 else float("inf")
                periods.append(period)
                shapes.append(
                    [float(ops.nodeEigenvector(n.tag, idx + 1, 1)) for n in self.model.nodes]
                )
        except Exception as exc:  # pragma: no cover
            raise AnalysisError(f"Analisis eigen gagal: {exc}", "solver_error") from exc
        return list(zip(periods, shapes, strict=True))

    def _apply_masses(self, masses_kg: dict[int, float]) -> None:
        """Pasang massa nodal (kg) untuk analisis eigen.

        Massa translasi UX dan UY diisi, rotasi dibiarkan nol. Pada model
        plane-frame 2D dengan diaphragm kaku, massa horizontal adalah yang
        menentukan ragam goyangan.
        """
        for tag, mass in masses_kg.items():
            self._ops.mass(int(tag), float(mass), float(mass), 0.0)
