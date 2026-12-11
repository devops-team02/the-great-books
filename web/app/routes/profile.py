import os
import secrets
from datetime import datetime, timedelta

from flask import Blueprint, jsonify, request
from werkzeug.security import check_password_hash, generate_password_hash

from ..extensions import db
from ..models import (
    Approval,
    Duel,
    House,
    KnightEquipment,
    Participant,
    Requests,
    Role,
    ShopItem,
    Stat,
    Tournament,
    User,
)
from .utils import check_expired_requests, login_required, save_uploaded_photo

profile_bp = Blueprint("profile", __name__, url_prefix="/api")


def _get_equipped_gear(user_id):
    rows = KnightEquipment.query.filter_by(
        user_id=user_id, is_equipped=True
    ).all()
    weapon = ""
    armor = ""
    for row in rows:
        shop_item = row.shop_item
        if not shop_item and str(row.item_key).isdigit():
            shop_item = ShopItem.query.get(int(row.item_key))
        if not shop_item:
            continue
        if row.category == "weapon":
            weapon = shop_item.name
        elif row.category == "armor":
            armor = shop_item.name
    return weapon, armor


@profile_bp.route("/health", methods=["GET"])
def health_check():
    return jsonify({"status": "ok", "service": "the-great-books-web"}), 200


@profile_bp.route("/roles", methods=["GET"])
def get_roles():
    roles = Role.query.all()
    return jsonify(
        [{"id": r.id, "role_name": r.role_name} for r in roles]
    ), 200


@profile_bp.route("/me", methods=["GET"])
@login_required
def get_me(current_user):
    check_expired_requests()
    role_name = (
        current_user.role.role_name.lower() if current_user.role else ""
    )
    is_knight = role_name == "knight"
    active_req = Requests.query.filter_by(user_id=current_user.id).first()
    active_approval = Approval.query.filter_by(user_id=current_user.id).all()
    duels = Duel.query.filter(
        (Duel.challenger_id == current_user.id)
        | (Duel.opponent_id == current_user.id)
    ).all()
    duel_history = []
    for d in duels:
        is_challenger = d.challenger_id == current_user.id
        other = d.opponent if is_challenger else d.challenger
        tournament_name = None
        if d.tournament_id:
            t_obj = Tournament.query.get(d.tournament_id)
            tournament_name = (
                t_obj.tournament_date
                if t_obj
                else f"Tournament #{d.tournament_id}"
            )
            my_p = Participant.query.filter_by(
                tournament_id=d.tournament_id, knight_id=current_user.id
            ).first()
            other_p = Participant.query.filter_by(
                tournament_id=d.tournament_id, knight_id=other.id
            ).first()
            my_weapon = (my_p.weapon if my_p else d.weapon) or ""
            my_armor = (my_p.armor if my_p else d.armor) or ""
            opp_weapon = (other_p.weapon if other_p else "") or ""
            opp_armor = (other_p.armor if other_p else "") or ""
        else:
            if is_challenger:
                my_weapon = d.weapon or ""
                my_armor = d.armor or ""
                opp_weapon, opp_armor = _get_equipped_gear(other.id)
            else:
                my_weapon, my_armor = _get_equipped_gear(current_user.id)
                opp_weapon = d.weapon or ""
                opp_armor = d.armor or ""

        duel_history.append(
            {
                "opponent": other.username,
                "discipline": d.discipline,
                "my_weapon": my_weapon,
                "my_armor": my_armor,
                "opponent_weapon": opp_weapon,
                "opponent_armor": opp_armor,
                "weapon": my_weapon,
                "armor": my_armor,
                "result": "Win" if d.winner_id == current_user.id else "Loss",
                "tournament_id": d.tournament_id,
                "tournament_name": tournament_name,
            }
        )
    approvals = []
    for a in active_approval:
        approvals.append(
            {
                "house_id": a.house_id,
                "approved_at": a.approved_at.isoformat(),
            }
        )

    equipment = KnightEquipment.query.filter_by(
        user_id=current_user.id,
        is_equipped=True
    ).all()
    inventory = []
    for item in equipment:
        shop_item = item.shop_item
        if not shop_item and str(item.item_key).isdigit():
            shop_item = ShopItem.query.get(int(item.item_key))
        if not shop_item:
            continue
        inventory.append({
            "item_key": shop_item.item_key,
            "name": shop_item.name,
            "category": shop_item.category,
            "description": shop_item.description,
            "is_equipped": True,
        })

    return jsonify(
        {
            "id": current_user.id,
            "username": current_user.username,
            "role": current_user.role.role_name,
            "house_id": current_user.house_id,
            "pending_request_house_id": active_req.house_id
            if active_req
            else None,
            "photo_url": current_user.photo_url,
            "is_white_knight": current_user.is_white_knight,
            "stats": {
                "strength": current_user.stats.strength
                if current_user.stats
                else 0,
                "defense": current_user.stats.defense
                if current_user.stats
                else 0,
                "endurance": current_user.stats.endurance
                if current_user.stats
                else 0,
            },
            "gossip_key": current_user.stats.key
            if (is_knight and current_user.stats)
            else None,
            "next_key": current_user.stats.next_key.isoformat()
            if (
                is_knight
                and current_user.stats
                and current_user.stats.next_key
            )
            else None,
            "gossip_target_id": current_user.stats.gossip_target_id
            if (is_knight and current_user.stats)
            else None,
            "victories": current_user.stats.victories
            if current_user.stats
            else 0,
            "defeats": current_user.stats.defeats
            if current_user.stats
            else 0,
            "duels": duel_history,
            "approvals": approvals,
            "inventory": inventory,
        }
    ), 200


@profile_bp.route("/me", methods=["PUT", "PATCH"])
@login_required
def update_me(current_user):
    is_multipart = (
        request.content_type and "multipart/form-data" in request.content_type
    )
    data = request.form if is_multipart else (request.get_json() or {})

    if "username" in data:
        new_username = str(data["username"]).strip()
        if not new_username:
            return jsonify({"error": "Username cannot be empty"}), 400
        if len(new_username) < 5 or len(new_username) > 20:
            return jsonify(
                {"error": "Username must be between 5 and 20 characters long"}
            ), 400
        existing = User.query.filter(
            User.username == new_username, User.id != current_user.id
        ).first()
        if existing:
            return jsonify({"error": "Username already taken"}), 409
        current_user.username = new_username

    if "house_id" in data:
        if (
            not current_user.role
            or current_user.role.role_name.lower() != "noble"
        ):
            return jsonify(
                {"error": "Only Nobles can choose or change their Sworn House"}
            ), 403

        raw_house = data.get("house_id")
        if raw_house is None or str(raw_house).strip() == "":
            current_user.house_id = None
        else:
            try:
                house_id_int = int(raw_house)
            except (ValueError, TypeError):
                return jsonify({"error": "Invalid house_id"}), 400
            house = House.query.get(house_id_int)
            if not house:
                return jsonify({"error": "Invalid house_id"}), 400
            current_user.house_id = house.id
            current_user.is_white_knight = False

    photo_file = request.files.get("photo") if is_multipart else None
    if photo_file and photo_file.filename:
        allowed_exts = {"png", "jpg", "jpeg", "webp"}
        ext = (
            photo_file.filename.rsplit(".", 1)[-1].lower()
            if "." in photo_file.filename
            else ""
        )
        if ext not in allowed_exts:
            return jsonify(
                {"error": "Invalid format. Please choose PNG, JPG, or WEBP."}
            ), 400

        photo_file.seek(0, os.SEEK_END)
        file_size = photo_file.tell()
        photo_file.seek(0)
        if file_size > 5 * 1024 * 1024:
            return jsonify(
                {"error": "Image is too large. Maximum size is 5 MB."}
            ), 400

        encoded_url = save_uploaded_photo(
            photo_file, current_user.id
        )
        if not encoded_url:
            return jsonify({"error": "Failed to process uploaded image."}), 400
        current_user.photo_url = encoded_url
    elif str(data.get("remove_photo", "")).lower() in ("1", "true"):
        current_user.photo_url = None

    if data.get("new_password"):
        current_password = data.get("current_password", "")
        new_password = str(data["new_password"])
        if not current_password or not check_password_hash(
            current_user.password, current_password
        ):
            return jsonify({"error": "Current password is incorrect"}), 400
        if len(new_password) < 8 or len(new_password) > 20:
            return jsonify(
                {
                    "error": "New password must be between \
                    8 and 20 characters long"
                }
            ), 400
        current_user.password = generate_password_hash(new_password)

    db.session.commit()

    return jsonify(
        {
            "message": "Profile updated successfully",
            "user": {
                "id": current_user.id,
                "username": current_user.username,
                "role": current_user.role.role_name,
                "house_id": current_user.house_id,
                "photo_url": current_user.photo_url,
                "is_white_knight": current_user.is_white_knight,
            },
        }
    ), 200


@profile_bp.route("/me/gossip-key", methods=["POST"])
@login_required
def update_gossip_key(current_user):
    role_name = (
        current_user.role.role_name.lower() if current_user.role else ""
    )
    if role_name != "knight":
        return jsonify(
            {"error": "Only knights can generate a gossip key."}
        ), 403

    stat = current_user.stats
    if not stat:
        stat = Stat(user_id=current_user.id)
        db.session.add(stat)

    now = datetime.now()
    if stat.next_key and now < stat.next_key:
        remaining = stat.next_key - now
        hours, remainder = divmod(int(remaining.total_seconds()), 3600)
        minutes = remainder // 60
        return jsonify(
            {
                "error": f"Key cannot be updated yet. \
                Try again in {hours}h {minutes}m.",
                "next_key": stat.next_key.isoformat(),
            }
        ), 429

    stat.key = secrets.token_hex(8)
    stat.next_key = now + timedelta(days=1)
    stat.gossip_target_id = None
    db.session.commit()

    return jsonify(
        {
            "message": "Gossip key updated",
            "gossip_key": stat.key,
            "next_key": stat.next_key.isoformat(),
        }
    ), 200
