"""Rute API akun Dexter: daftar, masuk, keluar, dan pengguna saat ini.

Sesi disimpan di cookie bertanda tangan (``SessionMiddleware`` Starlette).
Kata sandi di-hash dengan bcrypt; hash tidak pernah dikirim ke klien.
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, ConfigDict
from sqlalchemy.exc import IntegrityError

from structcollapse.api.ratelimit import periksa_batas
from structcollapse.auth.security import (
    hash_password,
    normalisasi_email,
    validasi_kata_sandi,
    validasi_nama,
    verify_password,
)
from structcollapse.storage.db import (
    UserRecord,
    create_user,
    get_user_by_email,
    get_user_by_id,
)

router = APIRouter(prefix="/api/auth", tags=["auth"])


class _StrictModel(BaseModel):
    """Model dasar yang menolak field tak dikenal."""

    model_config = ConfigDict(extra="forbid")


class RegisterIn(_StrictModel):
    """Permintaan pendaftaran akun baru."""

    email: str
    nama: str
    password: str


class LoginIn(_StrictModel):
    """Permintaan masuk akun."""

    email: str
    password: str


class UserOut(_StrictModel):
    """Data pengguna yang aman dikirim ke klien (tanpa hash kata sandi)."""

    id: int
    email: str
    nama: str
    peran: str


class OkOut(_StrictModel):
    """Respons operasi sederhana."""

    ok: bool


class MeOut(_StrictModel):
    """Pengguna yang sedang masuk; ``None`` bila belum masuk."""

    user: UserOut | None


def current_user_id(request: Request) -> int | None:
    """Ambil id pengguna dari sesi; ``None`` bila belum masuk."""
    raw = request.session.get("user_id")
    return raw if isinstance(raw, int) else None


def current_user(request: Request) -> UserRecord | None:
    """Ambil data pengguna yang sedang masuk; ``None`` bila belum masuk."""
    user_id = current_user_id(request)
    if user_id is None:
        return None
    return get_user_by_id(request.app.state.engine, user_id)


def _user_out(user: UserRecord) -> UserOut:
    """Konversi ``UserRecord`` ke model respons."""
    return UserOut(id=user.id, email=user.email, nama=user.nama, peran=user.peran)


@router.post("/daftar", response_model=UserOut, status_code=201)
def daftar(payload: RegisterIn, request: Request) -> UserOut:
    """Daftarkan akun baru dan langsung membuat sesi masuk."""
    periksa_batas(request, "daftar", 20, 300.0)
    try:
        email = normalisasi_email(payload.email)
        nama = validasi_nama(payload.nama)
        password = validasi_kata_sandi(payload.password)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    engine = request.app.state.engine
    if get_user_by_email(engine, email) is not None:
        raise HTTPException(status_code=409, detail="email sudah terdaftar.")

    try:
        user_id = create_user(
            engine,
            email=email,
            nama=nama,
            password_hash=hash_password(password),
        )
    except IntegrityError as exc:
        # Balapan dua pendaftaran dengan email sama bisa lolos cek di atas.
        raise HTTPException(status_code=409, detail="email sudah terdaftar.") from exc
    user = get_user_by_id(engine, user_id)
    if user is None:  # pragma: no cover - baru saja dibuat
        raise HTTPException(status_code=500, detail="akun gagal dibuat.")
    request.session["user_id"] = user.id
    return _user_out(user)


@router.post("/masuk", response_model=UserOut)
def masuk(payload: LoginIn, request: Request) -> UserOut:
    """Masuk dengan email dan kata sandi; 401 bila salah."""
    periksa_batas(request, "masuk", 30, 300.0)
    try:
        email = normalisasi_email(payload.email)
    except ValueError as exc:
        raise HTTPException(status_code=401, detail="email atau kata sandi salah.") from exc

    engine = request.app.state.engine
    user = get_user_by_email(engine, email)
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="email atau kata sandi salah.")
    request.session["user_id"] = user.id
    return _user_out(user)


@router.post("/keluar", response_model=OkOut)
def keluar(request: Request) -> OkOut:
    """Keluar: hapus sesi pada cookie."""
    request.session.clear()
    return OkOut(ok=True)


@router.get("/saya", response_model=MeOut)
def saya(request: Request) -> MeOut:
    """Kembalikan pengguna yang sedang masuk, atau ``None``."""
    user = current_user(request)
    return MeOut(user=None if user is None else _user_out(user))


__all__ = ["current_user", "current_user_id", "router"]
