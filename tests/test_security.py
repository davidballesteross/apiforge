from datetime import timedelta

import pytest

from apiforge.config import Settings
from apiforge.security import (
    TokenError,
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


@pytest.fixture
def settings():
    return Settings(jwt_secret="unit-test-secret")


def test_hash_is_not_plaintext():
    h = hash_password("hunter2password")
    assert h != "hunter2password"
    assert h.startswith("$2")  # bcrypt marker


def test_verify_roundtrip():
    h = hash_password("correct horse battery")
    assert verify_password("correct horse battery", h)
    assert not verify_password("wrong password", h)


def test_token_roundtrip(settings):
    token = create_access_token("42", settings)
    claims = decode_access_token(token, settings)
    assert claims["sub"] == "42"
    assert claims["type"] == "access"


def test_expired_token(settings):
    token = create_access_token("1", settings, expires_delta=timedelta(seconds=-1))
    with pytest.raises(TokenError):
        decode_access_token(token, settings)


def test_tampered_token(settings):
    token = create_access_token("1", settings)
    other = Settings(jwt_secret="a-different-secret")
    with pytest.raises(TokenError):
        decode_access_token(token, other)
