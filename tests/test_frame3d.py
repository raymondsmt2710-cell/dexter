import pytest

from structcollapse.core.geometry import FrameElement
from structcollapse.core.geometry3d import Node3D
from structcollapse.core.material import ElasticMaterial, RectangularSection
from structcollapse.model.frame3d import Frame3DModel, Model3DValidationError


def _model() -> Frame3DModel:
    return Frame3DModel(
        nodes=[Node3D(1, 0, 0, 0), Node3D(2, 0, 3, 0)],
        elements=[FrameElement(1, 1, 2, "column")],
        material=ElasticMaterial("baja", 200e9, 0.3, 7850.0),
        section=RectangularSection(0.3, 0.5),
        supports={1: (True, True, True, True, True, True)},
        name="Uji 3D",
        story_height=3.0,
    )


def test_model_valid_dan_ringkasan() -> None:
    model = _model()
    assert model.get_node(2).y == pytest.approx(3.0)
    assert model.element_length(1) == pytest.approx(3.0)
    assert model.summary()["jumlah_node"] == 2
    assert model.summary()["jumlah_kolom"] == 1


def test_tumpuan_harus_enam_nilai() -> None:
    with pytest.raises(Model3DValidationError, match="6 nilai"):
        Frame3DModel(
            nodes=[Node3D(1, 0, 0, 0), Node3D(2, 0, 3, 0)],
            elements=[FrameElement(1, 1, 2, "column")],
            material=ElasticMaterial("baja", 200e9, 0.3, 7850.0),
            section=RectangularSection(0.3, 0.5),
            supports={1: (True, True, True)},
        )


def test_tumpuan_harus_boolean() -> None:
    with pytest.raises(Model3DValidationError, match="boolean"):
        Frame3DModel(
            nodes=[Node3D(1, 0, 0, 0), Node3D(2, 0, 3, 0)],
            elements=[FrameElement(1, 1, 2, "column")],
            material=ElasticMaterial("baja", 200e9, 0.3, 7850.0),
            section=RectangularSection(0.3, 0.5),
            supports={1: (1, 1, 1, 1, 1, 1)},
        )


def test_node_berbeda_di_bawah_toleransi_ditolak() -> None:
    with pytest.raises(Model3DValidationError, match="koordinat yang sama"):
        Frame3DModel(
            nodes=[Node3D(1, 0, 0, 0), Node3D(2, 1e-10, 0, 0)],
            elements=[FrameElement(1, 1, 2, "column")],
            material=ElasticMaterial("baja", 200e9, 0.3, 7850.0),
            section=RectangularSection(0.3, 0.5),
            supports={1: (True, True, True, True, True, True)},
        )


def test_node_berbeda_di_atas_toleransi_diterima() -> None:
    model = Frame3DModel(
        nodes=[Node3D(1, 0, 0, 0), Node3D(2, 1e-8, 0, 0)],
        elements=[FrameElement(1, 1, 2, "column")],
        material=ElasticMaterial("baja", 200e9, 0.3, 7850.0),
        section=RectangularSection(0.3, 0.5),
        supports={1: (True, True, True, True, True, True)},
    )
    assert model.get_node(2).x == pytest.approx(1e-8)


def test_node_duplikat_ditolak() -> None:
    with pytest.raises(Model3DValidationError, match="koordinat yang sama"):
        Frame3DModel(
            nodes=[Node3D(1, 0, 0, 0), Node3D(2, 0, 0, 0)],
            elements=[FrameElement(1, 1, 2, "column")],
            material=ElasticMaterial("baja", 200e9, 0.3, 7850.0),
            section=RectangularSection(0.3, 0.5),
            supports={1: (True, True, True, True, True, True)},
        )


def test_node_yatim_ditolak() -> None:
    with pytest.raises(Model3DValidationError, match="tidak terhubung"):
        Frame3DModel(
            nodes=[Node3D(1, 0, 0, 0), Node3D(2, 0, 3, 0), Node3D(3, 5, 0, 0)],
            elements=[FrameElement(1, 1, 2, "column")],
            material=ElasticMaterial("baja", 200e9, 0.3, 7850.0),
            section=RectangularSection(0.3, 0.5),
            supports={1: (True, True, True, True, True, True)},
        )


def test_tumpuan_arah_z_wajib_ada() -> None:
    with pytest.raises(Model3DValidationError, match="UZ"):
        Frame3DModel(
            nodes=[Node3D(1, 0, 0, 0), Node3D(2, 0, 3, 0)],
            elements=[FrameElement(1, 1, 2, "column")],
            material=ElasticMaterial("baja", 200e9, 0.3, 7850.0),
            section=RectangularSection(0.3, 0.5),
            supports={1: (True, True, False, True, True, True)},
        )
