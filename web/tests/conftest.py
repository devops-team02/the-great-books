import os
import uuid
from datetime import datetime, timedelta
from unittest.mock import patch

import pytest
from werkzeug.security import generate_password_hash

from app import create_app
from app.extensions import db as _db
from app.models import Role, Session, Stat, User

_orig_init_app = _db.init_app


def _patched_init_app(app):
    app.config["TESTING"] = True
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///:memory:"
    app.config["SECRET_KEY"] = "test-secret-key"
    app.config["IP_SECRET"] = "test-ip-secret"
    app.config["AWS_REGION"] = "us-east-1"
    app.config["S3_BUCKET_NAME"] = "test-bucket"
    return _orig_init_app(app)


@pytest.fixture
def app():
    env_vars = {
        "DATABASE_URL": "sqlite:///:memory:",
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        "SECRET_KEY": "test-secret-key",
        "IP_SECRET": "test-ip-secret",
    }
    with (
        patch.dict(os.environ, env_vars),
        patch.object(_db, "init_app", side_effect=_patched_init_app),
    ):
        app = create_app()

    with app.app_context():
        _db.drop_all()
        _db.create_all()

        knight_role = Role(id=1, role_name="Knight")
        noble_role = Role(id=2, role_name="Noble")
        _db.session.add_all([knight_role, noble_role])
        _db.session.commit()

        yield app

        _db.session.remove()
        _db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def db(app):
    return _db


@pytest.fixture
def make_user(db):
    def _create(
        username="johnsnow",
        password="Password123",
        role_id=None,
        role_name=None,
        house_id=None,
        nightwatch=False,
        with_stats=True,
        gold=500,
        is_white_knight=False,
    ):
        if role_id is None:
            target = (role_name or "knight").lower()
            role = next(
                (r for r in Role.query.all() if r.role_name.lower() == target),
                None,
            )
            if role is None:
                role = Role(role_name=role_name or target)
                db.session.add(role)
                db.session.flush()
            role_id = role.id

        user = User(
            username=username,
            password=generate_password_hash(password),
            role_id=role_id,
            house_id=house_id,
            nightwatch=nightwatch,
            is_white_knight=is_white_knight,
        )
        db.session.add(user)
        db.session.flush()

        if with_stats:
            stat = Stat(
                user_id=user.id,
                strength=10,
                defense=10,
                endurance=10,
                victories=0,
                defeats=0,
                gold=gold,
            )
            db.session.add(stat)

        db.session.commit()
        return user

    return _create


class _HybridAuthClient:
    def __init__(self, app, db, client, default_user):
        self._app = app
        self._db = db
        self._client = client
        self._default_user = default_user

    def __call__(self, user):
        token = uuid.uuid4().hex
        sess = Session(
            id=token,
            user_id=user.id,
            expires_at=datetime.now() + timedelta(hours=2),
            ip_address="",
            remember_me=True,
        )
        self._db.session.add(sess)
        self._db.session.commit()
        c = self._app.test_client()
        c.set_cookie("token", token)
        return c

    def __iter__(self):
        yield self._client
        yield self._default_user


@pytest.fixture
def auth_client(app, client, db, make_user):
    user = make_user(username="knightone", role_id=1)
    token = "valid-test-token-123"
    session = Session(
        id=token,
        user_id=user.id,
        expires_at=datetime.now() + timedelta(days=1),
        ip_address=None,
    )
    db.session.add(session)
    db.session.commit()
    client.set_cookie("token", token)
    return _HybridAuthClient(app, db, client, user)
