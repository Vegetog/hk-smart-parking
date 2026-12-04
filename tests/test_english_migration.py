from datetime import timedelta
from importlib import import_module

from django.apps import apps
from django.db import connection
from django.utils import timezone
from parking.models import Reservation


def test_upgrade_preserves_owned_vehicle_and_failed_booking(world):
    migration = import_module("parking.migrations.0004_english_catalogue_labels")
    model = world["model"]
    model.variant = "\u9999\u6e2f Camry HEV E-CVT"
    model.save(update_fields=["variant"])
    vehicle = world["vehicles"][0]
    availability = world["parks"][0].availability.get()
    start = timezone.now()
    reservation = Reservation.objects.create(
        vehicle=vehicle,
        availability=availability,
        rate_version=availability.rates.get(),
        start_at=start,
        end_at=start + timedelta(minutes=6),
        status="FAILED_BALANCE",
        failure_reason="\u4f59\u989d\u5fc5\u987b\u5927\u4e8e\u96f6",
    )

    with connection.schema_editor(atomic=False) as editor:
        migration.translate_labels(apps, editor)

    vehicle.refresh_from_db()
    reservation.refresh_from_db()
    assert vehicle.model_id == model.pk
    assert vehicle.model.variant == "Hong Kong Camry HEV E-CVT"
    assert reservation.status == "FAILED_BALANCE"
    assert reservation.failure_reason == "Your balance must be positive."
