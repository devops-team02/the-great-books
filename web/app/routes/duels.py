import random

from flask import Blueprint, jsonify, request

from ..extensions import db
from ..models import (
    Duel,
    KnightEquipment,
    Notification,
    Participant,
    ShopItem,
    Stat,
    Tournament,
    User,
)
from .utils import login_required

duels_bp = Blueprint("duels", __name__, url_prefix="/api")

WEIGHTS = {
    "joust": (1.5, 1.0, 0.5),
    "melee": (1.2, 1.3, 0.5),
    "archery": (1.0, 0.5, 1.5),
}

DUEL_WIN_GOLD = 80
DUEL_LOSS_GOLD = 20
TOURNAMENT_WIN_GOLD = 100
TOURNAMENT_PARTICIPATION_GOLD = 30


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


def get_stats(k):
    if not k.stats:
        k.stats = Stat(
            user_id=k.id,
            strength=10,
            defense=10,
            endurance=10,
            victories=0,
            defeats=0,
            gold=500,
        )
        db.session.add(k.stats)
    return k.stats


def calc_power(k, disc):
    s = get_stats(k)
    w1, w2, w3 = WEIGHTS[disc]

    return (
        (s.strength or 0) * w1
        + (s.defense or 0) * w2
        + (s.endurance or 0) * w3
    )


def play_duel(k1, k2, disc, weapon="", armor="", tournament_id=None):
    p1, p2 = calc_power(k1, disc), calc_power(k2, disc)
    s1 = s2 = 0.0
    while round(s1, 2) == round(s2, 2):
        s1 = float(random.randint(1, 6) * p1)
        s2 = float(random.randint(1, 6) * p2)

    winner, loser = (k1, k2) if s1 > s2 else (k2, k1)
    ws, ls = get_stats(winner), get_stats(loser)
    ws.victories = (ws.victories or 0) + 1
    ls.defeats = (ls.defeats or 0) + 1

    duel = Duel(
        challenger_id=k1.id,
        opponent_id=k2.id,
        winner_id=winner.id,
        discipline=disc,
        weapon=weapon,
        armor=armor,
        tournament_id=tournament_id,
    )
    db.session.add(duel)
    if tournament_id is None:
        ws.gold = (ws.gold or 0) + DUEL_WIN_GOLD
        ls.gold = (ls.gold or 0) + DUEL_LOSS_GOLD
        db.session.flush()
        db.session.add(
            Notification(
                receiver_id=k2.id,
                type="duel_invite",
                entity_id=duel.id,
                payload={"challenger": k1.username, "discipline": disc},
            )
        )
        db.session.add(
            Notification(
                receiver_id=winner.id,
                type="duel_result",
                entity_id=duel.id,
                payload={
                    "opponent": loser.username,
                    "discipline": disc,
                    "won": True,
                    "reward": f"+{DUEL_WIN_GOLD} Gold",
                },
            )
        )
        db.session.add(
            Notification(
                receiver_id=loser.id,
                type="duel_result",
                entity_id=duel.id,
                payload={
                    "opponent": winner.username,
                    "discipline": disc,
                    "won": False,
                    "reward": f"+{DUEL_LOSS_GOLD} Gold",
                },
            )
        )
    return winner


@duels_bp.route("/duels", methods=["GET"])
@login_required
def get_duels(current_user):
    duels = Duel.query.order_by(Duel.id.desc()).limit(10).all()
    result = []
    for d in duels:
        if d.tournament_id:
            p1 = Participant.query.filter_by(
                tournament_id=d.tournament_id, knight_id=d.challenger_id
            ).first()
            p2 = Participant.query.filter_by(
                tournament_id=d.tournament_id, knight_id=d.opponent_id
            ).first()
            c_weapon = (p1.weapon if p1 else d.weapon) or ""
            c_armor = (p1.armor if p1 else d.armor) or ""
            o_weapon = (p2.weapon if p2 else "") or ""
            o_armor = (p2.armor if p2 else "") or ""
        else:
            c_weapon = d.weapon or ""
            c_armor = d.armor or ""
            o_weapon, o_armor = _get_equipped_gear(d.opponent_id)

        result.append(
            {
                "challenger": d.challenger.username,
                "challenger_weapon": c_weapon,
                "challenger_armor": c_armor,
                "opponent": d.opponent.username,
                "opponent_weapon": o_weapon,
                "opponent_armor": o_armor,
                "winner": d.winner.username,
                "discipline": d.discipline,
                "weapon": c_weapon,
                "armor": c_armor,
            }
        )
    return jsonify(result), 200


@duels_bp.route("/duels", methods=["POST"])
@login_required
def create_duel(current_user):
    role = current_user.role.role_name.lower() if current_user.role else ""
    if role != "knight":
        return jsonify({"error": "Only knights can challenge to a duel"}), 403

    data = request.get_json() or {}
    disc = data.get("discipline", "").lower()
    weapon = str(data.get("weapon", "")).strip()
    armor = str(data.get("armor", "")).strip()
    opp = User.query.get(data.get("opponent_id"))
    opp_role = opp.role.role_name.lower() if (opp and opp.role) else ""

    if not opp or opp_role != "knight" or opp.id == current_user.id:
        return jsonify({"error": "Invalid opponent"}), 400

    if disc not in WEIGHTS or not weapon or not armor:
        return jsonify({"error": "Select discipline, weapon and armor"}), 400

    winner = play_duel(current_user, opp, disc, weapon, armor)
    db.session.commit()
    earned = DUEL_WIN_GOLD if winner.id == current_user.id else DUEL_LOSS_GOLD
    return jsonify(
        {
            "message": (
                f"{winner.username} won in {disc}! You earned +{earned} Gold."
            ),
            "gold": get_stats(current_user).gold,
        }
    ), 201


@duels_bp.route("/tournaments/<int:tournament_id>/run", methods=["POST"])
@login_required
def run_tournament(current_user, tournament_id):
    t = Tournament.query.get(tournament_id)
    if not t:
        return jsonify({"error": "Tournament not found"}), 404
    if t.lord_id != current_user.id:
        return jsonify(
            {"error": "Only the tournament creator can start it"}
        ), 403
    already_run = Duel.query.filter_by(tournament_id=t.id).first()
    if len(t.participants) < 2 or already_run:
        return jsonify({"error": "Cannot run tournament"}), 400

    knights = [p.knight for p in t.participants]
    info = {p.knight_id: p for p in t.participants}
    matches = []

    while len(knights) > 1:
        next_round = []
        bye = None

        if len(knights) % 2 == 1:
            best = 0
            for i in range(1, len(knights)):
                p_curr = calc_power(knights[i], info[knights[i].id].discipline)
                p_best = calc_power(
                    knights[best], info[knights[best].id].discipline
                )
                if p_curr > p_best:
                    best = i
            bye = knights.pop(best)

        for i in range(0, len(knights), 2):
            k1, k2 = knights[i], knights[i + 1]
            p1, p2 = info[k1.id], info[k2.id]
            w = play_duel(
                k1, k2, p1.discipline, p1.weapon or "", p1.armor or "", t.id
            )
            next_round.append(w)
            matches.append(
                {
                    "match": len(matches) + 1,
                    "knight1": k1.username,
                    "knight1_weapon": p1.weapon or "",
                    "knight1_armor": p1.armor or "",
                    "knight2": k2.username,
                    "knight2_weapon": p2.weapon or "",
                    "knight2_armor": p2.armor or "",
                    "discipline": p1.discipline,
                    "weapon": p1.weapon or "",
                    "armor": p1.armor or "",
                    "winner": w.username,
                }
            )

        if bye:
            next_round.append(bye)
            matches.append({"bye": bye.username})

        knights = next_round

    champion = knights[0]
    champ_stats = get_stats(champion)
    champ_stats.gold = (champ_stats.gold or 0) + TOURNAMENT_WIN_GOLD
    db.session.add(
        Notification(
            receiver_id=champion.id,
            type="tournament_result",
            entity_id=t.id,
            payload={
                "tournament": t.tournament_date,
                "reward": (
                    f"+{TOURNAMENT_WIN_GOLD} Gold (Tournament Champion)"
                ),
            },
        )
    )

    for p in t.participants:
        if not p.knight or p.knight.id == champion.id:
            continue
        p_stats = get_stats(p.knight)
        p_stats.gold = (p_stats.gold or 0) + TOURNAMENT_PARTICIPATION_GOLD
        db.session.add(
            Notification(
                receiver_id=p.knight.id,
                type="tournament_result",
                entity_id=t.id,
                payload={
                    "tournament": t.tournament_date,
                    "reward": f"+{TOURNAMENT_PARTICIPATION_GOLD} Gold",
                },
            )
        )

    db.session.commit()
    return jsonify({"winner": champion.username, "matches": matches}), 200
