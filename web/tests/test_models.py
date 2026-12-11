from datetime import datetime, timedelta
import pytest
from sqlalchemy.exc import IntegrityError

from app.models import (
    Approval,
    Duel,
    House,
    KnightEquipment,
    Notification,
    Participant,
    Requests,
    Role,
    Session,
    ShopItem,
    Stat,
    Tournament,
    User,
)


def test_user_and_stat_defaults(db, make_user):
    user = make_user(username="nedstark", role_id=1)
    assert user.id is not None
    assert user.is_white_knight is False
    assert user.stats.strength == 10
    assert user.stats.defense == 10
    assert user.stats.endurance == 10
    assert user.stats.gold == 500
    assert user.stats.victories == 0


def test_user_username_length_constraint(db):
    bad_user = User(username="abc", password="hashedpassword", role_id=1)
    db.session.add(bad_user)
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()


def test_stat_bounds_constraint(db, make_user):
    user = make_user(username="jaime123", role_id=1, with_stats=False)
    bad_stat = Stat(user_id=user.id, strength=25, defense=10, endurance=10)
    db.session.add(bad_stat)
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()


def test_house_and_approval_relationships(db, make_user):
    lord = make_user(username="tywin123", role_id=2, with_stats=False)
    house = House(name="Lannister", motto="Hear Me Roar", owner_id=lord.id)
    db.session.add(house)
    db.session.commit()

    approval = Approval(house_id=house.id, user_id=lord.id)
    db.session.add(approval)
    db.session.commit()

    assert len(house.approvals) == 1
    assert approval.user.username == "tywin123"


def test_tournament_participant_unique_constraint(db, make_user):
    lord = make_user(username="robert01", role_id=2, with_stats=False)
    knight = make_user(username="barristan", role_id=1)
    now = datetime.utcnow()

    tourney = Tournament(
        lord_id=lord.id,
        tournament_date="2026-12-20",
        max_participants=8,
        start_date=now,
        end_date=now + timedelta(days=2),
    )
    db.session.add(tourney)
    db.session.commit()

    p1 = Participant(knight_id=knight.id, tournament_id=tourney.id)
    db.session.add(p1)
    db.session.commit()

    p2 = Participant(knight_id=knight.id, tournament_id=tourney.id)
    db.session.add(p2)
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()


def test_shop_item_and_knight_equipment(db, make_user):
    knight = make_user(username="brienne1", role_id=1)
    item = ShopItem(
        item_key="valyrian_sword",
        name="Oathkeeper",
        category="weapon",
        description="Sharp steel",
        base_price=200,
        upgrade_cost=100,
        stat_field="strength",
        stat_bonus=2,
    )
    db.session.add(item)
    db.session.commit()

    equip = KnightEquipment(
        user_id=knight.id,
        item_key=item.id,
        category="weapon",
        tier=1,
        is_equipped=True,
    )
    db.session.add(equip)
    db.session.commit()

    assert equip.shop_item.name == "Oathkeeper"


def test_notification_and_duel_and_session(db, make_user):
    u1 = make_user(username="oberyn01", role_id=1)
    u2 = make_user(username="gregor01", role_id=1)

    duel = Duel(
        challenger_id=u1.id,
        opponent_id=u2.id,
        winner_id=u2.id,
        discipline="sword",
    )
    notif = Notification(
        receiver_id=u1.id,
        type="duel",
        entity_id=1,
        payload={"msg": "Challenge lost"},
    )
    sess = Session(
        id="tok_abc",
        user_id=u1.id,
        expires_at=datetime.utcnow() + timedelta(hours=1),
    )
    db.session.add_all([duel, notif, sess])
    db.session.commit()

    assert duel.winner.username == "gregor01"
    assert notif.payload["msg"] == "Challenge lost"
    assert sess.remember_me is False