"""Aplikasi FastAPI untuk GUI vertical slice StructCollapse AI.

API ini hanya membungkus analisis elastis linier 3D yang sudah divalidasi.
Tidak ada database, antrian, autentikasi, atau prediksi AI pada tahap ini.
"""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from structcollapse import __version__
from structcollapse.api.schemas import AnalysisOut, AnalyzeRequest, HealthOut, demo_request
from structcollapse.api.service import analyze_request
from structcollapse.engine.frame3d_solver import Frame3DAnalysisError
from structcollapse.engine.opensees_bridge import is_solver_available
from structcollapse.model.frame3d import Model3DValidationError

_WEB_DIST = Path(__file__).resolve().parents[3] / "web" / "dist"


def create_app(web_dist: Path | None = None) -> FastAPI:
    """Buat instance FastAPI beserta seluruh route dan static serving.

    Args:
        web_dist: Folder build frontend. ``None`` memakai ``web/dist`` bawaan;
            path yang tidak ada berarti UI tidak dipasang.

    Returns:
        Aplikasi FastAPI siap dijalankan oleh uvicorn atau TestClient.
    """
    dist = _WEB_DIST if web_dist is None else web_dist
    app = FastAPI(
        title="StructCollapse AI API",
        version=__version__,
        description=(
            "Alat bantu analisis awal. Hasil TIDAK menggantikan analisis oleh "
            "insinyur sipil struktural bersertifikat."
        ),
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.exception_handler(RequestValidationError)
    async def _validation_error_handler(
        _request: object,
        exc: RequestValidationError,
    ) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content={
                "detail": "Input tidak valid. Periksa angka dan pilihan Anda.",
                "errors": jsonable_encoder(exc.errors()),
            },
        )

    @app.get("/api/health", response_model=HealthOut)
    def health() -> HealthOut:
        """Status API dan ketersediaan OpenSeesPy."""
        return HealthOut(
            status="ok",
            solver_available=is_solver_available(),
            version=__version__,
        )

    @app.get("/api/demo", response_model=AnalyzeRequest)
    def demo() -> AnalyzeRequest:
        """Model contoh 2x1 bentang, 2 lantai (angka demonstrasi)."""
        return demo_request()

    @app.post("/api/analyze", response_model=AnalysisOut)
    def analyze(request: AnalyzeRequest) -> AnalysisOut:
        """Jalankan analisis elastis linier 3D."""
        if not is_solver_available():
            raise HTTPException(
                status_code=503,
                detail=(
                    "OpenSeesPy tidak terpasang. Pasang dengan "
                    '`pip install -e ".[solver,web]"`, lalu jalankan ulang API.'
                ),
            )
        try:
            return analyze_request(request)
        except (Model3DValidationError, ValueError, Frame3DAnalysisError) as exc:
            raise HTTPException(
                status_code=400,
                detail=f"Model atau beban tidak dapat dianalisis: {exc}",
            ) from exc

    if dist.is_dir():
        app.mount("/", StaticFiles(directory=dist, html=True), name="web")

    return app


app = create_app()

__all__ = ["app", "create_app"]
