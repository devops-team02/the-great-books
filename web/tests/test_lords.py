from app.extensions import db
from app.models import House


def test_lords_list_and_nightwatch(make_user, auth_client):
    lord = make_user("lord_bolton", role_name="noble")
    knight_same = make_user("ser_ramsay", role_name="knight")
    knight_other = make_user("ser_davos", role_name="knight")
    commoner = make_user("peasant_1", role_name="commonfolk")

    house = House(
        name="Bolton",
        motto="Our Blades Are Sharp",
        owner_id=lord.id,
        approved=True,
    )
    db.session.add(house)
    db.session.commit()
    lord.house_id = house.id
    knight_same.house_id = house.id
    db.session.commit()

    lord_c = auth_client(lord)
    lords = lord_c.get("/api/lords").get_json()
    assert any(item["username"] == "lord_bolton" for item in lords)

    assert lord_c.post("/api/nightwatch/9999").status_code == 404
    assert lord_c.post(f"/api/nightwatch/{lord.id}").status_code == 400
    assert lord_c.post(f"/api/nightwatch/{knight_other.id}").status_code == 403
    assert (
        auth_client(knight_other)
        .post(f"/api/nightwatch/{commoner.id}")
        .status_code
        == 403
    )

    assert lord_c.post(f"/api/nightwatch/{knight_same.id}").status_code == 200
    assert lord_c.post(f"/api/nightwatch/{commoner.id}").status_code == 200
