from flask import Blueprint, jsonify

from ..extensions import db
from ..models import Role, User
from .utils import login_required

lords_bp = Blueprint("lords", __name__, url_prefix="/api")


@lords_bp.route("/lords", methods=["GET"])
@login_required
def get_lords(current_user):
    noble_role = Role.query.filter(
        db.func.lower(Role.role_name) == "noble"
    ).first()
    if not noble_role:
        return jsonify([]), 200

    lords = User.query.filter(
        User.role_id == noble_role.id, User.nightwatch.isnot(True)
    ).all()
    return jsonify(
        [
            {
                "id": lord.id,
                "username": lord.username,
                "role": lord.role.role_name,
                "house_id": lord.house_id,
                "photo_url": lord.photo_url,
                "stats": None,
            }
            for lord in lords
        ]
    ), 200


@lords_bp.route("/nightwatch/<int:target_id>", methods=["POST"])
@login_required
def ban_with_nightwatch(current_user, target_id):
    target = User.query.get(target_id)
    if not target:
        return jsonify({"error": "Can't find offender"}), 404

    if target.id == current_user.id:
        return jsonify({"error": "Can't ban yourself"}), 400

    if not target.role or not current_user.role:
        return jsonify({"error": "Can't detect your highness"}), 400

    if current_user.role.role_name.lower() != "noble":
        return jsonify(
            {"error": "Only lords can send someone to the Night's Watch"}
        ), 403

    target_role = target.role.role_name.lower()

    if target_role in ("noble", "knight"):
        if (
            current_user.house_id
            and target.house_id
            and current_user.house_id == target.house_id
        ):
            target.nightwatch = True
            target.house_id = None
            db.session.commit()
            return jsonify(
                {"message": f"{target_role.capitalize()} was banned"}
            ), 200
        return jsonify(
            {"error": f"Can't ban {target_role} from another house"}
        ), 403
    target.nightwatch = True
    db.session.commit()
    return jsonify({"message": "Commonfolk was banned"}), 200
