"""Application settings, loaded from the environment or a .env file."""

from __future__ import annotations

from functools import lru_cache

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

DEFAULT_JWT_SECRET = "change-me-in-production"
MIN_PRODUCTION_SECRET_LENGTH = 32


class Settings(BaseSettings):
    """Typed, validated configuration for the API.

    Values are read from environment variables (prefixed ``APIFORGE_``) or a
    local ``.env`` file. See ``.env.example`` for every option.
    """

    model_config = SettingsConfigDict(
        env_prefix="APIFORGE_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # General
    env: str = Field(default="development", description="deployment environment")
    app_name: str = "apiforge"

    # Database (async SQLAlchemy URL)
    database_url: str = "sqlite+aiosqlite:///./apiforge.db"

    # Security / JWT
    jwt_secret: str = DEFAULT_JWT_SECRET
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60

    # Rate limiting (requests per client per window)
    rate_limit_requests: int = 100
    rate_limit_window_seconds: int = 60

    # Logging
    log_level: str = "INFO"
    log_json: bool = True

    @property
    def is_production(self) -> bool:
        return self.env.lower() in {"production", "prod"}

    @model_validator(mode="after")
    def _require_strong_secret_in_production(self) -> "Settings":
        """Refuse to run in production with the default or a weak JWT secret.

        Tokens signed with a publicly known key can be forged by anyone, so
        this fails at startup instead of silently shipping an insecure API.
        """
        if self.is_production and (
            self.jwt_secret == DEFAULT_JWT_SECRET
            or len(self.jwt_secret) < MIN_PRODUCTION_SECRET_LENGTH
        ):
            raise ValueError(
                "APIFORGE_JWT_SECRET must be set to a random value of at least "
                f"{MIN_PRODUCTION_SECRET_LENGTH} characters in production "
                "(e.g. `openssl rand -hex 32`)"
            )
        return self


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance (one per process)."""
    return Settings()
