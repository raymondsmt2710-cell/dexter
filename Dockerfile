# ---------------------------------------------------------------------------
# StructCollapse AI - Dockerfile
#
# STATUS: BELUM DIUJI di mesin pengembangan ini (Docker tidak terpasang).
# Lihat docs/adr/0008-docker-optional.md.
#
# SEBELUM memakai untuk deploy, WAJIB:
#   1. docker build -t structcollapse:dev .
#   2. docker run --rm structcollapse:dev pytest
#   3. Catat hasilnya (lolos/gagal + waktu) di docs/PERFORMANCE_LOG.md
#
# Jalur kerja utama proyek ini adalah native Windows (lihat README).
# File ini disediakan untuk deploy produksi dan kolaborator Linux/macOS.
# ---------------------------------------------------------------------------
FROM python:3.12-slim AS base

# Metadata image.
LABEL org.opencontainers.image.title="StructCollapse AI" \
      org.opencontainers.image.description="Platform digital stress-test bangunan" \
      org.opencontainers.image.licenses="Proprietary"

# Cegah Python menulis .pyc dan buffer output (log muncul real-time).
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# Dependensi sistem minimal.
# libgomp1 dibutuhkan OpenSees untuk OpenMP; libgl1 & libglib2.0-0 untuk
# komponen grafis opsional (mis. matplotlib/OpenGL).
# CATATAN: daftar ini BELUM diverifikasi terhadap kebutuhan OpenSeesPy nyata.
RUN apt-get update && apt-get install -y --no-install-recommends \
        libgomp1 \
        libgl1 \
        libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

# Lapisan dependensi dipisah agar cache Docker efektif saat kode berubah.
COPY pyproject.toml README.md ./
COPY src ./src

# Extra "solver" & "dev" dipasang agar container bisa menjalankan tes.
RUN pip install -e ".[solver,dev]"

COPY config ./config
COPY tests ./tests
COPY docs ./docs
COPY examples ./examples

# Jalankan sebagai pengguna non-root (praktik keamanan standar).
RUN useradd --create-home --uid 1000 appuser \
    && chown -R appuser:appuser /app
USER appuser

# Pemeriksaan kesehatan: konfigurasi harus bisa dibaca.
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "from structcollapse.config import load_config; load_config()" || exit 1

# Default: jalankan tes. Override dengan `docker run ... <perintah>`.
CMD ["pytest"]
