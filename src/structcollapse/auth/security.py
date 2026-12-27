"""Validasi input akun dan hash kata sandi memakai bcrypt.

Tidak ada kata sandi atau kunci rahasia yang disimpan di kode. Hash bcrypt
disimpan di database; kata sandi asli tidak pernah disimpan.
"""

from __future__ import annotations

import re

import bcrypt

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def normalisasi_email(email: object) -> str:
    """Rapikan dan validasi format email; lempar ``ValueError`` bila tidak valid."""
    if not isinstance(email, str):
        raise ValueError("email tidak valid.")
    bersih = email.strip().lower()
    if len(bersih) > 254 or not _EMAIL_RE.match(bersih):
        raise ValueError("email tidak valid.")
    return bersih


def validasi_nama(nama: object) -> str:
    """Pastikan nama tidak kosong dan tidak terlalu panjang."""
    if not isinstance(nama, str) or not nama.strip():
        raise ValueError("nama wajib diisi.")
    bersih = nama.strip()
    if len(bersih) > 120:
        raise ValueError("nama terlalu panjang (maksimal 120 karakter).")
    return bersih


def validasi_kata_sandi(password: object) -> str:
    """Pastikan kata sandi minimal 8 karakter dan maksimal 72 byte UTF-8."""
    if not isinstance(password, str) or len(password) < 8:
        raise ValueError("kata sandi minimal 8 karakter.")
    if len(password.encode("utf-8")) > 72:
        raise ValueError("kata sandi maksimal 72 byte.")
    return password


def hash_password(password: str) -> str:
    """Hash kata sandi dengan bcrypt dan kembalikan string hash."""
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("ascii")


def verify_password(password: str, hashed: str) -> bool:
    """Periksa kata sandi terhadap hash bcrypt; ``False`` bila tidak cocok/rusak."""
    try:
        return bcrypt.checkpw(password.encode("utf-8"), hashed.encode("ascii"))
    except ValueError:
        return False


__all__ = [
    "hash_password",
    "normalisasi_email",
    "validasi_kata_sandi",
    "validasi_nama",
    "verify_password",
]
