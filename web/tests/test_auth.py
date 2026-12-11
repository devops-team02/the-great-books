from io import BytesIO
from unittest.mock import patch

from app.models import Stat, User


def test_register_knight_success(client, db):
    res = client.post(
        "/api/auth/register",
        json={
            "username": "sandor01",
            "password": "Password123",
            "role_id": 1,
        },
    )
    assert res.status_code == 201
    body = res.get_json()
    assert body["user"]["username"] == "sandor01"
    assert "token=" in res.headers.get("Set-Cookie", "")

    user = User.query.filter_by(username="sandor01").first()
    assert user is not None
    assert Stat.query.filter_by(user_id=user.id).first() is not None


@patch("app.routes.auth.save_uploaded_photo", return_value="avatars/1-999.png")
def test_register_multipart_with_photo(mock_save, client):
    res = client.post(
        "/api/auth/register",
        data={
            "username": "sansa123",
            "password": "Password123",
            "role_id": "2",
            "photo": (BytesIO(b"pngbytes"), "pic.png"),
        },
        content_type="multipart/form-data",
    )
    assert res.status_code == 201
    assert res.get_json()["user"]["photo_url"] == "avatars/1-999.png"
    mock_save.assert_called_once()


def test_register_validation_errors(client, make_user):
    assert client.post("/api/auth/register", json={}).status_code == 400

    res_short = client.post(
        "/api/auth/register",
        json={"username": "abc", "password": "Password123", "role_id": 1},
    )
    assert res_short.status_code == 400

    res_pw = client.post(
        "/api/auth/register",
        json={"username": "validname", "password": "123", "role_id": 1},
    )
    assert res_pw.status_code == 400

    make_user(username="takenname", role_id=1)
    res_dup = client.post(
        "/api/auth/register",
        json={"username": "takenname", "password": "Password123", "role_id": 1},
    )
    assert res_dup.status_code == 409


def test_login_and_logout_flow(client, make_user):
    make_user(username="tyrion01", password="Password123", role_id=2)

    bad = client.post(
        "/api/auth/login",
        json={"username": "tyrion01", "password": "WrongPassword"},
    )
    assert bad.status_code == 401

    ok = client.post(
        "/api/auth/login",
        json={
            "username": "tyrion01",
            "password": "Password123",
            "remember_me": True,
        },
    )
    assert ok.status_code == 200
    assert ok.get_json()["user"]["username"] == "tyrion01"

    out = client.post("/api/auth/logout")
    assert out.status_code == 200
    assert out.get_json()["message"] == "Logged out"


def test_login_banished_user_returns_redirect_url(client, make_user):
    make_user(
        username="alliser1",
        password="Password123",
        role_id=1,
        nightwatch=True,
    )
    res = client.post(
        "/api/auth/login",
        json={"username": "alliser1", "password": "Password123"},
    )
    assert res.status_code == 200
    assert "redirect_url" in res.get_json()
