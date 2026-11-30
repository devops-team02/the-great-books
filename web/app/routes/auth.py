import os
import secrets
from datetime import datetime, timedelta

from flask import Blueprint, jsonify, make_response, request, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from ..extensions import db
from ..models import Role, Session, Stat, User
from .utils import (
    check_expired_requests,
    get_client_ip,
    login_required,
    save_uploaded_photo,
)

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


@auth_bp.route("/register", methods=["POST"])
def register():
    is_multipart = (
        request.content_type and "multipart/form-data" in request.content_type
    )
    data = request.form if is_multipart else (request.get_json() or {})
    username = str(data.get("username", "")).strip()
    password = data.get("password", "")
    role_id = data.get("role_id")
    photo = request.files.get("photo") if is_multipart else None

    if not username or not password or not role_id:
        return jsonify(
            {"error": "username, password and role_id are required"}
        ), 400

    if len(username) < 5 or len(username) > 20:
        return jsonify(
            {"error": "Username must be between 5 and 20 characters"}
        ), 400

    if len(password) < 8 or len(password) > 20:
        return jsonify(
            {"error": "Password must be between 8 and 20 characters"}
        ), 400

    if photo and photo.filename:
        allowed_exts = {"png", "jpg", "jpeg", "webp"}
        ext = (
            photo.filename.rsplit(".", 1)[-1].lower()
            if "." in photo.filename
            else ""
        )
        if ext not in allowed_exts:
            return jsonify(
                {"error": "Invalid format. Please choose PNG, JPG, or WEBP."}
            ), 400
        photo.seek(0, os.SEEK_END)
        file_size = photo.tell()
        photo.seek(0)
        if file_size > 5 * 1024 * 1024:
            return jsonify(
                {"error": "Image is too large. Maximum size is 5 MB."}
            ), 400

    if User.query.filter_by(username=username).first():
        return jsonify({"error": "Username already taken"}), 409

    role = Role.query.get(role_id)
    if not role:
        return jsonify({"error": "Invalid role_id"}), 400

    user = User(
        username=username,
        password=generate_password_hash(password),
        role_id=role.id,
        house_id=None,
        is_white_knight=False,
    )
    db.session.add(user)
    db.session.flush()

    if photo and photo.filename:
        user.photo_url = save_uploaded_photo(photo, user.id, user.username)

    if role.role_name.lower() == "knight":
        stat = Stat(user_id=user.id, strength=10, defense=10, endurance=10)
        db.session.add(stat)

    token = secrets.token_hex(32)
    ip_now = get_client_ip()

    new_session = Session(
        id=token,
        user_id=user.id,
        expires_at=datetime.now() + timedelta(days=1),
        ip_address=ip_now,
    )
    db.session.add(new_session)
    db.session.commit()

    response = make_response(
        jsonify(
            {
                "message": "Registered successfully",
                "user": {
                    "id": user.id,
                    "username": user.username,
                    "role": role.role_name,
                    "house_id": user.house_id,
                    "photo_url": user.photo_url,
                },
            }
        ),
        201,
    )
    response.set_cookie(
        "token", token, httponly=True, path="/", samesite="Lax", max_age=86400
    )
    return response


@auth_bp.route("/login", methods=["POST"])
def login():
    data = request.get_json() or {}
    username = data.get("username", "").strip()
    password = data.get("password", "")
    remember_me = data.get("remember_me", False)

    user = User.query.filter_by(username=username).first()
    if not user or not check_password_hash(user.password, password):
        return jsonify({"error": "Invalid credentials"}), 401

    check_expired_requests()

    token = secrets.token_hex(32)
    ip_now = get_client_ip()

    new_session = Session(
        id=token,
        user_id=user.id,
        expires_at=datetime.now()
        + timedelta(days=28 if remember_me else 1),
        ip_address=ip_now,
        remember_me=remember_me,
    )
    db.session.add(new_session)
    db.session.commit()

    payload = {
        "user": {
            "id": user.id,
            "username": user.username,
            "role": user.role.role_name,
            "house_id": user.house_id,
        }
    }

    if user.nightwatch:
        payload["redirect_url"] = url_for("web_ui.nightwatch")

    response = make_response(jsonify(payload), 200)
    response.set_cookie(
        "token",
        token,
        httponly=True,
        path="/",
        samesite="Lax",
        max_age=2592000 if remember_me else 86400,
    )

    return response


@auth_bp.route("/logout", methods=["POST"])
@login_required
def logout(current_user):
    token = request.cookies.get("token", "")
    session = Session.query.filter_by(id=token).first()
    if session:
        session.expires_at = datetime.now()
        db.session.commit()
    response = make_response(jsonify({"message": "Logged out"}), 200)
    response.set_cookie(
        "token", "", max_age=0, path="/", httponly=True, samesite="Lax"
    )
    return response
