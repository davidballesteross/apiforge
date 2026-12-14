"""Liveness and readiness endpoints."""

from __future__ import annotations

from fastapi import APIRouter
from sqlalchemy import text

from ..deps import SessionDep

router = APIRouter(tags=["health"])


@router.get("/health")
async def health() -> dict:
    """Liveness probe — the process is up."""
    return {"status": "ok"}


@router.get("/ready")
async def ready(session: SessionDep) -> dict:
    """Readiness probe — dependencies (the database) are reachable."""
    await session.execute(text("SELECT 1"))
    return {"status": "ready", "database": "ok"}
