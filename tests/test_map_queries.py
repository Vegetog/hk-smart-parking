import pytest
from django.db import connection
from django.test import Client
from django.test.utils import CaptureQueriesContext


def test_map_bbox_and_pages_keep_total_and_stable_order(world):
    client = Client()
    result = client.get("/api/parking-lots?offset=1&limit=1").json()
    assert result["total"] == 3
    assert len(result["results"]) == 1
    assert result["results"][0]["id"] == world["parks"][1].pk
    bounded = client.get("/api/parking-lots?bbox=114.19,22.2995,114.21,22.3015").json()
    assert bounded["total"] == 2


@pytest.mark.parametrize(
    "query", ["max_price=NaN", "max_price=abc", "height_mm=-1", "bbox=nan,22,115,23", "bbox=115,22,114,23"]
)
def test_invalid_map_filters_are_client_errors(world, query):
    response = Client().get("/api/parking-lots?" + query)
    assert response.status_code == 400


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
