import pytest

from structcollapse.core.material import ElasticMaterial, RectangularSection
from structcollapse.model.generator3d import (
    Frame3DGeneratorConfig,
    column_tags_per_story,
    generate_frame3d,
)


def _config(**kwargs: object) -> Frame3DGeneratorConfig:
    values = {
        "n_bays_x": 1,
        "n_bays_z": 1,
        "n_stories": 1,
        "bay_width_x": 6.0,
        "bay_width_z": 5.0,
        "story_height": 3.5,
    }
    values.update(kwargs)
    return Frame3DGeneratorConfig(**values)  # type: ignore[arg-type]


def test_jumlah_node_dan_elemen() -> None:
    model = generate_frame3d(
        _config(), ElasticMaterial("baja", 200e9, 0.3, 7850.0), RectangularSection(0.3, 0.5)
    )
    assert len(model.nodes) == 8
    assert len(model.elements) == 12
    assert len(model.column_tags()) == 4
    assert len(model.beam_tags()) == 8


def test_tumpuan_fixed_dan_pinned() -> None:
    material = ElasticMaterial("baja", 200e9, 0.3, 7850.0)
    section = RectangularSection(0.3, 0.5)
    fixed = generate_frame3d(_config(support_type="fixed"), material, section)
    pinned = generate_frame3d(_config(support_type="pinned"), material, section)
    assert fixed.supports[1] == (True, True, True, True, True, True)
    assert pinned.supports[1] == (True, True, True, False, False, False)


def test_penomoran_deterministik() -> None:
    material = ElasticMaterial("baja", 200e9, 0.3, 7850.0)
    section = RectangularSection(0.3, 0.5)
    a = generate_frame3d(_config(n_bays_x=2, n_bays_z=1, n_stories=2), material, section)
    b = generate_frame3d(_config(n_bays_x=2, n_bays_z=1, n_stories=2), material, section)
    assert [n.tag for n in a.nodes] == [n.tag for n in b.nodes]
    assert [e.tag for e in a.elements] == [e.tag for e in b.elements]


def test_kolom_per_lantai() -> None:
    model = generate_frame3d(
        _config(), ElasticMaterial("baja", 200e9, 0.3, 7850.0), RectangularSection(0.3, 0.5)
    )
    assert column_tags_per_story(model) == {0: [1, 2, 3, 4]}


@pytest.mark.parametrize(
    "kwargs",
    [
        {"n_bays_x": 0},
        {"n_bays_z": 0},
        {"n_stories": 0},
        {"n_stories": 11},
        {"bay_width_x": 0.0},
        {"bay_width_z": -1.0},
        {"story_height": 0.0},
        {"support_type": "spring"},
    ],
)
def test_konfigurasi_tidak_valid(kwargs: dict[str, object]) -> None:
    with pytest.raises(ValueError):
        _config(**kwargs)
