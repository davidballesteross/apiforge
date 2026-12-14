"""Application factory that wires every component together."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI

from . import __version__
from .config import Settings, get_settings
from .db import build_engine, build_sessionmaker, create_all
from .errors import register_exception_handlers
from .logging import configure_logging, get_logger
from .middleware import RateLimitMiddleware, RequestContextMiddleware
from .routers import auth, health, users

log = get_logger("apiforge.app")


def create_app(settings: Settings | None = None) -> FastAPI:
    """Build and return a configured FastAPI application.

    Passing an explicit ``settings`` makes the app fully self-contained, which
    is what the test-suite relies on.
    """
    settings = settings or get_settings()
    configure_logging(settings.log_level, settings.log_json)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        engine = build_engine(settings.database_url)
        app.state.engine = engine
        app.state.sessionmaker = build_sessionmaker(engine)
        app.state.settings = settings
        await create_all(engine)  # dev/test convenience; use Alembic in prod
        log.info("%s started (env=%s)", settings.app_name, settings.env)
        try:
            yield
        finally:
            await engine.dispose()
            log.info("%s stopped", settings.app_name)

    app = FastAPI(
        title=settings.app_name,
        version=__version__,
        summary="A production-shaped FastAPI starter: auth, async DB, rate limiting.",
        lifespan=lifespan,
    )
    # Settings are also set here so routes work before lifespan in some tools.
    app.state.settings = settings

    app.add_middleware(
        RateLimitMiddleware,
        max_requests=settings.rate_limit_requests,
        window_seconds=settings.rate_limit_window_seconds,
    )
    app.add_middleware(RequestContextMiddleware)

    register_exception_handlers(app)

    app.include_router(health.router)
    app.include_router(auth.router)
    app.include_router(users.router)

    @app.get("/", tags=["meta"])
    async def root() -> dict:
        return {"name": settings.app_name, "version": __version__, "docs": "/docs"}

    return app


# ASGI entry point for `uvicorn apiforge.app:app`.
app = create_app()
