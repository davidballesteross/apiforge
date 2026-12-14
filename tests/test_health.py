def test_root(client):
    r = client.get("/")
    assert r.status_code == 200
    body = r.json()
    assert body["name"] == "apiforge"
    assert "version" in body


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_ready_checks_db(client):
    r = client.get("/ready")
    assert r.status_code == 200
    assert r.json()["database"] == "ok"


def test_request_id_header(client):
    r = client.get("/health")
    assert "x-request-id" in r.headers
    assert "x-response-time-ms" in r.headers
