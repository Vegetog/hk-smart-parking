"""Remaining named PLAN gates, isolated from live government data and players."""

from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier
from unittest.mock import patch

import pytest
from django.db import OperationalError, close_old_connections
from django.test import Client, override_settings
from parking import services as s
from parking.locking import mutate, resources
from parking.models import CoinTransaction, ParkingCharge, ParkingClaim, ParkingSession, Player, Reservation
from parking.rules import DomainError
from parking.sync import refresh_for_write, sync_vacancy


def parallel(actions):
    barrier = Barrier(len(actions))

    def worker(action):
        close_old_connections()
        barrier.wait()
        try:
            return action()[1]
        except DomainError as exc:
            return exc.status
        finally:
            close_old_connections()

    with ThreadPoolExecutor(max_workers=len(actions)) as executor:
        return list(executor.map(worker, actions))


def test_signup_without_free_park_is_atomic(world):
    world["parks"][2].availability.update(is_playable=False)
    before = (Player.objects.count(), ParkingClaim.objects.count(), CoinTransaction.objects.count())
    with pytest.raises(DomainError, match="No car park is available"):
        s.register("No room", "test-client", "no-room")
    assert before == (Player.objects.count(), ParkingClaim.objects.count(), CoinTransaction.objects.count())


@pytest.mark.django_db(transaction=True)
@override_settings(MAX_ACTIVE_CLAIMS=2)
def test_two_different_claims_cannot_exceed_player_limit(world):
    player = world["players"][0]
    ParkingClaim.objects.filter(park=world["parks"][1]).update(released_at=world["now"])
    statuses = parallel(
        [
            lambda: s.claim(player.pk, world["parks"][1].pk, "claim-one"),
            lambda: s.claim(player.pk, world["parks"][2].pk, "claim-two"),
        ]
    )
    assert sorted(statuses) == [201, 409]
    assert ParkingClaim.objects.filter(player=player, released_at__isnull=True).count() == 2
    assert CoinTransaction.objects.filter(player=player, type="PARKING_CLAIM").count() == 1


@pytest.mark.django_db(transaction=True)
def test_concurrent_purchases_cannot_spend_same_balance(world):
    player, model = world["players"][0], world["model"]
    s.ledger(player, "TEST_SPEND", model.purchase_price - player.coin_balance, "drain-to-exact-price")
    statuses = parallel(
        [
            lambda: s.purchase(player.pk, model.pk, "buy-one"),
            lambda: s.purchase(player.pk, model.pk, "buy-two"),
        ]
    )
    assert sorted(statuses) == [201, 400]
    player.refresh_from_db()
    assert player.coin_balance == 0
    assert CoinTransaction.objects.filter(player=player, type="VEHICLE_PURCHASE").count() == 1


@pytest.mark.django_db(transaction=True)
def test_user_scheduler_and_cleanup_settle_once(world):
    player, vehicle = world["players"][0], world["vehicles"][0]
    a = world["parks"][1].availability.get()
    now = world["now"]
    start, end = now + timedelta(minutes=1), now + timedelta(minutes=12)
    booking, _ = s.reserve(player.pk, vehicle.pk, a.pk, start, end, "reserve", now)
    rid = booking["reservation_id"]
    s.process_reservation(rid, start)
    session = ParkingSession.objects.get(reservation_id=rid)
    statuses = parallel(
        [
            lambda: s.end_parking(player.pk, session.pk, "user-end", end),
            lambda: s.process_reservation(rid, end),
            lambda: s.cleanup_park(a.park_id, "SOURCE_CLOSED", end),
        ]
    )
    assert statuses == [200, 200, 200]
    assert ParkingCharge.objects.count() == 1
    assert CoinTransaction.objects.filter(type="PARKING_FEE").count() == 1
    assert CoinTransaction.objects.filter(type="PARKING_INCOME").count() == 1
    assert Reservation.objects.get(pk=rid).status == "COMPLETED"


def test_recycle_retries_never_duplicate_refund(world):
    player, vehicle = world["players"][0], world["vehicles"][0]
    first = s.recycle(player.pk, vehicle.pk, "recycle")
    assert s.recycle(player.pk, vehicle.pk, "recycle") == first
    with pytest.raises(DomainError):
        s.recycle(player.pk, vehicle.pk, "another-key")
    assert CoinTransaction.objects.filter(type="VEHICLE_RECYCLE").count() == 1


@pytest.mark.parametrize("held_by", ["parking", "reservation"])
def test_vehicle_with_activity_cannot_be_recycled(world, held_by):
    player, vehicle, now = world["players"][0], world["vehicles"][0], world["now"]
    a = world["parks"][2].availability.get()
    if held_by == "parking":
        s.start_parking(player.pk, vehicle.pk, a.pk, "start", now)
    else:
        s.reserve(
            player.pk,
            vehicle.pk,
            a.pk,
            now + timedelta(minutes=1),
            now + timedelta(minutes=6),
            "reserve",
            now,
        )
    with pytest.raises(DomainError):
        s.recycle(player.pk, vehicle.pk, "recycle")
    assert not CoinTransaction.objects.filter(type="VEHICLE_RECYCLE").exists()


@pytest.mark.parametrize(
    "kind,count,age",
    [
        ("A", 0, 0),
        ("A", -1, 0),
        ("B", -1, 0),
        ("B", 0, 0),
        ("B", 1, 0),
        ("C", 20, 0),
        ("UNKNOWN", 20, 0),
        ("A", 20, 301),
    ],
)
def test_uncertain_empty_or_stale_source_never_creates_parking(world, kind, count, age):
    a = world["parks"][2].availability.get()
    a.vacancy_type, a.current_external_vacancy = kind, count
    a.operator_lastupdate = world["now"] - timedelta(seconds=age)
    a.received_at = world["now"]
    a.save()
    with pytest.raises(DomainError):
        s.start_parking(world["players"][0].pk, world["vehicles"][0].pk, a.pk, "park", world["now"])
    assert not ParkingSession.objects.exists()


def vacancy_payload(world, count, at):
    return {
        "car_park": [
            {
                "park_id": world["parks"][2].pk,
                "vehicle_type": [
                    {
                        "type": "P",
                        "service_category": [
                            {
                                "category": "HOURLY",
                                "vacancy_type": "A",
                                "vacancy": count,
                                "lastupdate": at.isoformat(),
                            }
                        ],
                    }
                ],
            }
        ]
    }


def test_refresh_keeps_local_session_and_rejects_out_of_order_source(world):
    a = world["parks"][2].availability.get()
    s.start_parking(world["players"][0].pk, world["vehicles"][0].pk, a.pk, "start", world["now"])
    sync_vacancy(vacancy_payload(world, 10, world["now"] + timedelta(seconds=1)))
    a.refresh_from_db()
    assert s.occupancy(a, world["now"])["effective"] == 9
    sync_vacancy(vacancy_payload(world, 99, world["now"] - timedelta(seconds=1)))
    a.refresh_from_db()
    assert a.current_external_vacancy == 10
    assert ParkingSession.objects.filter(status="ACTIVE").count() == 1


def test_write_preflight_obeys_received_cache_age(world):
    a = world["parks"][2].availability.get()
    with patch("parking.sync.sync_vacancy") as refresh:
        refresh_for_write(a.pk)
        refresh.assert_not_called()
        a.received_at = world["now"] - timedelta(seconds=61)
        a.save()
        refresh_for_write(a.pk)
        refresh.assert_called_once_with(park_id=a.park_id)


@pytest.mark.django_db(transaction=True)
def test_manual_refresh_concurrency_is_merged(world):
    clients = []
    for player in world["players"]:
        token, _ = s.issue_session(player.pk)
        client = Client()
        client.cookies["parking_session"] = token
        clients.append(client)
    path = f"/api/parking-lots/{world['parks'][2].pk}/refresh"
    responses = []

    def post(client):
        response = client.post(path, {}, content_type="application/json")
        responses.append(response.json())
        return response, response.status_code

    with patch("parking.views.sync_vacancy") as fetch:
        statuses = parallel([lambda: post(clients[0]), lambda: post(clients[1])])
    assert statuses == [200, 200]
    assert sorted(r["refreshed"] for r in responses) == [False, True]
    fetch.assert_called_once()


def test_deadlock_retry_rolls_back_before_reexecuting(world):
    player = world["players"][0]
    before = player.coin_balance
    attempts = 0

    def action():
        nonlocal attempts
        attempts += 1
        s.ledger(player, "TEST_RETRY", 100, "retry-once")
        if attempts == 1:
            raise OperationalError(1213, "injected deadlock victim")
        return {"done": True}

    mutate(
        lambda: resources(players=[player.pk]),
        action,
        scope=f"player:{player.pk}",
        key="deadlock",
        payload={"op": "retry-test"},
    )
    player.refresh_from_db()
    assert attempts == 2 and player.coin_balance == before + 100
    assert CoinTransaction.objects.filter(type="TEST_RETRY").count() == 1


def test_booking_cannot_cross_known_closing_time(world):
    now = world["now"].replace(hour=0, minute=0, second=0, microsecond=0)
    a = world["parks"][2].availability.get()
    a.operator_lastupdate = a.received_at = now
    # 08:02 HK closure: the 08:01 start is open, but the 08:06 end is not.
    a.opening_rules = [{"weekdays": list(range(7)), "start_minute": 0, "end_minute": 482}]
    a.save()
    with pytest.raises(DomainError, match="reservation crosses"):
        s.reserve(
            world["players"][0].pk,
            world["vehicles"][0].pk,
            a.pk,
            now + timedelta(minutes=1),
            now + timedelta(minutes=6),
            "cross-close",
            now,
        )
    assert not Reservation.objects.exists()
