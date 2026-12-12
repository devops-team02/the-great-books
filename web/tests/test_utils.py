from datetime import datetime, timedelta
from io import BytesIO
from unittest.mock import MagicMock, patch

from werkzeug.datastructures import FileStorage

from app.models import House, Requests, Session
from app.routes.utils import (
    check_expired_requests,
    compare_ip,
    get_client_ip,
    hash_ip,
    is_banished_ip,
    save_uploaded_photo,
)


def test_hash_ip_and_get_client_ip(app):
    with app.test_request_context(
        "/",
        headers={"X-Forwarded-For": "203.0.113.5, 10.0.0.1"},
        environ_base={"REMOTE_ADDR": "127.0.0.1"},
    ):
        assert hash_ip("") == ""
        hashed = get_client_ip()
        assert hashed == hash_ip("203.0.113.5")
        assert len(hashed) == 64


def test_is_banished_ip(app, db, make_user):
    banished = make_user(username="nightsguy", role_id=1, nightwatch=True)
    env_ban = {"REMOTE_ADDR": "10.1.2.3"}
    with app.test_request_context("/", environ_base=env_ban):
        ip_hash = get_client_ip()
        db.session.add(
            Session(
                id="ban-tok",
                user_id=banished.id,
                expires_at=datetime.now() + timedelta(days=1),
                ip_address=ip_hash,
            )
        )
        db.session.commit()
        assert is_banished_ip() is True

    env_clean = {"REMOTE_ADDR": "10.9.9.9"}
    with app.test_request_context("/", environ_base=env_clean):
        assert is_banished_ip() is False


def test_compare_ip_invalidates_on_mismatch(app, db, make_user):
    user = make_user(username="arya1234", role_id=1)
    env_old = {"REMOTE_ADDR": "1.1.1.1"}
    with app.test_request_context("/", environ_base=env_old):
        old_ip = get_client_ip()

    sess = Session(
        id="ip-check-tok",
        user_id=user.id,
        expires_at=datetime.now() + timedelta(days=1),
        ip_address=old_ip,
        remember_me=False,
    )
    db.session.add(sess)
    db.session.commit()

    with app.test_request_context(
        "/",
        environ_base={"REMOTE_ADDR": "2.2.2.2"},
        headers={"Cookie": "token=ip-check-tok"},
    ):
        assert compare_ip() is True
        db.session.refresh(sess)
        assert sess.expires_at <= datetime.now()


@patch("app.routes.utils.boto3.client")
def test_save_uploaded_photo_uploads_to_s3(mock_boto_client, app):
    mock_s3 = MagicMock()
    mock_boto_client.return_value = mock_s3

    file_obj = FileStorage(
        stream=BytesIO(b"fake-image-bytes"),
        filename="avatar.png",
        content_type="image/png",
    )

    with app.app_context():
        result = save_uploaded_photo(file_obj, user_id=42)

    assert result.startswith("avatars/42-")
    assert result.endswith(".png")
    mock_s3.upload_fileobj.assert_called_once()


def test_save_uploaded_photo_rejects_bad_ext(app):
    bad_file = FileStorage(stream=BytesIO(b"data"), filename="script.exe")
    with app.app_context():
        assert save_uploaded_photo(bad_file, user_id=1) is None


def test_check_expired_requests_banishes_knight(app, db, make_user):
    lord = make_user(username="lorduser", role_id=2, with_stats=False)
    house = House(name="Stark", motto="Winter Is Coming", owner_id=lord.id)
    db.session.add(house)
    db.session.flush()

    knight = make_user(username="latemank", role_id=1, house_id=house.id)
    req = Requests(
        user_id=knight.id,
        house_id=house.id,
        expires_at=datetime.now() - timedelta(minutes=5),
    )
    db.session.add(req)
    db.session.commit()

    with app.app_context():
        check_expired_requests()

    db.session.refresh(knight)
    assert knight.nightwatch is True
    assert knight.house_id is None
    assert Requests.query.count() == 0
