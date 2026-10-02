"""Vehicle specifications are immutable once referenced by a player vehicle."""

from django.utils import timezone

from .locking import mutate
from .models import VehicleModel


def publish_vehicle(identity, facts):
    def publish():
        current = VehicleModel.objects.filter(**identity, is_active=True).first()
        same = (
            current
            and all(
                getattr(current, key) == facts[key]
                for key in ("height_mm", "purchase_price", "recycle_value", "spec_source_url")
            )
            and current.provenance.get("source_sha256") == facts["provenance"].get("source_sha256")
        )
        if same:
            return {"model_id": current.pk, "created": False}
        VehicleModel.objects.filter(**identity, is_active=True).update(is_active=False)
        model = VehicleModel.objects.create(**identity, **facts, extracted_at=timezone.now(), is_active=True)
        return {"model_id": model.pk, "created": True}

    return mutate(lambda: {"0:vehicle-catalog"}, publish)[0]
