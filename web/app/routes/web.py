from datetime import datetime
from flask import Blueprint, request, jsonify, render_template, redirect, url_for
from ..models import User, Session
from .utils import is_banished_ip, compare_ip, check_expired_requests

web_ui = Blueprint("web_ui", __name__, url_prefix="/")


@web_ui.before_request
def require_auth():
    if request.path in ("/login", "/knight-setup") or request.path.startswith("/static"):
        return None
    if is_banished_ip():
        if request.path != "/nightwatch":
            return redirect(url_for("web_ui.nightwatch"))
        return None
    if request.path == "/login":
        return None

    token = request.cookies.get("token")
    if not token:
        return redirect(url_for("web_ui.login"))
    if compare_ip():
        resp = redirect(url_for("web_ui.login"))
        resp.delete_cookie("token", path="/")
        return resp

    check_expired_requests()

    session_obj = Session.query.filter_by(id=token).first()

    if not session_obj or session_obj.expires_at <= datetime.utcnow():
        return redirect(url_for("web_ui.login"))
    else:
        current_user = User.query.get(session_obj.user_id)
        if current_user and current_user.nightwatch:
            if request.path != "/nightwatch":
                return redirect(url_for("web_ui.nightwatch"))
            return None


@web_ui.route("/")
@web_ui.route("/houses")
def index():
    return render_template("index.html")


@web_ui.route("/knights")
def knights():
    return render_template("knights.html")


@web_ui.route("/lords")
def lords():
    return render_template("lords.html")


@web_ui.route("/login")
def login():
    return render_template("login.html")


@web_ui.route("/profile")
def profile():
    return render_template("profile.html")


@web_ui.route("/house")
def house():
    return render_template("house.html")


@web_ui.route("/nightwatch")
def nightwatch():
    return render_template("nightwatch.html")


@web_ui.route("/knight-setup")
def knight_setup():
    return render_template("knight_setup.html")


@web_ui.route("/tournaments")
def tournaments():
    return render_template("tournaments.html")


@web_ui.route("/tournaments/<int:tournament_id>")
def tournament_detail(tournament_id):
    return render_template("tournament_detail.html", tournament_id=tournament_id)


@web_ui.app_errorhandler(404)
def handle_404(e):
    if request.path.startswith("/api/"):
        return jsonify({"error": "Resource not found"}), 404
    return render_template("404.html"), 404