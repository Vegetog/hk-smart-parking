from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier

import pytest
from django.db import close_old_connections, connection
from django.db.models import Sum
from parking import services as s
from parking.models import (
    CoinTransaction,
    ParkingCharge,
    ParkingClaim,
    ParkingSession,
    Reservation,
)
from parking.rules import DomainError

pytestmark = pytest.mark.django_db(transaction=True)


def target(world):
    return world["parks"][2].availability.get()


def test_actual_mysql_and_constraints(world):
    with connection.cursor() as cursor:
        cursor.execute("SELECT VERSION(), @@transaction_isolation")
        version, isolation = cursor.fetchone()
    assert version.startswith("8.") and isolation == "READ-COMMITTED"


def test_last_space_concurrency(world):
    availability = target(world)
    availability.current_external_vacancy = 1
    availability.save()
    barrier = Barrier(2)

    def worker(i):
        close_old_connections()
        barrier.wait()
        try:
            return s.start_parking(
                world["players"][i].pk, world["vehicles"][i].pk, availability.pk, f"race-{i}"
            )[1]
        except DomainError as e:
            return e.status
        finally:
            close_old_connections()

    with ThreadPoolExecutor(max_workers=2) as executor:
        result = list(executor.map(worker, [0, 1]))
    assert sorted(result) == [201, 409]
    assert ParkingSession.objects.filter(availability=availability, status="ACTIVE").count() == 1


def test_one_claim_under_concurrency(world):
    barrier = Barrier(2)

    def worker(i):
        close_old_connections()
        barrier.wait()
        try:
            return s.claim(world["players"][i].pk, world["parks"][2].pk, f"claim-{i}")[1]
        except DomainError as exc:
            return exc.status
        finally:
            close_old_connections()

    with ThreadPoolExecutor(max_workers=2) as executor:
        result = list(executor.map(worker, [0, 1]))
    assert sorted(result) == [201, 409]
    assert ParkingClaim.objects.filter(park=world["parks"][2], released_at__isnull=True).count() == 1
    assert CoinTransaction.objects.filter(type="PARKING_CLAIM").count() == 1


def test_negative_settlement_frozen_owner_and_idempotency(world):
    payer, owner = world["players"]
    availability = world["parks"][1].availability.get()
    start = world["now"]
    result, _ = s.start_parking(payer.pk, world["vehicles"][0].pk, availability.pk, "start", now=start)
    # Spend via another valid operation after parking starts, leaving positive but insufficient balance.
    s.ledger(payer, "TEST_SPEND", -(payer.coin_balance - 100), "test-spend")
    sid = result["session_id"]
    result, _ = s.end_parking(payer.pk, sid, "end", now=start + timedelta(seconds=601))
    assert result["player"]["balance_minor"] == -1900
    repeat, _ = s.end_parking(payer.pk, sid, "end", now=start + timedelta(hours=8))
    assert repeat == result
    again, _ = s.end_parking(payer.pk, sid, "end-new", now=start + timedelta(hours=8))
    assert again["charge"] == result["charge"]
    assert ParkingCharge.objects.count() == 1
    assert CoinTransaction.objects.filter(type="PARKING_FEE").count() == 1
    assert CoinTransaction.objects.filter(type="PARKING_INCOME", player=owner).get().amount == 2000
    for player in world["players"]:
        player.refresh_from_db()
        assert player.coin_balance == player.transactions.aggregate(total=Sum("amount"))["total"]


def test_free_charge_has_no_lines_or_money(world):
    p, v = world["players"][0], world["vehicles"][0]
    result, _ = s.start_parking(p.pk, v.pk, target(world).pk, "start", now=world["now"])
    result, _ = s.end_parking(p.pk, result["session_id"], "end", now=world["now"] + timedelta(seconds=600))
    assert result["charge"]["free"] and result["charge"]["lines"] == []
    assert not CoinTransaction.objects.filter(type="PARKING_FEE").exists()


def test_reservation_hold_conversion_and_automatic_end(world):
    p, v = world["players"][0], world["vehicles"][0]
    availability = target(world)
    availability.current_external_vacancy = 1
    availability.save()
    now = world["now"]
    result, _ = s.reserve(
        p.pk,
        v.pk,
        availability.pk,
        now + timedelta(minutes=2),
        now + timedelta(minutes=7),
        "reserve",
        now=now,
    )
    rid = result["reservation_id"]
    with pytest.raises(DomainError, match="overlapping reservation"):
        s.reserve(
            p.pk,
            v.pk,
            availability.pk,
            now + timedelta(minutes=3),
            now + timedelta(minutes=8),
            "overlapping-booking",
            now=now,
        )
    assert Reservation.objects.filter(vehicle=v).count() == 1
    assert s.occupancy(availability, now)["effective"] == 1
    assert s.occupancy(availability, now)["direct_capacity"] == 0
    with pytest.raises(DomainError):
        s.start_parking(world["players"][1].pk, world["vehicles"][1].pk, availability.pk, "steal", now=now)
    s.process_reservation(rid, now + timedelta(minutes=2))
    assert Reservation.objects.get(pk=rid).status == "ACTIVE"
    assert s.occupancy(availability, now + timedelta(minutes=2))["holds"] == 0
    s.process_reservation(rid, now + timedelta(minutes=7))
    s.process_reservation(rid, now + timedelta(minutes=8))
    assert Reservation.objects.get(pk=rid).status == "COMPLETED"
    assert ParkingCharge.objects.count() == 1


def test_cleanup_keeps_history_and_retries_do_not_charge_twice(world):
    p = world["players"][0]
    availability = world["parks"][1].availability.get()
    now = world["now"]
    s.start_parking(p.pk, world["vehicles"][0].pk, availability.pk, "start", now=now)
    s.cleanup_park(availability.park_id, "SOURCE_CLOSED", now + timedelta(seconds=601))
    s.cleanup_park(availability.park_id, "SOURCE_CLOSED", now + timedelta(seconds=999))
    assert ParkingCharge.objects.count() == 1
    assert not ParkingClaim.objects.filter(park_id=availability.park_id, released_at__isnull=True).exists()
    assert ParkingSession.objects.get().end_reason == "SYSTEM_UNAVAILABLE"


def test_exit_preserves_old_owner_income(world):
    p, owner = world["players"]
    availability = world["parks"][1].availability.get()
    now = world["now"]
    result, _ = s.start_parking(p.pk, world["vehicles"][0].pk, availability.pk, "start", now=now)
    s.end_game(owner.pk, "exit", now=now)
    s.end_parking(p.pk, result["session_id"], "end", now=now + timedelta(seconds=601))
    owner.refresh_from_db()
    assert owner.status == "DELETED" and owner.active_nickname_key is None
    assert owner.transactions.filter(type="PARKING_INCOME").get().amount == 2000


def test_signup_idempotency_and_no_duplicate_grant(world):
    result, status = s.register(" New Player ", "test-client", "signup")
    again, status2 = s.register(" New Player ", "test-client", "signup")
    assert status == status2 == 201 and result == again
    assert CoinTransaction.objects.filter(player_id=result["id"], type="SIGNUP_GRANT").count() == 1
    token = s.auth_token("test-client", "signup", result["id"])
    assert s.authenticate(token).pk == result["id"]
    with pytest.raises(DomainError):
        s.register("Another Player", "test-client", "signup")
