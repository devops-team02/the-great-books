from flask import Blueprint, jsonify

from ..extensions import db
from ..models import Notification
from .utils import login_required

notifications_bp = Blueprint("notifications", __name__, url_prefix="/api")


@notifications_bp.route("/notifications", methods=["GET"])
@login_required
def get_notifications(current_user):
    items = (
        Notification.query.filter_by(receiver_id=current_user.id)
        .order_by(Notification.id.desc())
        .all()
    )
    return jsonify(
        [
            {
                "id": n.id,
                "receiver_id": n.receiver_id,
                "type": n.type,
                "entity_id": n.entity_id,
                "payload": n.payload,
            }
            for n in items
        ]
    ), 200


@notifications_bp.route("/notifications", methods=["DELETE"])
@login_required
def clear_notifications(current_user):
    Notification.query.filter_by(receiver_id=current_user.id).delete()
    db.session.commit()
    return jsonify({"message": "Inbox cleared"}), 200
