"""Rute API asisten berbasis aturan dan guardrail draf teks.

Tidak ada panggilan ke penyedia LLM eksternal. Asisten menjawab secara
deterministik dengan sitasi; guardrail memeriksa draf (mis. usulan LLM) sebelum
ditampilkan.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field

from structcollapse.api.ratelimit import periksa_batas
from structcollapse.assistant.rules import periksa_draf_llm, tanya_asisten

router = APIRouter(prefix="/api/asisten", tags=["asisten"])


class _StrictModel(BaseModel):
    """Model dasar yang menolak field tak dikenal."""

    model_config = ConfigDict(extra="forbid")


class TanyaIn(_StrictModel):
    """Pertanyaan pengguna untuk asisten berbasis aturan."""

    pertanyaan: str = Field(min_length=1, max_length=500)


class SitasiOut(_StrictModel):
    """Satu rujukan jawaban asisten."""

    id: str
    jenis: str
    judul: str
    catatan: str


class TanyaOut(_StrictModel):
    """Jawaban deterministik beserta sitasi dan batasan."""

    topik: str
    jawaban: str
    sitasi: list[SitasiOut]
    batasan: str
    perkiraan_awal: bool = True
    label: str = "perkiraan awal"


class GuardrailIn(_StrictModel):
    """Draf teks yang akan diperiksa dan konteks angka yang boleh dikutip."""

    teks: str = Field(max_length=8000)
    konteks: dict[str, Any] | None = None


class TemuanGuardrailOut(_StrictModel):
    """Satu pelanggaran guardrail."""

    kode: str
    pesan: str


class GuardrailOut(_StrictModel):
    """Hasil pemeriksaan draf."""

    aman: bool
    temuan: list[TemuanGuardrailOut]
    catatan: str


@router.post("/tanya", response_model=TanyaOut)
def post_tanya(payload: TanyaIn, request: Request) -> TanyaOut:
    """Jawab pertanyaan dengan aturan deterministik dan sitasi."""
    periksa_batas(request, "asisten", 60, 60.0)
    try:
        jawaban = tanya_asisten(payload.pertanyaan)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return TanyaOut(
        topik=jawaban.topik,
        jawaban=jawaban.jawaban,
        sitasi=[
            SitasiOut(
                id=item.id,
                jenis=item.jenis,
                judul=item.judul,
                catatan=item.catatan,
            )
            for item in jawaban.sitasi
        ],
        batasan=jawaban.batasan,
    )


@router.post("/guardrail", response_model=GuardrailOut)
def post_guardrail(payload: GuardrailIn, request: Request) -> GuardrailOut:
    """Periksa draf teks terhadap aturan angka, pondasi, sitasi, dan disclaimer."""
    periksa_batas(request, "asisten", 60, 60.0)
    try:
        hasil = periksa_draf_llm(payload.teks, payload.konteks)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return GuardrailOut(
        aman=hasil.aman,
        temuan=[TemuanGuardrailOut(kode=item.kode, pesan=item.pesan) for item in hasil.temuan],
        catatan=hasil.catatan,
    )


__all__ = ["router"]
