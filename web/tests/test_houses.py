from app.extensions import db
from app.models import House


def test_houses_crud_and_permissions(make_user, auth_client):
    lord = make_user("lord_stark", role_name="noble")
    knight = make_user("ser_jaime", role_name="knight")

    knight_c = auth_client(knight)
    res = knight_c.post(
        "/api/houses", json={"name": "Stark", "motto": "Winter Is Coming"}
    )
    assert res.status_code == 403

    lord_c = auth_client(lord)
    res = lord_c.post(
        "/api/houses", json={"name": "Stark", "motto": "Winter Is Coming"}
    )
    assert res.status_code == 201
    house_id = res.get_json()["house"]["id"]

    other_lord = make_user("lord_stark_2", role_name="noble")
    dup_res = auth_client(other_lord).post(
        "/api/houses", json={"name": "Stark", "motto": "Another Motto"}
    )
    assert dup_res.status_code == 409

    assert len(lord_c.get("/api/houses").get_json()) == 1
    assert lord_c.get(f"/api/houses/{house_id}").status_code == 200
    assert lord_c.get("/api/house").status_code == 200
    assert lord_c.get("/api/houses/9999").status_code == 404

    bad_patch = lord_c.patch(f"/api/houses/{house_id}", json={"name": "abc"})
    assert bad_patch.status_code == 400
    upd = lord_c.patch(
        f"/api/houses/{house_id}", json={"motto": "The North Remembers"}
    )
    assert upd.status_code == 200
    assert upd.get_json()["house"]["motto"] == "The North Remembers"

    assert lord_c.delete("/api/house/").status_code == 200


def test_house_requests_members_leave_and_kick(make_user, auth_client):
    lord = make_user("lord_tywin", role_name="noble")
    k1 = make_user("ser_gregor", role_name="knight")
    k2 = make_user("ser_sandor", role_name="knight")
    commoner = make_user("hot_pie", role_name="commonfolk")

    lord_c = auth_client(lord)
    h_res = lord_c.post(
        "/api/houses", json={"name": "Lannister", "motto": "Hear Me Roar"}
    )
    house_id = h_res.get_json()["house"]["id"]

    assert (
        auth_client(commoner)
        .post(f"/api/houses/{house_id}/request")
        .status_code
        == 403
    )

    k1_c = auth_client(k1)
    assert k1_c.post(f"/api/houses/{house_id}/request").status_code == 201
    assert k1_c.post(f"/api/houses/{house_id}/request").status_code == 409

    assert lord_c.post("/api/requests/9999/accept").status_code == 404
    reqs = lord_c.get(f"/api/houses/{house_id}/requests").get_json()
    assert len(reqs) == 1
    acc = lord_c.post(f"/api/requests/{reqs[0]['id']}/accept")
    assert acc.status_code == 200

    assert lord_c.get(f"/api/houses/{house_id}/members").status_code == 200
    assert (
        auth_client(k2)
        .get(f"/api/houses/{house_id}/members")
        .status_code
        == 403
    )

    assert lord_c.post("/api/house/leave").status_code == 400
    assert k1_c.post("/api/house/leave").status_code == 200

    auth_client(k2).post(f"/api/houses/{house_id}/request")
    req2 = lord_c.get(f"/api/houses/{house_id}/requests").get_json()[0]
    lord_c.post(f"/api/requests/{req2['id']}/accept")
    kick = lord_c.post(f"/api/houses/{house_id}/kick/{k2.id}")
    assert kick.status_code == 200


def test_house_reject_imposter_and_approval(make_user, auth_client):
    for i in range(6):
        owner = make_user(f"seed_lord_{i}", role_name="noble")
        db.session.add(
            House(
                name=f"House_{i}",
                motto="Our Motto",
                owner_id=owner.id,
                approved=True,
            )
        )
    db.session.commit()

    new_lord = make_user("lord_tully", role_name="noble")
    approver = make_user("lord_arryn", role_name="noble")
    k1 = make_user("ser_brynden", role_name="knight")
    k2 = make_user("ser_edmure", role_name="knight")

    h_ap = House(
        name="Arryn",
        motto="As High As Honor",
        owner_id=approver.id,
        approved=True,
    )
    db.session.add(h_ap)
    db.session.commit()
    approver.house_id = h_ap.id
    db.session.commit()

    new_c = auth_client(new_lord)
    res = new_c.post(
        "/api/houses", json={"name": "Tully", "motto": "Family Duty Honor"}
    )
    house_id = res.get_json()["house"]["id"]
    assert res.get_json()["house"]["approved"] is False

    assert (
        auth_client(k1).post(f"/api/houses/{house_id}/request").status_code
        == 400
    )

    assert new_c.post(f"/api/houses/{house_id}/approval").status_code == 403
    assert (
        auth_client(approver)
        .post(f"/api/houses/{house_id}/approval")
        .status_code
        == 201
    )
    assert len(new_c.get(f"/api/houses/{house_id}/approvals").get_json()) == 1

    House.query.get(house_id).approved = True
    db.session.commit()

    auth_client(k1).post(f"/api/houses/{house_id}/request")
    r1 = new_c.get(f"/api/houses/{house_id}/requests").get_json()[0]
    assert new_c.post(f"/api/requests/{r1['id']}/reject").status_code == 200

    auth_client(k2).post(f"/api/houses/{house_id}/request")
    r2 = new_c.get(f"/api/houses/{house_id}/requests").get_json()[0]
    assert new_c.post(f"/api/requests/{r2['id']}/imposter").status_code == 200
