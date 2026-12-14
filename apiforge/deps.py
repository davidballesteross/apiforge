"""Shared FastAPI dependencies: settings, auth, and the current user."""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends, Request
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession

from .config import Settings
from .db import get_session
from .errors import AuthError
from .models import User
from .security import TokenError, decode_access_token

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/token")


def get_app_settings(request: Request) -> Settings:
    return request.app.state.settings


SettingsDep = Annotated[Settings, Depends(get_app_settings)]
SessionDep = Annotated[AsyncSession, Depends(get_session)]
TokenDep = Annotated[str, Depends(oauth2_scheme)]


async def get_current_user(
    token: TokenDep, session: SessionDep, settings: SettingsDep
) -> User:
    """Resolve the authenticated user from a bearer token, or raise 401."""
    try:
        payload = decode_access_token(token, settings)
    except TokenError as exc:
        raise AuthError(str(exc)) from exc

    user_id = payload.get("sub")
    user = await session.get(User, int(user_id)) if user_id else None
    if user is None or not user.is_active:
        raise AuthError("user not found or inactive")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]
