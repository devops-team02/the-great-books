import os

os.environ["DATABASE_URL"] = "sqlite:///:memory:"
os.environ["SQLALCHEMY_DATABASE_URI"] = "sqlite:///:memory:"
os.environ["SECRET_KEY"] = "test-secret-key"
os.environ["IP_SECRET"] = "test-ip-secret"

from datetime import datetime, timedelta

import pytest
from app.extensions import db as _db
from werkzeug.security import generate_password_hash

_orig_init_app = _db.init_app


def _patched_init_app(app):
    app.config["TESTING"] = True
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///:memory:"
    app.config["SECRET_KEY"] = "test-secret-key"
    app.config["IP_SECRET"] = "test-ip-secret"
    app.config["AWS_REGION"] = "us-east-1"
    app.config["S3_BUCKET_NAME"] = "test-bucket"
    return _orig_init_app(app)


_db.init_app = _patched_init_app

from app import create_app
from app.models import Role, Session, Stat, User


@pytest.fixture
def app():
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
        role_id=1,
        house_id=None,
        nightwatch=False,
        with_stats=True,
    ):
        user = User(
            username=username,
            password=generate_password_hash(password),
            role_id=role_id,
            house_id=house_id,
            nightwatch=nightwatch,
        )
        db.session.add(user)
        db.session.flush()

        if with_stats:
            stat = Stat(user_id=user.id, strength=10, defense=10, endurance=10)
            db.session.add(stat)

        db.session.commit()
        return user

    return _create


@pytest.fixture
def auth_client(client, db, make_user):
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
    return client, user
