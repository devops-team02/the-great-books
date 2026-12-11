from flask import Blueprint, jsonify, request

from ..extensions import db
from ..models import KnightEquipment, ShopItem, Stat
from .utils import login_required

shop_bp = Blueprint("shop", __name__, url_prefix="/api")

MAX_TIER = 3
MAX_STAT_CAP = 20
ALLOWED_STAT_FIELDS = {"strength", "defense", "endurance"}


class ShopError(Exception):
    def __init__(self, message, status_code=400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


@shop_bp.errorhandler(ShopError)
def handle_shop_error(err):
    return jsonify({"error": err.message}), err.status_code


def _is_knight(user):
    return bool(user.role and user.role.role_name.lower() == "knight")


def _require_knight(user):
    if not _is_knight(user):
        raise ShopError("Only knights can interact with the armory", 403)


def _get_or_create_stats(user):
    if not user.stats:
        user.stats = Stat(
            user_id=user.id,
            strength=10,
            defense=10,
            endurance=10,
            victories=0,
            defeats=0,
            gold=500,
        )
        db.session.add(user.stats)
        db.session.commit()
    return user.stats


def _parse_item_key():
    data = request.get_json(silent=True) or {}
    item_key = str(data.get("item_key", "")).strip()
    if not item_key:
        raise ShopError("item_key is required", 400)
    return item_key


def _get_owned_equipment(user_id, item_key):
    item = ShopItem.query.filter_by(item_key=item_key).first()
    if not item:
        raise ShopError("You do not own this item", 404)

    eq = KnightEquipment.query.filter(
        KnightEquipment.user_id == user_id,
        KnightEquipment.item_key.in_([str(item.id), item.id]),
    ).first()
    if not eq:
        raise ShopError("You do not own this item", 404)
    if not eq.shop_item:
        eq.shop_item = item
    return eq


def _change_stat(stat, field_name, delta):
    if field_name not in ALLOWED_STAT_FIELDS or delta == 0:
        return
    current = getattr(stat, field_name) or 0
    setattr(stat, field_name, max(0, min(MAX_STAT_CAP, current + delta)))


def _switch_equipped_item(user_id, stat, target_eq):
    category_items = KnightEquipment.query.filter_by(
        user_id=user_id, category=target_eq.category
    ).all()

    for eq in category_items:
        if eq.id != target_eq.id and eq.is_equipped:
            eq.is_equipped = False
            if eq.shop_item:
                _change_stat(
                    stat,
                    eq.shop_item.stat_field,
                    -(eq.shop_item.stat_bonus * eq.tier),
                )

    if not target_eq.is_equipped:
        target_eq.is_equipped = True
        if target_eq.shop_item:
            _change_stat(
                stat,
                target_eq.shop_item.stat_field,
                target_eq.shop_item.stat_bonus * target_eq.tier,
            )


def _serialize_catalog_item(item, owned_eq):
    is_owned = owned_eq is not None
    return {
        "id": item.id,
        "item_key": item.item_key,
        "name": item.name,
        "category": item.category,
        "description": item.description,
        "base_price": item.base_price,
        "upgrade_cost": item.upgrade_cost,
        "stat_field": item.stat_field,
        "stat_bonus": item.stat_bonus,
        "owned": is_owned,
        "tier": owned_eq.tier if is_owned else 0,
        "max_tier": MAX_TIER,
        "is_equipped": bool(owned_eq.is_equipped) if is_owned else False,
    }


@shop_bp.route("/shop", methods=["GET"])
@login_required
def get_shop(current_user):
    is_knight = _is_knight(current_user)
    stat = _get_or_create_stats(current_user) if is_knight else None

    catalog = ShopItem.query.order_by(ShopItem.id.asc()).all()
    owned_rows = (
        KnightEquipment.query.filter_by(user_id=current_user.id).all()
        if is_knight
        else []
    )
    owned_by_item_id = {str(row.item_key): row for row in owned_rows}

    items_payload = [
        _serialize_catalog_item(item, owned_by_item_id.get(str(item.id)))
        for item in catalog
    ]

    equipped = {
        item["category"]: f"{item['name']} (Tier {item['tier']})"
        for item in items_payload
        if item["is_equipped"]
    }

    return jsonify(
        {
            "is_knight": is_knight,
            "gold": stat.gold if stat else 0,
            "equipped_weapon": equipped.get("weapon"),
            "equipped_armor": equipped.get("armor"),
            "items": items_payload,
        }
    ), 200


@shop_bp.route("/shop/buy", methods=["POST"])
@login_required
def buy_item(current_user):
    _require_knight(current_user)
    item_key = _parse_item_key()

    item = ShopItem.query.filter_by(item_key=item_key).first()
    if not item:
        raise ShopError("Item not found in armory", 404)

    already_owned = KnightEquipment.query.filter(
        KnightEquipment.user_id == current_user.id,
        KnightEquipment.item_key.in_([str(item.id), item.id]),
    ).first()
    if already_owned:
        raise ShopError("You already own this item", 400)

    stat = _get_or_create_stats(current_user)
    if stat.gold < item.base_price:
        raise ShopError("Not enough gold to buy this item", 400)

    stat.gold -= item.base_price
    new_eq = KnightEquipment(
        user_id=current_user.id,
        item_key=item.id,
        category=item.category,
        tier=1,
        is_equipped=False,
    )
    new_eq.shop_item = item
    db.session.add(new_eq)
    db.session.flush()

    _switch_equipped_item(current_user.id, stat, new_eq)
    db.session.commit()

    return jsonify(
        {
            "message": f"Purchased and equipped {item.name}!",
            "gold": stat.gold,
        }
    ), 201


@shop_bp.route("/shop/upgrade", methods=["POST"])
@login_required
def upgrade_item(current_user):
    _require_knight(current_user)
    item_key = _parse_item_key()

    eq = _get_owned_equipment(current_user.id, item_key)
    if eq.tier >= MAX_TIER:
        raise ShopError("Item is already at maximum Tier III", 400)

    item = eq.shop_item
    stat = _get_or_create_stats(current_user)
    if stat.gold < item.upgrade_cost:
        raise ShopError("Not enough gold for upgrade", 400)

    stat.gold -= item.upgrade_cost
    eq.tier += 1

    if eq.is_equipped:
        _change_stat(stat, item.stat_field, item.stat_bonus)

    db.session.commit()

    return jsonify(
        {
            "message": f"Upgraded {item.name} to Tier {eq.tier}!",
            "gold": stat.gold,
            "tier": eq.tier,
        }
    ), 200


@shop_bp.route("/shop/equip", methods=["POST"])
@login_required
def equip_item(current_user):
    _require_knight(current_user)
    item_key = _parse_item_key()

    eq = _get_owned_equipment(current_user.id, item_key)
    if eq.is_equipped:
        return (
            jsonify({"message": f"{eq.shop_item.name} is already equipped"}),
            200,
        )

    stat = _get_or_create_stats(current_user)
    _switch_equipped_item(current_user.id, stat, eq)
    db.session.commit()

    return jsonify(
        {
            "message": f"Equipped {eq.shop_item.name} (Tier {eq.tier})",
            "gold": stat.gold,
        }
    ), 200
