from io import BytesIO
from unittest.mock import patch

from app.models import User


def test_register_knight_success(client, db):
    res = client.post(
        "/api/auth/register",
        json={
            "username": "robbstark",
            "password": "Password123",
            "role_id": 1,
        },
    )
    assert res.status_code == 201
    data = res.get_json()
    assert data["user"]["username"] == "robbstark"
    assert data["user"]["role"] == "Knight"
    assert User.query.filter_by(username="robbstark").first() is not None


def test_register_multipart_with_photo(client, db):
    with patch(
        "app.routes.auth.save_uploaded_photo",
        return_value="uploads/pic.png",
    ) as mock_save:
        res = client.post(
            "/api/auth/register",
            data={
                "username": "sansa123",
                "password": "Password123",
                "role_id": "2",
                "photo": (BytesIO(b"fake-img"), "pic.png"),
            },
            content_type="multipart/form-data",
        )
        assert res.status_code == 201
        mock_save.assert_called_once()
        assert res.get_json()["user"]["photo_url"] == "uploads/pic.png"


def test_register_validation_errors(client, make_user):
    make_user(username="takenname", role_id=1)

    res_short = client.post(
        "/api/auth/register",
        json={"username": "abc", "password": "Password123", "role_id": 1},
    )
    assert res_short.status_code == 400

    res_pass = client.post(
        "/api/auth/register",
        json={"username": "validuser", "password": "123", "role_id": 1},
    )
    assert res_pass.status_code == 400

    res_dup = client.post(
        "/api/auth/register",
        json={
            "username": "takenname",
            "password": "Password123",
            "role_id": 1,
        },
    )
    assert res_dup.status_code == 409


def test_login_and_logout_flow(client, make_user):
    make_user(username="jaime123", password="Password123", role_id=1)

    bad = client.post(
        "/api/auth/login",
        json={"username": "jaime123", "password": "WrongPassword"},
    )
    assert bad.status_code == 401

    ok = client.post(
        "/api/auth/login",
        json={
            "username": "jaime123",
            "password": "Password123",
            "remember_me": True,
        },
    )
    assert ok.status_code == 200
    assert ok.get_json()["user"]["username"] == "jaime123"

    logout = client.post("/api/auth/logout")
    assert logout.status_code == 200
    assert client.get("/api/me").status_code == 401


def test_login_banished_user_returns_redirect_url(client, make_user):
    make_user(
        username="banished1",
        password="Password123",
        role_id=1,
        nightwatch=True,
    )

    res = client.post(
        "/api/auth/login",
        json={"username": "banished1", "password": "Password123"},
    )
    assert res.status_code == 200
    assert "redirect_url" in res.get_json()
