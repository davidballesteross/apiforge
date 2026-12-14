import pytest
from fastapi.testclient import TestClient

from apiforge.app import create_app
from apiforge.config import Settings


@pytest.fixture
def settings():
    return Settings(
        env="test",
        database_url="sqlite+aiosqlite:///:memory:",
        jwt_secret="test-secret-key",
        access_token_expire_minutes=60,
        rate_limit_requests=1000,  # effectively off for most tests
        rate_limit_window_seconds=60,
        log_json=False,
        log_level="WARNING",
    )


@pytest.fixture
def client(settings):
    app = create_app(settings)
    with TestClient(app) as c:
        yield c


@pytest.fixture
def auth_client(client):
    """A client with a registered, logged-in user; returns (client, headers)."""
    email, password = "user@example.com", "supersecret1"
    r = client.post("/auth/register", json={"email": email, "password": password})
    assert r.status_code == 201, r.text
    r = client.post("/auth/token", data={"username": email, "password": password})
    assert r.status_code == 200, r.text
    token = r.json()["access_token"]
    return client, {"Authorization": f"Bearer {token}"}
