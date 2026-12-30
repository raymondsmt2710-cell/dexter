"""Antrean pekerjaan analisis berbasis ThreadPoolExecutor dan endpoint polling.

Antrean ini nyata di dalam proses: status berubah dari ``queued`` ke
``running`` lalu ``done``/``error`` sesuai pekerjaan yang benar-benar berjalan.
Tidak ada persentase palsu. Antrean tidak bertahan setelah server dimulai
ulang dan tidak dibagi antar-worker; deployment multi-worker memerlukan
penyimpanan bersama yang belum disertakan.
"""

from __future__ import annotations

import threading
import uuid
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, replace
from datetime import datetime, timezone
from typing import Any, Literal

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, ConfigDict

from structcollapse.api.ratelimit import periksa_batas
from structcollapse.api.schemas import AnalysisOut, AnalyzeRequest
from structcollapse.api.service import analyze_request
from structcollapse.engine.opensees_bridge import is_solver_available

router = APIRouter(prefix="/api/pekerjaan", tags=["pekerjaan"])

StatusPekerjaan = Literal["queued", "running", "done", "error"]

_CATATAN_ANTREAN = (
    "Antrean berjalan di memori proses ini, tidak bertahan setelah server "
    "dimulai ulang, dan tidak dibagi antar-worker."
)


@dataclass(frozen=True)
class JobRecord:
    """Snapshot satu pekerjaan analisis."""

    id: str
    status: StatusPekerjaan
    fase: str
    hasil: AnalysisOut | None
    error: str | None
    dibuat_pada: datetime
    selesai_pada: datetime | None


class JobQueue:
    """Antrean analisis in-memory yang aman diakses antar-thread."""

    def __init__(
        self,
        *,
        runner: Callable[[AnalyzeRequest], AnalysisOut] = analyze_request,
        max_workers: int = 2,
        max_jobs: int = 200,
    ) -> None:
        self._runner = runner
        self._executor = ThreadPoolExecutor(
            max_workers=max_workers,
            thread_name_prefix="dexter-job",
        )
        self._max_jobs = max_jobs
        self._lock = threading.Lock()
        self._jobs: dict[str, JobRecord] = {}

    def _prune_locked(self) -> None:
        if len(self._jobs) < self._max_jobs:
            return
        selesai = sorted(
            (job for job in self._jobs.values() if job.status in {"done", "error"}),
            key=lambda job: job.dibuat_pada,
        )
        for job in selesai:
            if len(self._jobs) < self._max_jobs:
                break
            self._jobs.pop(job.id, None)

    def submit(self, request: AnalyzeRequest) -> JobRecord:
        """Masukkan pekerjaan ke antrean dan kembalikan status awalnya."""
        sekarang = datetime.now(timezone.utc)  # noqa: UP017 - kompatibilitas 3.10
        job_id = uuid.uuid4().hex
        record = JobRecord(
            id=job_id,
            status="queued",
            fase="Menunggu giliran di antrean",
            hasil=None,
            error=None,
            dibuat_pada=sekarang,
            selesai_pada=None,
        )
        with self._lock:
            self._prune_locked()
            self._jobs[job_id] = record
        self._executor.submit(self._jalankan, job_id, request)
        return record

    def _perbarui(self, job_id: str, **perubahan: Any) -> None:
        with self._lock:
            current = self._jobs.get(job_id)
            if current is None:
                return
            self._jobs[job_id] = replace(current, **perubahan)

    def _jalankan(self, job_id: str, request: AnalyzeRequest) -> None:
        self._perbarui(
            job_id,
            status="running",
            fase="Menjalankan analisis elastis linier 3D",
        )
        try:
            hasil = self._runner(request)
        except Exception as exc:
            pesan = str(exc).strip() or exc.__class__.__name__
            self._perbarui(
                job_id,
                status="error",
                fase="Analisis gagal",
                error=pesan,
                selesai_pada=datetime.now(timezone.utc),  # noqa: UP017
            )
            return
        self._perbarui(
            job_id,
            status="done",
            fase="Analisis selesai",
            hasil=hasil,
            selesai_pada=datetime.now(timezone.utc),  # noqa: UP017
        )

    def get(self, job_id: str) -> JobRecord | None:
        """Ambil snapshot pekerjaan; ``None`` bila id tidak dikenal."""
        with self._lock:
            return self._jobs.get(job_id)

    def shutdown(self) -> None:
        """Hentikan executor tanpa menunggu pekerjaan yang masih panjang."""
        self._executor.shutdown(wait=False, cancel_futures=True)


class JobOut(BaseModel):
    """Status dan hasil satu pekerjaan analisis."""

    model_config = ConfigDict(extra="forbid")

    id: str
    status: StatusPekerjaan
    fase: str
    hasil: AnalysisOut | None = None
    error: str | None = None
    dibuat_pada: datetime
    selesai_pada: datetime | None = None
    catatan: str = _CATATAN_ANTREAN


def _job_out(record: JobRecord) -> JobOut:
    return JobOut(
        id=record.id,
        status=record.status,
        fase=record.fase,
        hasil=record.hasil,
        error=record.error,
        dibuat_pada=record.dibuat_pada,
        selesai_pada=record.selesai_pada,
    )


def _antrean(request: Request) -> JobQueue:
    antrean = getattr(request.app.state, "job_queue", None)
    if not isinstance(antrean, JobQueue):
        raise HTTPException(status_code=503, detail="Antrean pekerjaan belum siap.")
    return antrean


@router.post("/analisis", response_model=JobOut, status_code=202)
def post_pekerjaan_analisis(payload: AnalyzeRequest, request: Request) -> JobOut:
    """Masukkan analisis elastis linier ke antrean dan kembalikan status awal."""
    periksa_batas(request, "analisis", 60, 60.0)
    if not is_solver_available():
        raise HTTPException(
            status_code=503,
            detail=(
                "OpenSeesPy tidak terpasang. Pasang dengan "
                '`pip install -e ".[solver,web]"`, lalu jalankan ulang API.'
            ),
        )
    record = _antrean(request).submit(payload)
    return _job_out(record)


@router.get("/{job_id}", response_model=JobOut)
def get_pekerjaan(job_id: str, request: Request) -> JobOut:
    """Baca status pekerjaan; 404 bila id tidak dikenal."""
    record = _antrean(request).get(job_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Pekerjaan tidak ditemukan.")
    return _job_out(record)


__all__ = ["JobQueue", "JobRecord", "router"]
