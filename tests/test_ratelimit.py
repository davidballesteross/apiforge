from fastapi.testclient import TestClient

from apiforge.app import create_app
from apiforge.config import Settings


def test_rate_limit_triggers_429():
    settings = Settings(
        env="test",
        database_url="sqlite+aiosqlite:///:memory:",
        jwt_secret="x",
        rate_limit_requests=3,
        rate_limit_window_seconds=60,
        log_json=False,
        log_level="WARNING",
    )
    app = create_app(settings)
    with TestClient(app) as client:
        codes = [client.get("/health").status_code for _ in range(5)]
    assert codes[:3] == [200, 200, 200]
    assert 429 in codes[3:]

    # The 429 body uses the standard error envelope.
    with TestClient(app) as client:
        for _ in range(3):
            client.get("/health")
        r = client.get("/health")
    assert r.status_code == 429
    assert r.json()["error"]["code"] == "rate_limited"
    assert "Retry-After" in r.headers


def test_rate_limit_headers_present():
    settings = Settings(
        database_url="sqlite+aiosqlite:///:memory:",
        jwt_secret="x",
        rate_limit_requests=10,
        log_json=False,
    )
    app = create_app(settings)
    with TestClient(app) as client:
        r = client.get("/health")
    assert r.headers["x-ratelimit-limit"] == "10"
    assert int(r.headers["x-ratelimit-remaining"]) <= 10
