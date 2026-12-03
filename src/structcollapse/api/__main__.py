"""Runner CLI untuk server GUI StructCollapse AI."""

from __future__ import annotations

import argparse

import uvicorn


def main(argv: list[str] | None = None) -> int:
    """Jalankan server API dan UI di satu port.

    Args:
        argv: Argumen CLI; ``None`` berarti ``sys.argv[1:]``.

    Returns:
        ``0`` setelah server berhenti normal.
    """
    parser = argparse.ArgumentParser(
        prog="structcollapse-api",
        description="Jalankan GUI StructCollapse AI (FastAPI + React).",
    )
    parser.add_argument("--host", default="127.0.0.1", help="Alamat bind (default 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8000, help="Port (default 8000)")
    parser.add_argument(
        "--reload",
        action="store_true",
        help="Muat ulang otomatis saat kode berubah (mode pengembangan)",
    )
    args = parser.parse_args(argv)

    uvicorn.run(
        "structcollapse.api.app:app",
        host=str(args.host),
        port=int(args.port),
        reload=bool(args.reload),
    )
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
