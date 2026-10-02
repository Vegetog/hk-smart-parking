from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from io import StringIO
from threading import Barrier
from unittest.mock import patch

import pytest
from django.core.management import call_command
from django.db import close_old_connections
from parking import services as s
from parking.models import CoinTransaction, ParkingClaim, ParkingSession, Reservation
from parking.rules import DomainError


@pytest.mark.parametrize("failure", ["NO_CAPACITY", "DATA_STALE", "BALANCE"])
def test_reservation_failure_is_explicit_and_does_not_charge(world, failure):
    now = world["now"]
    player, vehicle = world["players"][0], world["vehicles"][0]
    availability = world["parks"][2].availability.get()
    result, _ = s.reserve(
        player.pk,
        vehicle.pk,
        availability.pk,
        now + timedelta(minutes=2),
        now + timedelta(minutes=7),
        "reserve",
        now,
    )
    if failure == "NO_CAPACITY":
        availability.current_external_vacancy = 0
    elif failure == "DATA_STALE":
        availability.operator_lastupdate = now - timedelta(minutes=10)
    else:
        s.ledger(player, "TEST_SPEND", -player.coin_balance, "test-drain")
    availability.save()
    s.process_reservation(result["reservation_id"], now + timedelta(minutes=2))
    assert Reservation.objects.get(pk=result["reservation_id"]).status == f"FAILED_{failure}"
    assert not ParkingSession.objects.exists()
    assert not CoinTransaction.objects.filter(type__in=["PARKING_FEE", "PARKING_INCOME"]).exists()


@pytest.mark.django_db(transaction=True)
def test_same_vehicle_cannot_start_in_two_parks(world):
    barrier = Barrier(2)
    player, vehicle = world["players"][0], world["vehicles"][0]
    availability_ids = [p.availability.get().pk for p in world["parks"][1:]]

    def attempt(aid):
        close_old_connections()
        barrier.wait()
        try:
            return s.start_parking(player.pk, vehicle.pk, aid, f"start-{aid}")[1]
        except DomainError as exc:
            return exc.status
        finally:
            close_old_connections()

    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(attempt, availability_ids))
    assert sorted(results) == [201, 409]
    assert ParkingSession.objects.filter(vehicle=vehicle, status="ACTIVE").count() == 1


def test_only_two_full_source_runs_remove_missing_park(world):
    missing = world["parks"][1]
    payload = {"car_park": [{"park_id": world["parks"][0].pk}]}
    with (
        patch("parking.management.commands.sync_parking.fetch_json", return_value=payload),
        patch("parking.management.commands.sync_parking.import_park", return_value={"status": "PASS"}),
    ):
        call_command("sync_parking", limit=1, skip_vacancy=True, stdout=StringIO())
        missing.refresh_from_db()
        assert missing.missing_sync_count == 0
        call_command("sync_parking", skip_vacancy=True, stdout=StringIO())
        missing.refresh_from_db()
        assert missing.missing_sync_count == 1 and missing.operational_status == "ACTIVE"
        with (
            patch("parking.management.commands.sync_parking.fetch_json", side_effect=TimeoutError),
            pytest.raises(TimeoutError),
        ):
            call_command("sync_parking", skip_vacancy=True, stdout=StringIO())
        missing.refresh_from_db()
        assert missing.missing_sync_count == 1 and missing.operational_status == "ACTIVE"
        call_command("sync_parking", skip_vacancy=True, stdout=StringIO())
    missing.refresh_from_db()
    assert missing.operational_status == "UNAVAILABLE"
    assert not ParkingClaim.objects.filter(park=missing, released_at__isnull=True).exists()


def test_expired_session_does_not_release_claim_or_allow_duplicate_signup(world):
    now = world["now"]
    player, _ = s.register("Reusable", "client", "register")
    token = s.auth_token("client", "register", player["id"])
    from parking.models import AuthSession

    AuthSession.objects.filter(player_id=player["id"]).update(expires_at=now - timedelta(seconds=1))
    with pytest.raises(DomainError):
        s.authenticate(token)
    assert ParkingClaim.objects.filter(player_id=player["id"], released_at__isnull=True).exists()
    with pytest.raises(DomainError):
        s.register(" reusable ", "other-client", "register")
    s.end_game(player["id"], "end")
    newer, _ = s.register(" reusable ", "other-client", "register-new")
    assert newer["id"] != player["id"]
