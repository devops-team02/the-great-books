import hashlib
import hmac
from datetime import datetime
from functools import wraps

import boto3
from botocore.client import Config
from flask import current_app, jsonify, make_response, request

from ..extensions import db
from ..models import Requests, Session, User


def hash_ip(ip: str) -> str:
    if not ip:
        return ""

    secret = current_app.config.get("IP_SECRET") or current_app.config.get(
        "SECRET_KEY"
    )
    return hmac.new(
        secret.encode("utf-8"), ip.encode("utf-8"), hashlib.sha256
    ).hexdigest()


def get_client_ip():
    forwarded = request.headers.get("X-Forwarded-For", "")
    if forwarded:
        ip = forwarded.split(",")[0].strip()
    else:
        ip = request.remote_addr or ""
    return hash_ip(ip)


def is_banished_ip():
    ip_now = get_client_ip()

    if ip_now:
        found_user = (
            User.query.join(Session, User.id == Session.user_id)
            .filter(Session.ip_address == ip_now, User.nightwatch.is_(True))
            .first()
        )
        if found_user:
            return True

    return False


def compare_ip():
    ip_now = get_client_ip()
    token = request.cookies.get("token")
    if not ip_now or not token:
        return False

    session_obj = Session.query.filter_by(id=token).first()
    if session_obj and session_obj.remember_me:
        return False
    if (
        session_obj
        and session_obj.ip_address
        and session_obj.ip_address != ip_now
    ):
        session_obj.expires_at = datetime.now()
        db.session.commit()
        return True

    return False


def save_uploaded_photo(photo, user_id):
    if not photo or not photo.filename:
        return None
    ext = photo.filename.rsplit(".", 1)[-1].lower()
    if ext not in ("png", "jpg", "jpeg", "webp"):
        return None

    s3_client = boto3.client(
        "s3",
        region_name=current_app.config.get("AWS_REGION"),
        config=Config(signature_version="s3v4")
    )

    photo_name = f"avatars/{user_id}-{int(datetime.now().timestamp())}.{ext}"
    s3_client.upload_fileobj(
        photo.stream,
        current_app.config.get("S3_BUCKET_NAME"),
        photo_name,
        ExtraArgs={"ContentType": photo.mimetype or "application/octet-stream"},
    )

    return photo_name


def check_expired_requests():
    expired = Requests.query.filter(
        Requests.expires_at <= datetime.now()
    ).all()
    if not expired:
        return
    for req in expired:
        user = User.query.get(req.user_id)
        if user and user.role and user.role.role_name.lower() == "knight":
            user.nightwatch = True
            user.house_id = None
        db.session.delete(req)
    db.session.commit()


def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = request.cookies.get("token", "")
        if not token:
            return jsonify({"error": "Missing session token"}), 401

        if compare_ip():
            resp = jsonify({"error": "Session invalidated: IP changed"}), 401
            resp = make_response(resp)
            resp.delete_cookie("token", path="/")
            return resp

        session_obj = Session.query.filter_by(id=token).first()
        if not session_obj or session_obj.expires_at <= datetime.now():
            return jsonify({"error": "Invalid or expired session"}), 401

        current_user = User.query.get(session_obj.user_id)
        if not current_user:
            return jsonify({"error": "User not found"}), 404

        if current_user.nightwatch or is_banished_ip():
            return jsonify({"error": "Banished"}), 403

        return f(current_user, *args, **kwargs)

    return decorated
