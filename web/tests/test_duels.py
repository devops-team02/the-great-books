from datetime import datetime, timedelta, timezone


def test_duels_create_list_validation_and_gold_rewards(make_user, auth_client):
    k1 = make_user("ser_oberyn", role_name="knight", gold=100)
    k2 = make_user("ser_mountain", role_name="knight", gold=100)
    lord = make_user("lord_doran", role_name="noble")

    assert (
        auth_client(lord)
        .post(
            "/api/duels",
            json={
                "opponent_id": k2.id,
                "discipline": "joust",
                "weapon": "Lance",
                "armor": "Plate",
            },
        )
        .status_code
        == 403
    )

    k1_c = auth_client(k1)
    assert (
        k1_c.post(
            "/api/duels",
            json={
                "opponent_id": k1.id,
                "discipline": "joust",
                "weapon": "Lance",
                "armor": "Plate",
            },
        ).status_code
        == 400
    )
    assert (
        k1_c.post(
            "/api/duels",
            json={"opponent_id": k2.id, "discipline": "melee"},
        ).status_code
        == 400
    )

    res = k1_c.post(
        "/api/duels",
        json={
            "opponent_id": k2.id,
            "discipline": "melee",
            "weapon": "Spear",
            "armor": "Leather",
        },
    )
    assert res.status_code == 201
    assert {k1.stats.gold, k2.stats.gold} == {180, 120}

    duels = k1_c.get("/api/duels").get_json()
    assert len(duels) == 1
    assert duels[0]["challenger"] == "ser_oberyn"


def test_run_tournament_with_bye_and_gold_payouts(make_user, auth_client):
    lord = make_user("lord_edmure_t", role_name="noble")
    k1 = make_user("ser_knight_1", role_name="knight", gold=100)
    k2 = make_user("ser_knight_2", role_name="knight", gold=100)
    k3 = make_user("ser_knight_3", role_name="knight", gold=100)

    lord_c = auth_client(lord)
    now = datetime.now(timezone.utc)
    start_str = (now + timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M")
    end_str = (now + timedelta(hours=3)).strftime("%Y-%m-%dT%H:%M")
    t_res = lord_c.post(
        "/api/tournaments",
        json={
            "tournament_date": "Three-Knight Melee",
            "max_participants": 4,
            "start_date": start_str,
            "end_date": end_str,
        },
    )
    t_id = t_res.get_json()["tournament"]["id"]

    for knight in (k1, k2, k3):
        join_res = auth_client(knight).post(
            f"/api/tournaments/{t_id}/join",
            json={"discipline": "melee"},
        )
        assert join_res.status_code == 201

    run_res = lord_c.post(f"/api/tournaments/{t_id}/run")
    assert run_res.status_code == 200
    matches = run_res.get_json()["matches"]
    assert any("bye" in m for m in matches)
    assert sorted([k1.stats.gold, k2.stats.gold, k3.stats.gold]) == [
        130,
        130,
        200,
    ]
