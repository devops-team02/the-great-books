from datetime import datetime, timedelta

from app.extensions import db
from app.models import House


def test_knights_list_setup_and_gossip(make_user, auth_client):
    k1 = make_user("ser_loras", role_name="knight")
    k2 = make_user("ser_brienne", role_name="knight", is_white_knight=True)
    k3 = make_user("ser_bronn", role_name="knight")
    k4 = make_user("ser_garlan", role_name="knight")
    lord = make_user("lord_renly", role_name="noble")

    house = House(
        name="Tyrell",
        motto="Growing Strong",
        owner_id=lord.id,
        approved=True,
    )
    db.session.add(house)
    db.session.commit()
    k1.house_id = house.id
    k4.house_id = house.id
    db.session.commit()

    k1_c = auth_client(k1)
    knights = k1_c.get("/api/knights").get_json()
    by_name = {k["username"]: k for k in knights}
    assert by_name["ser_brienne"]["stats"] is not None
    assert by_name["ser_garlan"]["stats"] is not None
    assert by_name["ser_bronn"]["stats"] is None

    assert auth_client(lord).post("/api/knights/setup").status_code == 403
    assert (
        k1_c.post(
            "/api/knights/setup",
            data={"strength": "abc", "defense": "10", "endurance": "10"},
        ).status_code
        == 400
    )
    assert (
        k1_c.post(
            "/api/knights/setup",
            data={"strength": "25", "defense": "10", "endurance": "10"},
        ).status_code
        == 400
    )

    ok_setup = k1_c.post(
        "/api/knights/setup",
        data={
            "strength": "15",
            "defense": "12",
            "endurance": "11",
            "is_white_knight": "false",
        },
    )
    assert ok_setup.status_code == 200
    assert k1.stats.strength == 15

    assert (
        k1_c.post(
            "/api/gossip", json={"key": "any", "target_id": k3.id}
        ).status_code
        == 400
    )

    k1.stats.key = "secret-key-123"
    k1.stats.next_key = datetime.now() - timedelta(minutes=5)
    db.session.commit()
    assert (
        k1_c.post(
            "/api/gossip", json={"key": "secret-key-123", "target_id": k3.id}
        ).status_code
        == 400
    )

    k1.stats.next_key = datetime.now() + timedelta(hours=1)
    db.session.commit()

    assert (
        k1_c.post(
            "/api/gossip", json={"key": "wrong", "target_id": k3.id}
        ).status_code
        == 403
    )

    k1.house_id = house.id
    db.session.commit()
    assert (
        k1_c.post(
            "/api/gossip", json={"key": "secret-key-123", "target_id": k4.id}
        ).status_code
        == 400
    )

    reveal = k1_c.post(
        "/api/gossip", json={"key": "secret-key-123", "target_id": k3.id}
    )
    assert reveal.status_code == 200
    assert reveal.get_json()["stats"]["strength"] == 10

    assert (
        k1_c.post(
            "/api/gossip", json={"key": "secret-key-123", "target_id": k2.id}
        ).status_code
        == 429
    )
