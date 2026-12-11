from datetime import datetime, timezone

from flask import Blueprint, jsonify, request

from ..extensions import db
from ..models import Duel, KnightEquipment, Participant, ShopItem, Tournament
from .utils import login_required

tournaments_bp = Blueprint(
    "tournaments", __name__, url_prefix="/api/tournaments"
)


def _utc_now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _get_equipped_gear(user_id):
    equipped_rows = KnightEquipment.query.filter_by(
        user_id=user_id, is_equipped=True
    ).all()
    weapon_name = None
    armor_name = None
    for row in equipped_rows:
        shop_item = row.shop_item
        if not shop_item and str(row.item_key).isdigit():
            shop_item = ShopItem.query.get(int(row.item_key))
        if not shop_item:
            continue
        if row.category == "weapon":
            weapon_name = shop_item.name
        elif row.category == "armor":
            armor_name = shop_item.name
    return weapon_name, armor_name


@tournaments_bp.route("", methods=["GET"])
@login_required
def get_tournaments(current_user):
    now = _utc_now()
    tournaments = Tournament.query.order_by(Tournament.start_date.desc()).all()
    result = []
    for t in tournaments:
        lord_house_name = (
            t.lord.house.name if (t.lord and t.lord.house) else None
        )
        result.append(
            {
                "id": t.id,
                "tournament_date": t.tournament_date,
                "max_participants": t.max_participants,
                "start_date": t.start_date.isoformat(),
                "end_date": t.end_date.isoformat(),
                "participants_count": len(t.participants),
                "is_started": now >= t.start_date,
                "is_ended": now >= t.end_date,
                "lord": {
                    "id": t.lord.id if t.lord else None,
                    "username": t.lord.username if t.lord else "Unknown",
                    "house_name": lord_house_name,
                },
            }
        )

    return jsonify(result), 200


@tournaments_bp.route("", methods=["POST"])
@login_required
def create_tournament(current_user):
    role_name = (
        current_user.role.role_name.lower() if current_user.role else ""
    )
    if role_name != "noble":
        return jsonify({"error": "Only lords can create tournaments"}), 403

    data = request.get_json() or {}
    tournament_date = str(data.get("tournament_date", "")).strip()
    max_participants_raw = data.get("max_participants")
    start_date_raw = str(data.get("start_date", "")).strip()
    end_date_raw = str(data.get("end_date", "")).strip()

    if (
        not tournament_date
        or max_participants_raw is None
        or not start_date_raw
        or not end_date_raw
    ):
        return jsonify({"error": "All fields are required"}), 400

    if len(tournament_date) > 30:
        return jsonify(
            {"error": "Tournament date/title must be 30 characters or fewer"}
        ), 400

    try:
        max_participants = int(max_participants_raw)
    except (ValueError, TypeError):
        return jsonify({"error": "max_participants must be a number"}), 400

    if max_participants <= 0:
        return jsonify(
            {"error": "max_participants must be greater than 0"}
        ), 400

    try:
        start_date = datetime.fromisoformat(start_date_raw.replace("Z", ""))
        end_date = datetime.fromisoformat(end_date_raw.replace("Z", ""))
    except ValueError:
        return jsonify({"error": "Invalid date format"}), 400

    now = _utc_now()
    if start_date >= end_date:
        return jsonify({"error": "Start date must be before end date"}), 400

    if end_date <= now:
        return jsonify({"error": "End date must be in the future"}), 400

    tournament = Tournament(
        lord_id=current_user.id,
        tournament_date=tournament_date,
        max_participants=max_participants,
        start_date=start_date,
        end_date=end_date,
    )
    db.session.add(tournament)
    db.session.commit()

    return jsonify(
        {
            "message": "Tournament created successfully",
            "tournament": {
                "id": tournament.id,
                "tournament_date": tournament.tournament_date,
                "max_participants": tournament.max_participants,
                "start_date": tournament.start_date.isoformat(),
                "end_date": tournament.end_date.isoformat(),
            },
        }
    ), 201


@tournaments_bp.route("/<int:tournament_id>", methods=["GET"])
@login_required
def get_tournament_detail(current_user, tournament_id):
    t = Tournament.query.get(tournament_id)
    if not t:
        return jsonify({"error": "Tournament not found"}), 404

    now = _utc_now()
    participants_list = []
    participants_by_user = {}
    for p in t.participants:
        knight = p.knight
        if not knight:
            continue
        participants_by_user[knight.id] = p
        participants_list.append(
            {
                "id": knight.id,
                "username": knight.username,
                "photo_url": knight.photo_url,
                "house_name": knight.house.name if knight.house else None,
                "is_white_knight": knight.is_white_knight,
                "joined_at": p.joined_at.isoformat() if p.joined_at else None,
                "discipline": p.discipline,
                "weapon": p.weapon,
                "armor": p.armor,
            }
        )

    is_joined = any(p.knight_id == current_user.id for p in t.participants)

    duels = Duel.query.filter_by(tournament_id=t.id).all()
    duels_list = []
    for d in duels:
        p1 = participants_by_user.get(d.challenger_id)
        p2 = participants_by_user.get(d.opponent_id)
        duels_list.append(
            {
                "challenger": d.challenger.username,
                "challenger_weapon": (p1.weapon if p1 else d.weapon) or "",
                "challenger_armor": (p1.armor if p1 else d.armor) or "",
                "opponent": d.opponent.username,
                "opponent_weapon": (p2.weapon if p2 else "") or "",
                "opponent_armor": (p2.armor if p2 else "") or "",
                "winner": d.winner.username,
                "discipline": d.discipline,
                "weapon": d.weapon or "",
                "armor": d.armor or "",
            }
        )

    return jsonify(
        {
            "id": t.id,
            "tournament_date": t.tournament_date,
            "max_participants": t.max_participants,
            "start_date": t.start_date.isoformat(),
            "end_date": t.end_date.isoformat(),
            "is_started": now >= t.start_date,
            "is_joined": is_joined,
            "participants_count": len(participants_list),
            "lord": {
                "id": t.lord.id if t.lord else None,
                "username": t.lord.username if t.lord else "Unknown",
                "house_name": t.lord.house.name
                if (t.lord and t.lord.house)
                else None,
            },
            "participants": participants_list,
            "duels": duels_list,
        }
    ), 200


@tournaments_bp.route("/<int:tournament_id>/join", methods=["POST"])
@login_required
def join_tournament(current_user, tournament_id):
    role_name = (
        current_user.role.role_name.lower() if current_user.role else ""
    )
    if role_name != "knight":
        return jsonify({"error": "Only knights can join tournaments"}), 403

    t = Tournament.query.get(tournament_id)
    if not t:
        return jsonify({"error": "Tournament not found"}), 404

    now = _utc_now()
    if now >= t.start_date:
        return jsonify(
            {"error": "Registration for this tournament is closed"}
        ), 400

    if len(t.participants) >= t.max_participants:
        return jsonify({"error": "Tournament is already full"}), 400

    existing = Participant.query.filter_by(
        tournament_id=t.id, knight_id=current_user.id
    ).first()
    if existing:
        return jsonify(
            {"error": "You have already joined this tournament"}
        ), 409

    data = request.get_json() or {}
    discipline = data.get("discipline", "").strip().lower()

    if discipline not in ("joust", "melee", "archery"):
        return jsonify({"error": "Discipline is required"}), 400

    weapon, armor = _get_equipped_gear(current_user.id)

    participant = Participant(
        tournament_id=t.id,
        knight_id=current_user.id,
        discipline=discipline,
        weapon=weapon,
        armor=armor,
    )
    db.session.add(participant)
    db.session.commit()

    return jsonify({"message": "Successfully joined the tournament"}), 201
