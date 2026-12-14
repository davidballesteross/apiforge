"""Authentication: registration and token issuance."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select

from ..deps import SessionDep, SettingsDep
from ..errors import AuthError, ConflictError
from ..models import User
from ..schemas import Token, UserCreate, UserPublic
from ..security import create_access_token, hash_password, verify_password

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserPublic, status_code=status.HTTP_201_CREATED)
async def register(payload: UserCreate, session: SessionDep) -> User:
    """Create a new user account."""
    existing = await session.scalar(select(User).where(User.email == payload.email))
    if existing is not None:
        raise ConflictError("a user with that email already exists")

    user = User(email=payload.email, hashed_password=hash_password(payload.password))
    session.add(user)
    await session.flush()  # assign the primary key before the response
    return user


@router.post("/token", response_model=Token)
async def login(
    form: Annotated[OAuth2PasswordRequestForm, Depends()],
    session: SessionDep,
    settings: SettingsDep,
) -> Token:
    """Exchange email + password (OAuth2 form) for a JWT access token."""
    user = await session.scalar(select(User).where(User.email == form.username))
    if user is None or not verify_password(form.password, user.hashed_password):
        raise AuthError("incorrect email or password")
    if not user.is_active:
        raise AuthError("account is disabled")

    token = create_access_token(subject=user.id, settings=settings)
    return Token(access_token=token)
