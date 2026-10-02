from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest
from parking.rules import charge_blocks, coverage_valid, max_overlap, money_minor, open_during


@pytest.mark.parametrize("seconds,hours", [(599, 0), (600, 0), (601, 1), (3600, 1), (3601, 2), (4200, 2)])
def test_charging_boundaries(seconds, hours):
    start = datetime(2026, 10, 2, tzinfo=timezone.utc)
    rules = [
        {"id": 1, "weekdays": list(range(7)), "start_minute": 0, "end_minute": 1440, "hourly_hkd": "20.25"}
    ]
    result = charge_blocks(start, start + timedelta(seconds=seconds), rules)
    assert result["hours"] == hours
    assert result["total"] == hours * 2025
    assert len(result["lines"]) == hours


def test_half_open_maximum_is_not_total_overlapping_records():
    assert max_overlap([(0, 2), (2, 4), (4, 6)], 0, 6) == 1
    assert max_overlap([(0, 4), (2, 5), (4, 6)], 0, 6) == 2


def test_rates_are_selected_at_hour_block_start_in_hong_kong():
    start = datetime(2026, 10, 2, 15, 30, tzinfo=timezone.utc)  # Friday 23:30 HK
    rules = [
        {"id": 1, "weekdays": [4], "start_minute": 0, "end_minute": 1440, "hourly_hkd": "20"},
        {"id": 2, "weekdays": [5], "start_minute": 0, "end_minute": 1440, "hourly_hkd": "30"},
    ]
    result = charge_blocks(start, start + timedelta(minutes=70), rules)
    assert [x["amount"] for x in result["lines"]] == [2000, 3000]


def test_coverage_and_money():
    full = [{"weekdays": list(range(7)), "start_minute": 0, "end_minute": 1440}]
    assert coverage_valid(full)
    assert not coverage_valid(full + full)
    assert not coverage_valid([{**full[0], "end_minute": 1439}])
    assert money_minor(Decimal("1.005")) == 101
    start = datetime(2026, 10, 2, 15, 30, tzinfo=timezone.utc)
    assert open_during(full, start, start + timedelta(hours=2))
    assert not open_during([], start, start + timedelta(hours=2))


def test_interval_scan_matches_small_bruteforce_reference():
    import random

    rng = random.Random(5003)
    for _ in range(250):
        intervals = [tuple(sorted(rng.sample(range(21), 2))) for _ in range(rng.randrange(12))]
        lower, upper = sorted(rng.sample(range(21), 2))
        reference = max(sum(start <= t < end for start, end in intervals) for t in range(lower, upper))
        assert max_overlap(intervals, lower, upper) == reference
