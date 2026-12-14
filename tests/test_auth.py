def test_register_returns_public_user(client):
    r = client.post(
        "/auth/register", json={"email": "a@example.com", "password": "password123"}
    )
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["email"] == "a@example.com"
    assert body["is_active"] is True
    assert "hashed_password" not in body  # never leak the hash


def test_duplicate_registration_conflicts(client):
    payload = {"email": "dup@example.com", "password": "password123"}
    assert client.post("/auth/register", json=payload).status_code == 201
    r = client.post("/auth/register", json=payload)
    assert r.status_code == 409
    assert r.json()["error"]["code"] == "conflict"


def test_short_password_rejected(client):
    r = client.post("/auth/register", json={"email": "b@example.com", "password": "x"})
    assert r.status_code == 422
    assert r.json()["error"]["code"] == "validation_error"


def test_login_success_and_wrong_password(client):
    client.post(
        "/auth/register", json={"email": "c@example.com", "password": "password123"}
    )
    ok = client.post(
        "/auth/token", data={"username": "c@example.com", "password": "password123"}
    )
    assert ok.status_code == 200
    assert ok.json()["token_type"] == "bearer"

    bad = client.post(
        "/auth/token", data={"username": "c@example.com", "password": "nope"}
    )
    assert bad.status_code == 401
    assert bad.json()["error"]["code"] == "unauthorized"


def test_login_unknown_user(client):
    r = client.post(
        "/auth/token", data={"username": "ghost@example.com", "password": "whatever"}
    )
    assert r.status_code == 401
