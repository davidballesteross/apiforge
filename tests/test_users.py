def test_me_requires_auth(client):
    r = client.get("/users/me")
    assert r.status_code == 401


def test_me_with_token(auth_client):
    client, headers = auth_client
    r = client.get("/users/me", headers=headers)
    assert r.status_code == 200
    assert r.json()["email"] == "user@example.com"


def test_invalid_token_rejected(client):
    r = client.get("/users/me", headers={"Authorization": "Bearer not-a-real-token"})
    assert r.status_code == 401
    assert r.json()["error"]["code"] == "unauthorized"


def test_list_users_paginated(auth_client):
    client, headers = auth_client
    for i in range(3):
        client.post(
            "/auth/register",
            json={"email": f"extra{i}@example.com", "password": "password123"},
        )
    r = client.get("/users?limit=2", headers=headers)
    assert r.status_code == 200
    assert len(r.json()) == 2
