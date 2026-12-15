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


def _limiter(window_seconds=60):
    from apiforge.middleware import RateLimitMiddleware

    return RateLimitMiddleware(None, max_requests=5, window_seconds=window_seconds)


def test_sweep_evicts_idle_clients():
    limiter = _limiter(window_seconds=60)
    for i in range(1000):
        limiter._hits[f"10.0.{i // 256}.{i % 256}"].append(0.0)
    limiter._hits["active"].append(100.0)

    limiter._sweep(now=120.0)  # 0.0 is outside the window, 100.0 is not

    assert list(limiter._hits) == ["active"]


def test_sweep_runs_automatically_after_a_window(monkeypatch):
    import apiforge.middleware as mw

    clock = [1000.0]
    monkeypatch.setattr(mw.time, "monotonic", lambda: clock[0])

    settings = Settings(
        database_url="sqlite+aiosqlite:///:memory:",
        jwt_secret="x",
        rate_limit_requests=100,
        rate_limit_window_seconds=60,
        log_json=False,
        log_level="WARNING",
    )
    app = create_app(settings)
    with TestClient(app) as client:
        client.get("/health")
        limiter = next(
            m for m in _middleware_chain(app) if isinstance(m, mw.RateLimitMiddleware)
        )
        limiter._hits["203.0.113.7"].append(clock[0])  # a client that goes quiet
        assert "203.0.113.7" in limiter._hits

        clock[0] += 61  # more than one window later
        client.get("/health")

    assert "203.0.113.7" not in limiter._hits
    assert "testclient" in limiter._hits  # the active client is kept


def _middleware_chain(app):
    node = app.middleware_stack
    while node is not None:
        yield node
        node = getattr(node, "app", None)
