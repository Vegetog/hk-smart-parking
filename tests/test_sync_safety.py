from datetime import timedelta
from unittest.mock import patch

import pytest
from parking.management.commands.run_scheduler import reservation_tick
from parking.models import ParkingLot, ParkingSession, RateVersion, Reservation
from parking.services import reserve, start_parking
from parking.sync import import_park, sync_vacancy


def source(world, status="OPEN"):
    return {
        "park_id": world["parks"][2].pk,
        "latitude": 22.3,
        "longitude": 114.2,
        "height": 2,
        "opening_status": status,
        "remark_en": "Private Car / Van $20 per hour. Open 24 hours. Height limit 2.0m.",
    }


def vacancy(world):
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
                                "vacancy": 3,
                                "lastupdate": world["now"].isoformat(),
                            }
                        ],
                    }
                ],
            }
        ]
    }


def test_invalid_rates_cannot_be_restored_by_vacancy(world):
    from parking.models import ParkingClaim
    from parking.services import claim

    park = world["parks"][2]
    claim(world["players"][0].pk, park.pk, "claim-before-removal")
    old_claim = ParkingClaim.objects.get(park=park, released_at__isnull=True)
    rejected = {"categories": []}
    import_park(source(world), rejected, force=True)
    sync_vacancy(vacancy(world))
    park.refresh_from_db()
    assert park.operational_status == "UNAVAILABLE"
    assert not park.availability.filter(is_playable=True).exists()
    assert not RateVersion.objects.filter(availability__park=park, enabled=True).exists()
    import_park(source(world), world["extraction"], force=True)
    park.refresh_from_db()
    assert park.operational_status == "ACTIVE"
    assert park.availability.get().rates.filter(enabled=True).count() == 1
    old_claim.refresh_from_db()
    assert old_claim.released_at is not None
    assert not park.claims.filter(released_at__isnull=True).exists()
    assert park.claims.count() == 1


def test_closed_source_cleans_up_even_when_llm_fails(world):
    park = world["parks"][2]
    session, _ = start_parking(
        world["players"][0].pk, world["vehicles"][0].pk, park.availability.get().pk, "start", world["now"]
    )
    with patch("parking.sync.extract_park", side_effect=TimeoutError):
        result = import_park(source(world, "CLOSED"), force=True)
    assert result["status"] == "ERROR"
    assert ParkingLot.objects.get(pk=park.pk).operational_status == "UNAVAILABLE"
    assert ParkingSession.objects.get(pk=session["session_id"]).status == "COMPLETED"


def test_error_keeps_previous_valid_rules(world):
    park = world["parks"][2]
    with patch("parking.sync.extract_park", side_effect=TimeoutError):
        import_park(source(world), force=True)
    assert park.availability.get().rates.filter(enabled=True).count() == 1
    assert ParkingLot.objects.get(pk=park.pk).operational_status == "ACTIVE"


def test_identical_llm_inputs_reuse_candidate_but_keep_distinct_audit(world):
    from parking.models import ExtractionResult

    row = source(world)
    row["park_id"] = "fixture-identical"
    with patch("parking.sync.extract_park") as extract:
        result = import_park(row)
    assert result["status"] == "PASS"
    extract.assert_not_called()
    evidence = ExtractionResult.objects.filter(source_id=row["park_id"]).latest("pk")
    assert evidence.raw_import.source_id == row["park_id"]
    assert evidence.evidence_json["reused_extraction_id"] is not None


@pytest.mark.parametrize(
    "defect,expected_status,reason",
    [
        ("invented_quote", "ERROR", "evidence not found"),
        ("week_gap", "NO_SUPPORTED_RATE", "ordinary week rate gap or overlap"),
        ("complex_tariff", "NO_SUPPORTED_RATE", "unsupported or unresolved rule"),
        ("height_conflict", "NO_SUPPORTED_RATE", "height conflict"),
    ],
)
def test_rejected_candidate_remains_auditable(world, defect, expected_status, reason):
    from copy import deepcopy

    from parking.models import ExtractionResult

    candidate = deepcopy(world["extraction"])
    category = candidate["categories"][0]
    if defect == "invented_quote":
        category["hourly_rules"][0]["evidence_quote"] = "invented quote"
    elif defect == "week_gap":
        category["hourly_rules"][0]["weekdays"] = [0, 1, 2, 3, 4, 5]
    elif defect == "complex_tariff":
        category["unresolved_exceptions"] = ["First hour price and subsequent hourly price differ."]
    else:
        category["height_conflict"] = True
    result = import_park(source(world), candidate, force=True)
    assert result["status"] == expected_status
    audit = ExtractionResult.objects.latest("pk")
    assert audit.evidence_json["model_output"] == candidate
    assert reason in audit.evidence_json["rejected"][0]["reasons"]
    assert world["parks"][2].availability.get().rates.filter(enabled=True).count() == (
        1 if expected_status == "ERROR" else 0
    )


def test_rejection_prose_cannot_be_mistaken_for_validation_failure(world):
    from copy import deepcopy

    candidate = deepcopy(world["extraction"])
    category = candidate["categories"][0]
    category.update(
        supported=False,
        hourly_rules=[],
        opening_rules=[],
        rejection_reason="Insufficient evidence; packages invalidate hourly coverage.",
    )
    result = import_park(source(world), candidate, force=True)
    assert result["status"] == "NO_SUPPORTED_RATE"
    assert ParkingLot.objects.get(pk=world["parks"][2].pk).operational_status == "UNAVAILABLE"


def test_booking_replay_after_start_window(world):
    now = world["now"]
    args = (
        world["players"][0].pk,
        world["vehicles"][0].pk,
        world["parks"][2].availability.get().pk,
        now + timedelta(minutes=2),
        now + timedelta(minutes=10),
        "booking",
    )
    first = reserve(*args, now=now)
    assert reserve(*args, now=now + timedelta(minutes=3)) == first


def test_scheduler_releases_ended_session_before_next_booking(world):
    now = world["now"]
    a = world["parks"][2].availability.get()
    a.current_external_vacancy = 1
    a.save()
    first, _ = reserve(
        world["players"][0].pk,
        world["vehicles"][0].pk,
        a.pk,
        now + timedelta(minutes=1),
        now + timedelta(minutes=6),
        "one",
        now,
    )
    second, _ = reserve(
        world["players"][1].pk,
        world["vehicles"][1].pk,
        a.pk,
        now + timedelta(minutes=6),
        now + timedelta(minutes=11),
        "two",
        now,
    )
    from parking.services import process_reservation

    process_reservation(first["reservation_id"], now + timedelta(minutes=1))
    a.operator_lastupdate = now + timedelta(minutes=6)
    a.save()
    with (
        patch("parking.management.commands.run_scheduler.refresh_for_write"),
        patch(
            "parking.management.commands.run_scheduler.timezone.now", return_value=now + timedelta(minutes=6)
        ),
    ):
        reservation_tick()
    assert Reservation.objects.get(pk=first["reservation_id"]).status == "COMPLETED"
    assert Reservation.objects.get(pk=second["reservation_id"]).status == "ACTIVE"
