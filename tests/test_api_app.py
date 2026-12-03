"""Tes endpoint FastAPI GUI."""

import pytest
from fastapi.testclient import TestClient

from structcollapse.api.app import app
from structcollapse.engine.opensees_bridge import is_solver_available

client = TestClient(app)
requires_solver = pytest.mark.skipif(not is_solver_available(), reason="OpenSeesPy tidak terpasang")


def test_health() -> None:
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_demo() -> None:
    response = client.get("/api/demo")
    assert response.status_code == 200
    assert response.json()["config"]["n_bays_x"] == 2


@requires_solver
def test_analyze() -> None:
    response = client.post("/api/analyze", json=client.get("/api/demo").json())
    assert response.status_code == 200
    body = response.json()
    assert body["summary"]["total_fx"] == pytest.approx(-15_000.0, rel=1e-6)
    assert body["disclaimer"]


def test_input_tidak_valid_422() -> None:
    payload = client.get("/api/demo").json()
    payload["config"]["n_bays_x"] = 0
    assert client.post("/api/analyze", json=payload).status_code == 422


def test_solver_tidak_ada_503(monkeypatch: pytest.MonkeyPatch) -> None:
    import structcollapse.api.app as api_app

    monkeypatch.setattr(api_app, "is_solver_available", lambda: False)
    response = client.post("/api/analyze", json=client.get("/api/demo").json())
    assert response.status_code == 503
