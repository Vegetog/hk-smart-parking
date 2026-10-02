"""Pure, deterministic business rules. Money is always integer minor coins."""

import math
from datetime import timedelta
from decimal import ROUND_HALF_UP, Decimal
from zoneinfo import ZoneInfo

HK = ZoneInfo("Asia/Hong_Kong")
TYPE_NAMES = {
    "P": "Private car / van",
    "M": "Motorcycle",
    "L": "Light goods vehicle",
    "H": "Heavy goods vehicle",
    "C": "Coach / bus",
    "T": "Container vehicle",
    "B": "Light bus",
}


class DomainError(Exception):
    def __init__(self, detail, status=400, code="INVALID_OPERATION"):
        super().__init__(detail)
        self.detail, self.status, self.code = detail, status, code


def money_minor(value, ratio=1):
    return int(
        (Decimal(str(value)) * Decimal(str(ratio)) * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    )


def money_text(minor):
    return f"{Decimal(minor) / 100:.2f}"


def max_overlap(intervals, start=None, end=None):
    events = []
    for a, b in intervals:
        a = max(a, start) if start is not None else a
        b = min(b, end) if end is not None else b
        if a < b:
            events.extend([(a, 1), (b, -1)])
    count = peak = 0
    for _, delta in sorted(events):  # End (-1) sorts before start (+1).
        count += delta
        peak = max(peak, count)
    return peak


def stale(operator_time, now, limit=300):
    return (
        operator_time is None
        or (now - operator_time).total_seconds() > limit
        or operator_time > now + timedelta(seconds=60)
    )


def rule_at(rules, at):
    local = at.astimezone(HK)
    minute = local.hour * 60 + local.minute
    matches = [
        r for r in rules if local.weekday() in r["weekdays"] and r["start_minute"] <= minute < r["end_minute"]
    ]
    if len(matches) != 1:
        raise DomainError("No unique valid rate covers this time period.", code="RATE_GAP")
    return matches[0]


def coverage_valid(rules):
    for day in range(7):
        intervals = sorted((r["start_minute"], r["end_minute"]) for r in rules if day in r["weekdays"])
        cursor = 0
        for a, b in intervals:
            if a != cursor or not 0 <= a < b <= 1440:
                return False
            cursor = b
        if cursor != 1440:
            return False
    return True


def open_during(rules, start, end):
    """Cover every instant, including partial minutes, across local-day boundaries."""
    if not rules:
        return False
    cursor = start
    while cursor < end:
        local = cursor.astimezone(HK)
        minute = local.hour * 60 + local.minute
        ends = [
            r["end_minute"]
            for r in rules
            if local.weekday() in r["weekdays"] and r["start_minute"] <= minute < r["end_minute"]
        ]
        if not ends:
            return False
        midnight = local.replace(hour=0, minute=0, second=0, microsecond=0)
        cursor = min(end, midnight + timedelta(minutes=max(ends)))
    return True


def charge_blocks(start, end, rules, grace_seconds=600, ratio=1):
    seconds = max(0, (end - start).total_seconds())
    if seconds <= grace_seconds:
        return {"seconds": math.ceil(seconds), "hours": 0, "total": 0, "lines": []}
    hours = math.ceil(seconds / 3600)
    lines = []
    for i in range(hours):
        block = start + timedelta(hours=i)
        rule = rule_at(rules, block)
        lines.append(
            {
                "hour_index": i,
                "block_start_at": block,
                "rate_rule_id": rule["id"],
                "amount": money_minor(rule["hourly_hkd"], ratio),
            }
        )
    return {
        "seconds": math.ceil(seconds),
        "hours": hours,
        "total": sum(x["amount"] for x in lines),
        "lines": lines,
    }
