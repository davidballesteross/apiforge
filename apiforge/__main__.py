"""Run the development server: ``python -m apiforge``."""

from __future__ import annotations

import uvicorn

from .config import get_settings


def main() -> None:
    settings = get_settings()
    uvicorn.run(
        "apiforge.app:app",
        host="127.0.0.1",
        port=8000,
        reload=not settings.is_production,
        log_config=None,  # we configure logging ourselves
    )


if __name__ == "__main__":
    main()
