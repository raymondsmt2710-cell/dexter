"""Aplikasi FastAPI Dexter: analisis elastis linier 3D dan fitur perencanaan awal.

Mencakup analisis struktur, panduan, proyek tersimpan (SQLite), autentikasi
sesi cookie, kalkulator material, RAB, dan ekspor laporan. Semua hasil adalah
perkiraan awal untuk edukasi, bukan pengganti pengesahan insinyur sipil.
"""

from __future__ import annotations

import os
import secrets
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from starlette.middleware.sessions import SessionMiddleware

from structcollapse import __version__
from structcollapse.api.assistant import router as assistant_router
from structcollapse.api.auth import router as auth_router
from structcollapse.api.dexter import router as dexter_router
from structcollapse.api.expansion import router as expansion_router
from structcollapse.api.harga import router as harga_router
from structcollapse.api.jobs import JobQueue
from structcollapse.api.jobs import router as jobs_router
from structcollapse.api.kawasan import router as kawasan_router
from structcollapse.api.lab import router as lab_router
from structcollapse.api.ratelimit import buat_batas_laju, periksa_batas
from structcollapse.api.schemas import AnalysisOut, AnalyzeRequest, HealthOut, demo_request
from structcollapse.api.service import analyze_request
from structcollapse.api.studikasus import router as studikasus_router
from structcollapse.api.workspace import router as workspace_router
from structcollapse.engine.frame3d_solver import Frame3DAnalysisError
from structcollapse.engine.opensees_bridge import is_solver_available
from structcollapse.model.frame3d import Model3DValidationError
from structcollapse.storage.db import init_db, make_engine

_WEB_DIST = Path(__file__).resolve().parents[3] / "web" / "dist"
_DEFAULT_DB = Path(__file__).resolve().parents[3] / "data" / "dexter.db"


def _pasang_keamanan(app: FastAPI) -> None:
    """Pasang header keamanan dan format galat validasi yang aman."""

    @app.middleware("http")
    async def _security_headers(
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "no-referrer")
        response.headers.setdefault(
            "Permissions-Policy", "camera=(), microphone=(), geolocation=()"
        )
        response.headers.setdefault("Cross-Origin-Opener-Policy", "same-origin")
        return response

    @app.exception_handler(RequestValidationError)
    async def _validation_error_handler(
        _request: object,
        exc: RequestValidationError,
    ) -> JSONResponse:
        # Jangan sertakan nilai input mentah di errors: input bisa berisi
        # NaN/Infinity yang bukan JSON valid dan membuat respons gagal disusun.
        errors = [
            {
                "loc": [str(part) for part in err.get("loc", ())],
                "msg": str(err.get("msg", "nilai tidak valid")),
                "type": str(err.get("type", "value_error")),
            }
            for err in exc.errors()
        ]
        return JSONResponse(
            status_code=422,
            content={
                "detail": "Input tidak valid. Periksa angka dan pilihan Anda.",
                "errors": jsonable_encoder(errors),
            },
        )


def _pasang_spa(app: FastAPI, dist: Path) -> None:
    """Sajikan frontend hasil build dengan fallback rute React."""
    if not dist.is_dir():
        return
    index_html = dist / "index.html"

    @app.get("/{full_path:path}")
    def _spa_fallback(full_path: str) -> FileResponse:
        """Sajikan aset statis bila ada, selain itu ``index.html`` (SPA)."""
        candidate = (dist / full_path).resolve()
        try:
            candidate.relative_to(dist.resolve())
        except ValueError:
            return FileResponse(index_html)
        if full_path and candidate.is_file():
            return FileResponse(candidate)
        return FileResponse(index_html)


def create_app(
    web_dist: Path | None = None,
    db_url: str | None = None,
    secret_key: str | None = None,
) -> FastAPI:
    """Buat instance FastAPI beserta seluruh route dan static serving.

    Args:
        web_dist: Folder build frontend. ``None`` memakai ``web/dist`` bawaan;
            path yang tidak ada berarti UI tidak dipasang.
        db_url: URL database SQLAlchemy. ``None`` membaca env
            ``DEXTER_DATABASE_URL``; bila tidak ada memakai ``data/dexter.db``
            (folder ``data/`` sudah di-gitignore).
        secret_key: Kunci penanda tangan cookie sesi. ``None`` membaca env
            ``DEXTER_SECRET_KEY``; bila tidak ada dipakai kunci acak per proses
            (hanya untuk pengembangan — sesi hilang saat server restart).

    Returns:
        Aplikasi FastAPI siap dijalankan oleh uvicorn atau TestClient.
    """
    dist = _WEB_DIST if web_dist is None else web_dist

    @asynccontextmanager
    async def _lifespan(application: FastAPI) -> AsyncIterator[None]:
        """Hentikan antrean pekerjaan dan engine saat aplikasi ditutup."""
        yield
        antrean = getattr(application.state, "job_queue", None)
        if isinstance(antrean, JobQueue):
            antrean.shutdown()
        engine = getattr(application.state, "engine", None)
        if engine is not None:
            engine.dispose()

    app = FastAPI(
        title="Dexter API",
        version=__version__,
        description=(
            "Alat bantu analisis awal. Hasil TIDAK menggantikan analisis oleh "
            "insinyur sipil struktural bersertifikat."
        ),
        lifespan=_lifespan,
    )

    if db_url is None:
        db_url = os.environ.get("DEXTER_DATABASE_URL") or None
    if db_url is None:
        _DEFAULT_DB.parent.mkdir(parents=True, exist_ok=True)
        db_url = f"sqlite:///{_DEFAULT_DB.as_posix()}"
    app.state.engine = make_engine(db_url)
    init_db(app.state.engine)
    app.state.rate_limiter = buat_batas_laju()
    app.state.job_queue = JobQueue()

    kunci_sesi = secret_key or os.environ.get("DEXTER_SECRET_KEY") or secrets.token_urlsafe(32)
    cookie_secure = os.environ.get("DEXTER_COOKIE_SECURE", "").strip().lower() in {
        "1",
        "true",
        "yes",
        "on",
    }
    app.add_middleware(
        SessionMiddleware,
        secret_key=kunci_sesi,
        same_site="lax",
        https_only=cookie_secure,
        max_age=14 * 24 * 60 * 60,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    _pasang_keamanan(app)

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
    def analyze(request: AnalyzeRequest, http_request: Request) -> AnalysisOut:
        """Jalankan analisis elastis linier 3D."""
        periksa_batas(http_request, "analisis", 60, 60.0)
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

    app.include_router(auth_router)
    app.include_router(dexter_router)
    app.include_router(expansion_router)
    app.include_router(studikasus_router)
    app.include_router(workspace_router)
    app.include_router(harga_router)
    app.include_router(kawasan_router)
    app.include_router(lab_router)
    app.include_router(assistant_router)
    app.include_router(jobs_router)

    _pasang_spa(app, dist)
    return app


app = create_app()

__all__ = ["app", "create_app"]
