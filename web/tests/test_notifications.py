from app.models import Notification


def test_get_and_clear_notifications(auth_client, db):
    authed, user = auth_client

    n1 = Notification(
        receiver_id=user.id,
        type="invite",
        entity_id=10,
        payload={"house": "Stark"},
    )
    n2 = Notification(
        receiver_id=user.id,
        type="duel",
        entity_id=11,
        payload={"from": "Jaime"},
    )
    db.session.add_all([n1, n2])
    db.session.commit()

    res_get = authed.get("/api/notifications")
    assert res_get.status_code == 200
    items = res_get.get_json()
    assert len(items) == 2

    res_del = authed.delete("/api/notifications")
    assert res_del.status_code == 200
    assert Notification.query.filter_by(receiver_id=user.id).count() == 0
