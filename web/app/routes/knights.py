import secrets
from datetime import datetime

from flask import Blueprint, jsonify, request

from ..extensions import db
from ..models import Role, Stat, User
from .utils import login_required, save_uploaded_photo

knights_bp = Blueprint("knights", __name__, url_prefix="/api")


@knights_bp.route("/knights", methods=["GET"])
@login_required
def get_knights(current_user):
    knight_role = Role.query.filter(
        db.func.lower(Role.role_name) == "knight"
    ).first()
    if not knight_role:
        return jsonify([]), 200

    knights = User.query.filter(
        User.role_id == knight_role.id, User.nightwatch.isnot(True)
    ).all()
    viewer_role = (
        current_user.role.role_name.lower()
        if current_user.role.role_name
        else ""
    )
    revealed_target_id = (
        current_user.stats.gossip_target_id
        if (current_user.stats and current_user.stats.gossip_target_id)
        else ""
    )

    result = []
    for k in knights:
        is_same_house = (
            current_user.house_id is not None
            and current_user.house_id == k.house_id
        )
        is_revealed = viewer_role == "knight" and revealed_target_id == k.id
        can_see_stats = (
            k.is_white_knight
            or (k.id == current_user.id)
            or is_revealed
            or is_same_house
        )

        result.append(
            {
                "id": k.id,
                "username": k.username,
                "role": k.role.role_name,
                "house_id": k.house_id,
                "photo_url": k.photo_url,
                "is_white_knight": k.is_white_knight,
                "stats": {
                    "strength": k.stats.strength,
                    "defense": k.stats.defense,
                    "endurance": k.stats.endurance,
                }
                if (can_see_stats and k.stats)
                else None,
            }
        )

    return jsonify(result), 200


@knights_bp.route("/knights/setup", methods=["POST"])
@login_required
def setup_knight(current_user):
    if current_user.role.role_name.lower() != "knight":
        return jsonify({"error": "Only knights can access this"}), 403

    is_white_knight = request.form.get("is_white_knight") == "true"
    photo = request.files.get("photo")

    try:
        strength = int(request.form.get("strength", 10))
        defense = int(request.form.get("defense", 10))
        endurance = int(request.form.get("endurance", 10))
    except ValueError:
        return jsonify({"error": "Stats must be numbers"}), 400

    for stat_val, stat_name in [
        (strength, "Strength"),
        (defense, "Defense"),
        (endurance, "Endurance"),
    ]:
        if not (0 <= stat_val <= 20):
            return jsonify(
                {"error": f"{stat_name} must be between 0 and 20"}
            ), 400

    if photo and photo.filename:
        photo_url = save_uploaded_photo(
            photo, current_user.id, current_user.username
        )
        if not photo_url:
            return jsonify(
                {"error": "Valid photo (png, jpg, webp) is required"}
            ), 400
        current_user.photo_url = photo_url
    current_user.is_white_knight = is_white_knight
    current_user.house_id = None

    if not current_user.stats:
        current_user.stats = Stat(user_id=current_user.id)

    current_user.stats.strength = strength
    current_user.stats.defense = defense
    current_user.stats.endurance = endurance

    db.session.commit()
    return jsonify({"message": "Knight profile saved"}), 200


@knights_bp.route("/gossip", methods=["POST"])
@login_required
def use_gossip(current_user):
    viewer_role = (
        current_user.role.role_name.lower() if current_user.role else ""
    )
    if viewer_role != "knight":
        return jsonify({"error": "Only knights can use gossip."}), 403

    data = request.get_json() or {}
    provided_key = str(data.get("key", "")).strip()
    target_id = data.get("target_id")

    if not provided_key or not target_id:
        return jsonify(
            {"error": "Both gossip key and target_id are required."}
        ), 400

    stat = current_user.stats
    if not stat or not stat.key:
        return jsonify(
            {
                "error": "You do not have an active gossip key.\
                 Generate one in your Profile first."
            }
        ), 400

    if stat.next_key and datetime.now() >= stat.next_key:
        return jsonify(
            {
                "error": "Your gossip key has expired.\
                 Update it in your Profile."
            }
        ), 400

    if not secrets.compare_digest(stat.key, provided_key):
        return jsonify({"error": "Invalid gossip key."}), 403

    if stat.gossip_target_id is not None:
        return jsonify(
            {"error": "You have already used your gossip key for today."}
        ), 429

    target = User.query.get(target_id)
    if (
        not target
        or not target.role
        or target.role.role_name.lower() != "knight"
    ):
        return jsonify({"error": "Target knight not found."}), 404

    if (
        current_user.house_id is not None
        and target.house_id == current_user.house_id
    ):
        return jsonify(
            {
                "error": "You already know the stats of \
                knights from your own house."
            }
        ), 400

    stat.gossip_target_id = target.id
    db.session.commit()

    return jsonify(
        {
            "message": f"Combat stats revealed for {target.username}.",
            "target_id": target.id,
            "stats": {
                "strength": target.stats.strength if target.stats else 0,
                "defense": target.stats.defense if target.stats else 0,
                "endurance": target.stats.endurance if target.stats else 0,
            },
        }
    ), 200
