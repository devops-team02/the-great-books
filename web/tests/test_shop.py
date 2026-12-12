from app.extensions import db
from app.models import ShopItem


def test_shop_buy_upgrade_equip_switch_and_errors(make_user, auth_client):
    sword = ShopItem(
        item_key="valyrian_sword",
        name="Valyrian Sword",
        category="weapon",
        description="Sharp steel",
        base_price=150,
        upgrade_cost=100,
        stat_field="strength",
        stat_bonus=2,
    )
    axe = ShopItem(
        item_key="war_axe",
        name="War Axe",
        category="weapon",
        description="Heavy axe",
        base_price=100,
        upgrade_cost=80,
        stat_field="strength",
        stat_bonus=1,
    )
    db.session.add_all([sword, axe])
    db.session.commit()

    knight = make_user("ser_arthur", role_name="knight", gold=500)
    poor_knight = make_user("ser_podrick", role_name="knight", gold=50)
    lord = make_user("lord_mace", role_name="noble")

    assert (
        auth_client(lord)
        .post("/api/shop/buy", json={"item_key": "valyrian_sword"})
        .status_code
        == 403
    )
    assert (
        auth_client(poor_knight)
        .post("/api/shop/buy", json={"item_key": "valyrian_sword"})
        .status_code
        == 400
    )

    k_c = auth_client(knight)
    assert k_c.get("/api/shop").get_json()["gold"] == 500
    assert (
        k_c.post("/api/shop/buy", json={"item_key": "missing"}).status_code
        == 404
    )

    buy = k_c.post("/api/shop/buy", json={"item_key": "valyrian_sword"})
    assert buy.status_code == 201
    assert buy.get_json()["gold"] == 350
    assert knight.stats.strength == 12

    dup_buy = k_c.post("/api/shop/buy", json={"item_key": "valyrian_sword"})
    assert dup_buy.status_code == 400

    upg1 = k_c.post("/api/shop/upgrade", json={"item_key": "valyrian_sword"})
    assert upg1.status_code == 200
    assert upg1.get_json()["tier"] == 2
    assert knight.stats.strength == 14

    upg2 = k_c.post("/api/shop/upgrade", json={"item_key": "valyrian_sword"})
    assert upg2.status_code == 200
    assert upg2.get_json()["tier"] == 3
    assert knight.stats.strength == 16

    assert (
        k_c.post(
            "/api/shop/upgrade", json={"item_key": "valyrian_sword"}
        ).status_code
        == 400
    )
    eq = k_c.post("/api/shop/equip", json={"item_key": "valyrian_sword"})
    assert eq.status_code == 200

    buy_axe = k_c.post("/api/shop/buy", json={"item_key": "war_axe"})
    assert buy_axe.status_code == 201
    assert knight.stats.strength == 11

    switch_back = k_c.post(
        "/api/shop/equip", json={"item_key": "valyrian_sword"}
    )
    assert switch_back.status_code == 200
    assert knight.stats.strength == 16
