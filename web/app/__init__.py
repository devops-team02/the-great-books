from flask import Flask
from werkzeug.middleware.proxy_fix import ProxyFix

from .config import Config
from .extensions import cors, db, migrate
from .models import House, Role
from .routes import register_blueprints


def create_app():
    app = Flask(__name__)
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=2, x_proto=1, x_host=1)
    app.config.from_object(Config)

    db.init_app(app)
    migrate.init_app(app, db)
    cors.init_app(app)
    register_blueprints(app)

    @app.cli.command("seed-db")
    def seed_db():
        _seed_initial_data()
        print("Database seeded successfully.")

    return app


def _seed_initial_data():
    if Role.query.count() == 0:
        for name in ["noble", "knight", "commonfolk"]:
            db.session.add(Role(role_name=name))
        db.session.commit()
