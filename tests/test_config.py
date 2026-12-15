import pytest
from pydantic import ValidationError

from apiforge.config import DEFAULT_JWT_SECRET, Settings

STRONG_SECRET = "a" * 64


@pytest.mark.parametrize("env", ["production", "prod", "PRODUCTION"])
def test_production_rejects_default_secret(env):
    with pytest.raises(ValidationError, match="APIFORGE_JWT_SECRET"):
        Settings(env=env, jwt_secret=DEFAULT_JWT_SECRET)


def test_production_rejects_short_secret():
    with pytest.raises(ValidationError, match="at least 32"):
        Settings(env="production", jwt_secret="too-short")


def test_production_accepts_strong_secret():
    settings = Settings(env="production", jwt_secret=STRONG_SECRET)
    assert settings.is_production
    assert settings.jwt_secret == STRONG_SECRET


@pytest.mark.parametrize("env", ["development", "test"])
def test_non_production_allows_default_secret(env):
    assert Settings(env=env).jwt_secret == DEFAULT_JWT_SECRET


def test_secret_check_reads_environment(monkeypatch):
    monkeypatch.setenv("APIFORGE_ENV", "production")
    monkeypatch.delenv("APIFORGE_JWT_SECRET", raising=False)
    with pytest.raises(ValidationError):
        Settings(_env_file=None)
