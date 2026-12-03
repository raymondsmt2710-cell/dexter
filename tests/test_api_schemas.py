"""Tes skema request/response API GUI."""

import pytest
from pydantic import ValidationError

from structcollapse.api.schemas import AnalyzeRequest, demo_request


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
