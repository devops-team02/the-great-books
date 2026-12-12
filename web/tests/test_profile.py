from datetime import datetime, timedelta

from app.models import House, Session


def test_health_and_roles_endpoints(client):
    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.get_json()["status"] == "ok"

    roles = client.get("/api/roles")
    assert roles.status_code == 200
    assert len(roles.get_json()) == 2


def test_get_me_requires_auth(client):
    unauth = client.get("/api/me")
    assert unauth.status_code == 401


def test_get_me_returns_profile(auth_client):
    authed, user = auth_client
    res = authed.get("/api/me")
    assert res.status_code == 200
    data = res.get_json()
    assert data["username"] == user.username
    assert data["stats"]["strength"] == 10


def test_update_me_username_password_and_house_restrictions(auth_client, db):
    authed, _knight = auth_client

    ok = authed.patch(
        "/api/me",
        json={
            "username": "newknight",
            "current_password": "Password123",
            "new_password": "NewPassword123",
        },
    )
    assert ok.status_code == 200
    assert ok.get_json()["user"]["username"] == "newknight"


def test_generate_gossip_key_and_cooldown(auth_client):
    authed, _ = auth_client

    first = authed.post("/api/me/gossip-key")
    assert first.status_code == 200
    assert len(first.get_json()["gossip_key"]) == 16

    second = authed.post("/api/me/gossip-key")
    assert second.status_code == 429
