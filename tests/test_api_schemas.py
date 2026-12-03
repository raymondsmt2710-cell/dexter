"""Tes skema request/response API GUI."""

from typing import Any

import pytest
from pydantic import ValidationError

from structcollapse.api.schemas import AnalyzeRequest, demo_request


def _payload_with(path: tuple[str, ...], value: object) -> dict[str, Any]:
    payload: dict[str, Any] = demo_request().model_dump()
    target: dict[str, Any] = payload
    for key in path[:-1]:
        target = target[key]
    target[path[-1]] = value
    return payload


def test_demo_request_nilai_contoh() -> None:
    req = demo_request()
    assert req.config.n_bays_x == 2
    assert req.config.n_stories == 2
    assert req.section.width == 0.30
    assert req.loads.lateral_top == 15_000.0


def test_input_tidak_valid_ditolak() -> None:
    req = demo_request().model_dump()
    req["config"]["n_bays_x"] = 0
    with pytest.raises(ValidationError):
        AnalyzeRequest.model_validate(req)


@pytest.mark.parametrize(
    ("path", "value"),
    [
        (("config", "n_bays_x"), 0),
        (("config", "n_bays_z"), 11),
        (("config", "n_stories"), 0),
        (("config", "bay_width_x"), 0.0),
        (("config", "bay_width_z"), 0.0),
        (("config", "story_height"), 0.0),
        (("config", "support_type"), "roller"),
        (("material", "elastic_modulus"), 0.0),
        (("material", "poisson_ratio"), -1.0),
        (("material", "poisson_ratio"), 0.5),
        (("material", "density"), 0.0),
        (("section", "width"), 0.0),
        (("section", "depth"), 0.0),
        (("loads", "gravity_per_floor_node"), -1.0),
        (("loads", "lateral_top"), -1.0),
        (("loads", "lateral_direction"), "Y"),
    ],
)
def test_batas_input_ditolak(path: tuple[str, ...], value: object) -> None:
    with pytest.raises(ValidationError):
        AnalyzeRequest.model_validate(_payload_with(path, value))


def test_input_pinned_arah_z_diterima() -> None:
    payload = _payload_with(("config", "support_type"), "pinned")
    payload["loads"]["lateral_direction"] = "Z"
    req = AnalyzeRequest.model_validate(payload)
    assert req.config.support_type == "pinned"
    assert req.loads.lateral_direction == "Z"


def test_field_tak_dikenal_ditolak() -> None:
    payload = demo_request().model_dump()
    payload["config"]["n_bays_y"] = 99
    with pytest.raises(ValidationError):
        AnalyzeRequest.model_validate(payload)
