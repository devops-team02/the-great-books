from .extensions import db
from .models import Role, ShopItem

INITIAL_SHOP_ITEMS = [
    {
        "item_key": "iron_sword",
        "name": "Castle-Forged Longsword",
        "category": "weapon",
        "description": (
            "Balanced Valyrian-tempered steel blade favored in melee."
        ),
        "base_price": 150,
        "upgrade_cost": 100,
        "stat_field": "strength",
        "stat_bonus": 1,
    },
    {
        "item_key": "tourney_lance",
        "name": "Ashwood Tourney Lance",
        "category": "weapon",
        "description": (
            "Heavy steel-tipped lance built for shattering shields "
            "in the joust."
        ),
        "base_price": 200,
        "upgrade_cost": 120,
        "stat_field": "strength",
        "stat_bonus": 2,
    },
    {
        "item_key": "yew_longbow",
        "name": "Goldenheart Longbow",
        "category": "weapon",
        "description": (
            "High-draw warbow prized by master archers across the realm."
        ),
        "base_price": 180,
        "upgrade_cost": 110,
        "stat_field": "endurance",
        "stat_bonus": 2,
    },
    {
        "item_key": "riveted_chainmail",
        "name": "Riveted Chainmail Hauberk",
        "category": "armor",
        "description": (
            "Interlocking steel rings offering reliable protection "
            "and agility."
        ),
        "base_price": 140,
        "upgrade_cost": 90,
        "stat_field": "defense",
        "stat_bonus": 1,
    },
    {
        "item_key": "kingsguard_plate",
        "name": "Kingsguard Half-Plate",
        "category": "armor",
        "description": (
            "Fluted steel breastplate and pauldrons forged by royal armorers."
        ),
        "base_price": 240,
        "upgrade_cost": 150,
        "stat_field": "defense",
        "stat_bonus": 2,
    },
    {
        "item_key": "oak_tower_shield",
        "name": "Ironbound Tower Shield",
        "category": "armor",
        "description": (
            "Reinforced oak shield able to absorb heavy cavalry charges."
        ),
        "base_price": 160,
        "upgrade_cost": 100,
        "stat_field": "endurance",
        "stat_bonus": 1,
    },
]


def _seed_initial_data():
    if Role.query.count() == 0:
        for name in ["noble", "knight", "commonfolk"]:
            db.session.add(Role(role_name=name))
        db.session.commit()

    if ShopItem.query.count() == 0:
        for item in INITIAL_SHOP_ITEMS:
            db.session.add(ShopItem(**item))
        db.session.commit()
