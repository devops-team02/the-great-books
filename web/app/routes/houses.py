from datetime import datetime, timedelta

from flask import Blueprint, jsonify, request

from ..extensions import db
from ..models import Approval, House, Notification, Requests, Role, User
from .utils import check_expired_requests, login_required

houses_bp = Blueprint("houses", __name__, url_prefix="/api")


@houses_bp.route("/houses", methods=["GET"])
def get_houses():
    houses = House.query.all()
    result = []
    for h in houses:
        result.append(
            {
                "id": h.id,
                "name": h.name,
                "motto": h.motto,
                "owner_id": h.owner_id,
                "approved": h.approved,
            }
        )
    return jsonify(result), 200


@houses_bp.route("/houses", methods=["POST"])
@login_required
def create_house(current_user):
    role_name = (
        current_user.role.role_name.lower() if current_user.role else ""
    )
    if role_name != "noble":
        return jsonify({"error": "Only lords can create a Great House"}), 403
    if current_user.house_id is not None:
        return jsonify({"error": "You already belong to a Great House"}), 400

    data = request.get_json() or {}
    name = str(data.get("name", "")).strip()
    motto = str(data.get("motto", "")).strip()
    if len(name) < 5 or len(name) > 20:
        return jsonify(
            {"error": "House name must be between 5 and 20 characters"}
        ), 400
    if len(motto) < 5 or len(motto) > 30:
        return jsonify(
            {"error": "Motto must be between 5 and 30 characters"}
        ), 400
    if House.query.filter_by(name=name).first():
        return jsonify({"error": "A house with this name already exists"}), 409

    approve = (House.query.filter_by(approved=True).count() <= 5)

    house = House(name=name,
                  motto=motto,
                  owner_id=current_user.id,
                  approved=approve)
    db.session.add(house)
    db.session.flush()
    current_user.house_id = house.id
    if not approve:
        lords = User.query.join(Role).filter(
            User.id != current_user.id,
            db.func.lower(Role.role_name) == "noble",
        ).all()
        for lord in lords:
            db.session.add(Notification(
                receiver_id=lord.id,
                type="house_ownership_req",
                entity_id=house.id,
                payload={
                    "username": current_user.username,
                    "house_name": house.name,
                },
            ))
    db.session.commit()

    return jsonify(
        {
            "message": f"House {house.name} created successfully",
            "house": {
                "id": house.id,
                "name": house.name,
                "motto": house.motto,
                "owner_id": house.owner_id,
                "approved": house.approved,
            },
        }
    ), 201


@houses_bp.route("/houses/<int:house_id>/members", methods=["GET"])
@login_required
def get_house_members(current_user, house_id):
    if current_user.house_id != house_id:
        return jsonify(
            {
                "error": "Access denied. \
                You can only view members of your own house."
            }
        ), 403

    members = User.query.filter_by(house_id=house_id).all()
    result = []
    for m in members:
        result.append(
            {
                "id": m.id,
                "username": m.username,
                "role": m.role.role_name,
                "stats": {
                    "strength": m.stats.strength if m.stats else 0,
                    "defense": m.stats.defense if m.stats else 0,
                    "endurance": m.stats.endurance if m.stats else 0,
                },
            }
        )
    return jsonify(result), 200


@houses_bp.route("/houses/<int:house_id>", methods=["GET"])
@login_required
def get_house(current_user, house_id):
    house = House.query.get(house_id)
    if not house:
        return jsonify({"error": "House not found"}), 404
    return jsonify(
        {
            "id": house.id,
            "name": house.name,
            "motto": house.motto,
            "owner_id": house.owner_id,
            "approved": house.approved,
        }
    ), 200


@houses_bp.route("/house", methods=["GET"])
@login_required
def get_my_house(current_user):
    if not current_user.house_id:
        return jsonify({"error": "You are not sworn to any house"}), 404
    house = House.query.get(current_user.house_id)
    if not house:
        return jsonify({"error": "House not found"}), 404
    return jsonify(
        {
            "id": house.id,
            "name": house.name,
            "motto": house.motto,
            "owner_id": house.owner_id,
            "approved": house.approved,
        }
    ), 200


@houses_bp.route("/house/leave", methods=["POST"])
@login_required
def leave_house(current_user):
    if not current_user.house_id:
        return jsonify({"error": "You are not sworn to any house"}), 400

    if current_user.id == House.query.get(current_user.house_id).owner_id:
        return jsonify({
            "error": "You cannot leave the house as you are the owner."
        }), 400

    current_user.house_id = None
    current_user.is_white_knight = False
    db.session.commit()

    return jsonify(
        {
            "message": "You have renounced your allegiance \
            and left the house successfully.",
            "user": {
                "id": current_user.id,
                "username": current_user.username,
                "house_id": None,
            },
        }
    ), 200

@houses_bp.route("/house/", methods=["DELETE"])
@login_required
def delete_house(current_user):
    if not current_user.house_id:
        return jsonify({"error": "You are not sworn to any house"}), 400

    current_house = House.query.get(current_user.house_id)

    if current_user.id != current_house.owner_id:
        return jsonify({
            "error": "You need to be the owner of this house to delete it."
        }), 403

    User.query.filter_by(id=current_user.id).update({
        "house_id": None,
        "is_white_knight": False
    })

    db.session.delete(current_house)
    db.session.commit()

    return jsonify(
        {
            "message": "You have successfully deleted the house.",
        }
    ), 200


@houses_bp.route("/houses/<int:house_id>", methods=["PUT", "PATCH"])
@login_required
def update_house(current_user, house_id):
    house = House.query.get(house_id)
    if not house:
        return jsonify({"error": "House not found"}), 404

    user_role = (
        current_user.role.role_name.lower() if current_user.role else ""
    )
    is_house_lord = user_role == "noble"

    if current_user.house_id != house_id or not is_house_lord:
        return jsonify(
            {
                "error": "Access denied. Only lords of this \
                house can edit its info."
            }
        ), 403

    data = request.get_json() or {}

    if "name" in data:
        new_name = str(data["name"]).strip()
        if not new_name:
            return jsonify({"error": "House name cannot be empty"}), 400
        if len(new_name) < 5 or len(new_name) > 20:
            return jsonify(
                {"error": "House name must be between 5 and 20 characters"}
            ), 400
        existing = House.query.filter(
            House.name == new_name, House.id != house_id
        ).first()
        if existing:
            return jsonify(
                {"error": "A house with this name already exists"}
            ), 409
        house.name = new_name

    if "motto" in data:
        new_motto = str(data["motto"]).strip()
        if not new_motto:
            return jsonify({"error": "House motto cannot be empty"}), 400
        if len(new_motto) < 5 or len(new_motto) > 30:
            return jsonify(
                {"error": "Motto must be between 5 and 30 characters"}
            ), 400
        house.motto = new_motto

    db.session.commit()

    return jsonify(
        {
            "message": "House info updated successfully",
            "house": {
                "id": house.id,
                "name": house.name,
                "motto": house.motto,
            },
        }
    ), 200


@houses_bp.route(
    "/houses/<int:house_id>/kick/<int:target_id>", methods=["POST"]
)
@login_required
def kick_from_house(current_user, house_id, target_id):
    if not current_user.role or current_user.role.role_name.lower() != "noble":
        return jsonify(
            {"error": "Only lords can kick members from a house"}
        ), 403

    if current_user.house_id != house_id:
        return jsonify(
            {"error": "Access denied. You can only manage your own house"}
        ), 403

    if current_user.id == target_id:
        return jsonify(
            {"error": "You cannot kick yourself from your own house"}
        ), 400

    if target_id == House.query.get(house_id).owner_id:
        return jsonify(
            {"error": "You cannot kick the owner of the house"}
        ), 400

    target = User.query.get(target_id)
    if not target or target.house_id != house_id:
        return jsonify({"error": "Member not found in this house"}), 404

    target.house_id = None
    target.is_white_knight = False
    db.session.commit()

    return jsonify(
        {"message": f"{target.username} was cast out of House."}
    ), 200


@houses_bp.route("/houses/<int:house_id>/request", methods=["POST"])
@login_required
def create_join_request(current_user, house_id):
    check_expired_requests()

    role_name = (
        current_user.role.role_name.lower() if current_user.role else ""
    )
    if role_name == "commonfolk":
        return jsonify({"error": "Commonfolk cannot send join requests"}), 403

    if current_user.house_id is not None:
        return jsonify({"error": "You are already sworn to a house"}), 400

    if current_user.is_white_knight:
        return jsonify(
            {"error": "White Knights cannot join a Great House"}
        ), 400

    house = House.query.get(house_id)
    if not house:
        return jsonify({"error": "House not found"}), 404

    if (not house.approved):
        return jsonify({
            "error": "You cannot send a join request to an unapproved house"
        }), 400

    existing = Requests.query.filter_by(user_id=current_user.id).first()
    if existing:
        return jsonify(
            {"error": "You already have an active join request"}
        ), 409

    new_req = Requests(
        user_id=current_user.id,
        house_id=house_id,
        expires_at=datetime.now() + timedelta(hours=24),
    )
    db.session.add(new_req)
    db.session.flush()
    lords = User.query.join(Role).filter(
        User.house_id == house_id, db.func.lower(Role.role_name) == "noble"
    ).all()
    for lord in lords:
       db.session.add(Notification(
        receiver_id=house.owner_id,
        type="house_join_req",
        entity_id=new_req.id,
        payload={
            "username": current_user.username,
            "house_name": house.name,
        },
    ))
    db.session.commit()

    return jsonify(
        {"message": f"Join request sent to House {house.name}"}
    ), 201


@houses_bp.route("/houses/<int:house_id>/requests", methods=["GET"])
@login_required
def get_house_requests(current_user, house_id):
    check_expired_requests()

    role_name = (
        current_user.role.role_name.lower() if current_user.role else ""
    )
    if current_user.house_id != house_id or role_name != "noble":
        return jsonify({"error": "Access denied"}), 403

    reqs = Requests.query.filter_by(house_id=house_id).all()
    result = []
    for r in reqs:
        result.append(
            {
                "id": r.id,
                "user_id": r.user.id,
                "username": r.user.username,
                "role": r.user.role.role_name if r.user.role else "",
                "photo_url": r.user.photo_url,
                "expires_at": r.expires_at.isoformat(),
                "stats": {
                    "strength": r.user.stats.strength,
                    "defense": r.user.stats.defense,
                    "endurance": r.user.stats.endurance,
                }
                if r.user.stats
                else None,
            }
        )
    return jsonify(result), 200


@houses_bp.route("/requests/<int:req_id>/accept", methods=["POST"])
@login_required
def accept_join_request(current_user, req_id):
    check_expired_requests()

    req = Requests.query.get(req_id)
    if not req:
        return jsonify({"error": "Request not found or expired"}), 404

    role_name = (
        current_user.role.role_name.lower() if current_user.role else ""
    )
    if role_name != "noble" or current_user.house_id != req.house_id:
        return jsonify({"error": "Access denied"}), 403

    req.user.house_id = req.house_id
    req.user.is_white_knight = False
    db.session.delete(req)
    db.session.commit()

    return jsonify(
        {"message": f"{req.user.username} accepted into the house"}
    ), 200


@houses_bp.route("/requests/<int:req_id>/reject", methods=["POST"])
@login_required
def reject_join_request(current_user, req_id):
    req = Requests.query.get(req_id)
    if not req:
        return jsonify({"error": "Request not found"}), 404

    role_name = (
        current_user.role.role_name.lower() if current_user.role else ""
    )
    if role_name != "noble" or current_user.house_id != req.house_id:
        return jsonify({"error": "Access denied"}), 403

    username = req.user.username
    db.session.delete(req)
    db.session.commit()

    return jsonify({"message": f"Request from {username} rejected"}), 200


@houses_bp.route("/requests/<int:req_id>/imposter", methods=["POST"])
@login_required
def mark_request_imposter(current_user, req_id):
    req = Requests.query.get(req_id)
    if not req:
        return jsonify({"error": "Request not found"}), 404

    role_name = (
        current_user.role.role_name.lower() if current_user.role else ""
    )
    if role_name != "noble" or current_user.house_id != req.house_id:
        return jsonify({"error": "Access denied"}), 403

    username = req.user.username
    req.user.nightwatch = True
    req.user.house_id = None
    db.session.delete(req)
    db.session.commit()

    return jsonify(
        {
            "message": f"{username} marked as imposter and \
            banished to the Night's Watch"
        }
    ), 200

@houses_bp.route("/houses/<int:house_id>/approvals", methods=["GET"])
def get_house_approvals(house_id):

    approvals = Approval.query.filter_by(house_id=house_id).all()
    result = []
    for a in approvals:
        result.append(
            {
                'id': a.id,
                'house_id': a.house_id,
                'user_id': a.user_id,
                'approved_at': a.approved_at.isoformat(),
            }
        )
    return jsonify(result), 200

@houses_bp.route("/houses/<int:house_id>/approval", methods=["POST"])
@login_required
def create_approval(current_user, house_id):

    role_name = (
        current_user.role.role_name.lower() if current_user.role else ""
    )
    if role_name != "noble":
        return jsonify({"error": "Only Nobles can approve"}), 403

    if current_user.house_id is None:
        return jsonify({
            "error": "You need sworn to any house to approve"
        }), 403

    house = House.query.get(house_id)
    if not house:
        return jsonify({"error": "House not found"}), 404

    if current_user.id == house.owner_id:
        return jsonify({"error": "You cannot approve your own house"}), 403

    existing = Approval.query.filter_by(user_id=current_user.id).first()
    if existing:
        return jsonify(
            {"error": "You approved this ownership already"}
        ), 409

    new_req = Approval(
        user_id=current_user.id,
        house_id=house_id,
        approved_at=datetime.now(),
    )
    db.session.add(new_req)
    if Approval.query.filter_by(house_id=house_id).count() >= 3:
        house.approved = True

    db.session.commit()

    return jsonify(
        {"message": f"Approved owner ship of {house.name} house"}
    ), 201
