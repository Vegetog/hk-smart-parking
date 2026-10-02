from django.db import migrations


def use_english_source_addresses(apps, schema_editor):
    ParkingLot = apps.get_model("parking", "ParkingLot")
    ExtractionResult = apps.get_model("parking", "ExtractionResult")
    VehicleType = apps.get_model("parking", "VehicleType")
    alias = schema_editor.connection.alias
    for park in ParkingLot.objects.using(alias).iterator():
        published = (
            ExtractionResult.objects.using(alias)
            .filter(park_id=park.pk, status="PASS", raw_import__isnull=False)
            .select_related("raw_import")
            .order_by("-pk")
            .first()
        )
        if published:
            address = published.raw_import.payload.get("displayAddress_en")
            if address:
                ParkingLot.objects.using(alias).filter(pk=park.pk).update(address=address)
    names = {
        "P": "Private car / van",
        "M": "Motorcycle",
        "L": "Light goods vehicle",
        "H": "Heavy goods vehicle",
        "C": "Coach / bus",
        "T": "Container vehicle",
        "B": "Light bus",
    }
    for code, name in names.items():
        VehicleType.objects.using(alias).filter(pk=code).update(type_name=name)


class Migration(migrations.Migration):
    dependencies = [("parking", "0002_exact_identity_collation")]
    operations = [migrations.RunPython(use_english_source_addresses, migrations.RunPython.noop)]
