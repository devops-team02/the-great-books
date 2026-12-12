from datetime import datetime, timedelta, timezone


def test_tournaments_lifecycle_join_and_rewards(make_user, auth_client):
    lord = make_user("lord_robert", role_name="noble")
    k1 = make_user("ser_barristan", role_name="knight", gold=100)
    k2 = make_user("ser_rhaegar", role_name="knight", gold=100)
    k3 = make_user("ser_arthur_2", role_name="knight", gold=100)

    lord_c = auth_client(lord)
    now = datetime.now(timezone.utc)
    start_str = (now + timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M")
    end_str = (now + timedelta(hours=3)).strftime("%Y-%m-%dT%H:%M")

    assert (
        auth_client(k1)
        .post(
            "/api/tournaments",
            json={
                "tournament_date": "Tourney at Harrenhal",
                "max_participants": 2,
                "start_date": start_str,
                "end_date": end_str,
            },
        )
        .status_code
        == 403
    )

    for bad_data in (
        {},
        {
            "tournament_date": "Zero",
            "max_participants": 0,
            "start_date": start_str,
            "end_date": end_str,
        },
        {
            "tournament_date": "Bad Tourney",
            "max_participants": 2,
            "start_date": end_str,
            "end_date": start_str,
        },
    ):
        bad_res = lord_c.post("/api/tournaments", json=bad_data)
        assert bad_res.status_code == 400

    t_res = lord_c.post(
        "/api/tournaments",
        json={
            "tournament_date": "Tourney at Harrenhal",
            "max_participants": 2,
            "start_date": start_str,
            "end_date": end_str,
        },
    )
    assert t_res.status_code == 201
    t_id = t_res.get_json()["tournament"]["id"]

    assert len(lord_c.get("/api/tournaments").get_json()) == 1
    assert lord_c.get(f"/api/tournaments/{t_id}").status_code == 200
    assert lord_c.get("/api/tournaments/9999").status_code == 404
    assert lord_c.post(f"/api/tournaments/{t_id}/run").status_code == 400

    assert (
        lord_c.post(
            f"/api/tournaments/{t_id}/join", json={"discipline": "joust"}
        ).status_code
        == 403
    )
    assert (
        auth_client(k1)
        .post("/api/tournaments/9999/join", json={"discipline": "joust"})
        .status_code
        == 404
    )
    assert (
        auth_client(k1)
        .post(f"/api/tournaments/{t_id}/join", json={"discipline": "invalid"})
        .status_code
        == 400
    )

    assert (
        auth_client(k1)
        .post(f"/api/tournaments/{t_id}/join", json={"discipline": "joust"})
        .status_code
        == 201
    )
    assert (
        auth_client(k1)
        .post(f"/api/tournaments/{t_id}/join", json={"discipline": "joust"})
        .status_code
        == 409
    )

    assert (
        auth_client(k2)
        .post(f"/api/tournaments/{t_id}/join", json={"discipline": "joust"})
        .status_code
        == 201
    )
    assert (
        auth_client(k3)
        .post(f"/api/tournaments/{t_id}/join", json={"discipline": "joust"})
        .status_code
        == 400
    )

    unauth_run = auth_client(k1).post(f"/api/tournaments/{t_id}/run")
    assert unauth_run.status_code == 403

    run_res = lord_c.post(f"/api/tournaments/{t_id}/run")
    assert run_res.status_code == 200
    assert {k1.stats.gold, k2.stats.gold} == {200, 130}
    assert lord_c.post(f"/api/tournaments/{t_id}/run").status_code == 400
    duels = lord_c.get(f"/api/tournaments/{t_id}").get_json()["duels"]
    assert len(duels) == 1
