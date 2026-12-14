"""User endpoints (all require authentication)."""

from __future__ import annotations

from fastapi import APIRouter
from sqlalchemy import select

from ..deps import CurrentUser, SessionDep
from ..models import User
from ..schemas import UserPublic

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me", response_model=UserPublic)
async def me(current_user: CurrentUser) -> User:
    """Return the currently authenticated user."""
    return current_user


@router.get("", response_model=list[UserPublic])
async def list_users(
    current_user: CurrentUser,
    session: SessionDep,
    limit: int = 50,
    offset: int = 0,
) -> list[User]:
    """List users (paginated). Requires a valid token."""
    limit = max(1, min(limit, 200))
    result = await session.scalars(
        select(User).order_by(User.id).limit(limit).offset(max(0, offset))
    )
    return list(result)
