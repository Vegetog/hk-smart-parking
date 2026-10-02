from django.db import connection
from django.test import Client
from django.test.utils import CaptureQueriesContext


def test_map_batch_query_count_and_same_category_filters(world):
    with CaptureQueriesContext(connection) as queries:
        response = Client().get("/api/parking-lots?type=P&height_mm=1500&max_price=21&available=1")
    assert response.status_code == 200
    assert response.json()["total"] == 3
    assert len(queries) <= 8
    assert Client().get("/api/parking-lots?type=M&height_mm=1500").json()["total"] == 0
    assert Client().get("/api/parking-lots?height_mm=2500").json()["total"] == 0


def test_open_source_can_accept_booking_without_invented_opening_hours(world):
    from datetime import timedelta

    from parking.services import reserve

    a = world["parks"][2].availability.get()
    a.opening_rules = []
    a.save()
    now = world["now"]
    result, status = reserve(
        world["players"][0].pk,
        world["vehicles"][0].pk,
        a.pk,
        now + timedelta(minutes=2),
        now + timedelta(minutes=8),
        "open-source",
        now,
    )
    assert status == 201
    assert result["status"] == "SCHEDULED"
    a.refresh_from_db()
    assert a.opening_rules == []
