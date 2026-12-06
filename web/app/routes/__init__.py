from .auth import auth_bp
from .duels import duels_bp
from .houses import houses_bp
from .knights import knights_bp
from .lords import lords_bp
from .notifications import notifications_bp
from .profile import profile_bp
from .shop import shop_bp
from .tournaments import tournaments_bp
from .web import web_ui


def register_blueprints(app):
    app.register_blueprint(web_ui)
    app.register_blueprint(auth_bp)
    app.register_blueprint(profile_bp)
    app.register_blueprint(houses_bp)
    app.register_blueprint(knights_bp)
    app.register_blueprint(lords_bp)
    app.register_blueprint(tournaments_bp)
    app.register_blueprint(duels_bp)
    app.register_blueprint(shop_bp)
    app.register_blueprint(notifications_bp)
