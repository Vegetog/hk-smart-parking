import pytest
from django.utils import timezone
from parking.models import ParkingClaim, Player, PlayerVehicle, VehicleModel
from parking.rules import money_minor
from parking.services import ledger
from parking.sync import ensure_types, import_park


@pytest.fixture
def world(db):
    ensure_types()
    now = timezone.now()
    text = "Private Car / Van $20 per hour. Open 24 hours. Height limit 2.0m."
    extraction = {
        "categories": [
            {
                "type_code": "P",
                "supported": True,
                "rejection_reason": "",
                "height_mm": 2000,
                "height_evidence": "Height limit 2.0m.",
                "height_conflict": False,
                "hourly_rules": [
                    {
                        "weekdays": list(range(7)),
                        "start_minute": 0,
                        "end_minute": 1440,
                        "hourly_hkd": "20.00",
                        "evidence_quote": "Private Car / Van $20 per hour.",
                    }
                ],
                "opening_rules": [
                    {
                        "weekdays": list(range(7)),
                        "start_minute": 0,
                        "end_minute": 1440,
                        "evidence_quote": "Open 24 hours.",
                    }
                ],
                "unresolved_exceptions": [],
            }
        ]
    }
    from parking.models import ParkingLot

    parks = []
    for i in range(3):
        row = {
            "park_id": f"fixture-{i}",
            "name_en": f"TEST FIXTURE {i}",
            "latitude": 22.3 + i * 0.001,
            "longitude": 114.2,
            "height": 2,
            "remark_en": text,
            "opening_status": "OPEN",
        }
        import_park(row, extraction)
        park = ParkingLot.objects.get(pk=row["park_id"])
        availability = park.availability.get()
        availability.current_external_vacancy = 3
        availability.vacancy_type = "A"
        availability.operator_lastupdate = availability.received_at = now
        availability.save()
        parks.append(park)
    model = VehicleModel.objects.create(
        type_id="P",
        brand="TEST",
        model_name="Fixture sedan",
        variant="test-only",
        height_mm=1500,
        purchase_price=10000,
        recycle_value=5000,
        spec_source_url="https://example.invalid/test-fixture",
        evidence_quote="test-only fixture, not a real vehicle",
        extracted_at=now,
    )
    players, vehicles = [], []
    for i in range(2):
        player = Player.objects.create(nickname=f"Tester {i}", active_nickname_key=f"tester {i}")
        ledger(player, "SIGNUP_GRANT", money_minor(10000), f"signup:{player.pk}")
        ParkingClaim.objects.create(player=player, park=parks[i], claim_type="INITIAL", cost=0)
        vehicle = PlayerVehicle.objects.create(
            player=player, model=model, purchased_price=model.purchase_price
        )
        players.append(player)
        vehicles.append(vehicle)
    return {
        "parks": parks,
        "players": players,
        "vehicles": vehicles,
        "model": model,
        "now": now,
        "extraction": extraction,
    }
