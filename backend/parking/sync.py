import hashlib
import json
import os
import time
import urllib.error
import urllib.request
from datetime import datetime

import httpx
from django.utils import timezone

from .extraction import SCHEMA_VERSION, extract_park, input_hash, model_name, validate_extraction
from .locking import mutate, resources
from .models import (
    ExtractionResult,
    ParkingAvailability,
    ParkingLot,
    RateRule,
    RateVersion,
    RawImport,
    VacancySnapshot,
    VehicleType,
)
from .rules import HK, TYPE_NAMES
from .services import cleanup_park

BASIC_URL = "http://resource.data.one.gov.hk/td/carpark/basic_info_all.json"
VACANCY_URL = "http://resource.data.one.gov.hk/td/carpark/vacancy_all.json"


def fetch_json(url):
    for attempt in range(3):
        try:
            req = urllib.request.Request(
                url, headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json"}
            )
            with urllib.request.urlopen(req, timeout=30) as response:
                return json.loads(response.read().decode("utf-8-sig"))
        except (urllib.error.URLError, TimeoutError):
            if attempt == 2:
                raise
            time.sleep(2**attempt)


def parse_source_time(value):
    if not value:
        return None
    try:
        at = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return at.replace(tzinfo=HK) if at.tzinfo is None else at
    except (TypeError, ValueError):
        return None


def ensure_types():
    for code, name in TYPE_NAMES.items():
        VehicleType.objects.get_or_create(type_code=code, defaults={"type_name": name})


def import_park(row, extracted=None, force=False):
    """Fetch/LLM before transaction; publish only validated category rules."""
    source_id = str(row["park_id"])
    digest = input_hash(row)
    old = (
        ExtractionResult.objects.filter(
            remark_hash=digest,
            model_version=model_name(),
            schema_version=SCHEMA_VERSION,
            status__in=["PASS", "NO_SUPPORTED_RATE"],
        )
        .order_by("-pk")
        .first()
    )
    # The hash covers every field sent to Gemini, not the source identity.
    # Identical inputs can reuse a validated candidate, while retaining new source audit rows.
    reused = old is not None and not force and extracted is None
    if reused:
        extracted = old.evidence_json.get("model_output", {})
    raw = RawImport.objects.create(
        source_url=os.getenv("BASIC_INFO_URL", BASIC_URL),
        source_id=source_id,
        kind="PARK_BASIC",
        payload=row,
        sha256=digest,
    )
    # Explicit government closure is authoritative even when extraction is unavailable.
    if (row.get("opening_status") or "").upper() == "CLOSED":

        def close_source():
            if ParkingLot.objects.filter(pk=source_id).exists():
                ParkingLot.objects.filter(pk=source_id).update(
                    opening_status="CLOSED", last_seen_at=timezone.now(), missing_sync_count=0
                )
                cleanup_park(source_id, "SOURCE_CLOSED")
            return {}

        mutate(lambda: resources(parks=[source_id]), close_source)
    output = None
    rejected = []
    try:
        output = extracted if extracted is not None else extract_park(row)
        accepted, rejected = validate_extraction(row, output)
        if any(item["validation_errors"] for item in rejected):
            raise ValueError("model output failed deterministic evidence/field validation")
    except Exception as exc:
        # The exception type is sufficient here; request headers and key material never enter logs.
        ExtractionResult.objects.create(
            source_id=source_id,
            raw_import=raw,
            remark_hash=digest,
            model_version=model_name(),
            schema_version=SCHEMA_VERSION,
            status="ERROR",
            evidence_json={"model_output": output, "rejected": rejected},
            error=(
                str(exc)
                if isinstance(exc, RuntimeError) and str(exc).startswith("Gemini ")
                else type(exc).__name__
            ),
        )
        return {"park_id": source_id, "status": "ERROR", "error": type(exc).__name__}

    def publish():
        now = timezone.now()
        current = ParkingLot.objects.filter(pk=source_id).first()
        status = "PASS" if accepted else "NO_SUPPORTED_RATE"
        evidence = ExtractionResult.objects.create(
            source_id=source_id,
            park=current,
            raw_import=raw,
            remark_hash=digest,
            model_version=model_name(),
            schema_version=SCHEMA_VERSION,
            status=status,
            evidence_json={
                "model_output": output,
                "accepted": accepted,
                "rejected": rejected,
                "reused_extraction_id": old.pk if reused else None,
            },
        )
        if not accepted:
            if current:
                RateVersion.objects.filter(availability__park=current, enabled=True).update(enabled=False)
                cleanup_park(source_id, "NO_SUPPORTED_RATE", now)
            return {"park_id": source_id, "status": status, "published_types": []}
        defaults = {
            "name_en": row.get("name_en") or source_id,
            "name_tc": row.get("name_tc") or "",
            "name_sc": row.get("name_sc") or "",
            "address": row.get("displayAddress_tc") or row.get("displayAddress_en") or "",
            "district": row.get("district_en") or "",
            "latitude": row["latitude"],
            "longitude": row["longitude"],
            "opening_status": (row.get("opening_status") or "").upper(),
            "raw_height": row.get("height"),
            "raw_remark": {lang: row.get(f"remark_{lang}") or "" for lang in ("en", "tc", "sc")},
            "remark_hash": digest,
            "source_url": os.getenv("BASIC_INFO_URL", BASIC_URL),
            "last_seen_at": now,
            "missing_sync_count": 0,
            "source_updated_at": now,
        }
        park, _ = ParkingLot.objects.update_or_create(park_id=source_id, defaults=defaults)
        evidence.park = park
        evidence.save(update_fields=["park"])
        accepted_types = {c["type_code"] for c in accepted}
        for unavailable in park.availability.exclude(type_id__in=accepted_types):
            unavailable.rates.filter(enabled=True).update(enabled=False)
            cleanup_park(source_id, "CATEGORY_RULE_UNSUPPORTED", now, unavailable.pk)
        for category in accepted:
            availability, _ = ParkingAvailability.objects.get_or_create(
                park=park, type_id=category["type_code"], service_category="HOURLY"
            )
            # Disabled C inventory stays blocked until the external status recovers.
            availability.is_playable = availability.vacancy_type != "C"
            availability.height_basis = category["height_basis"]
            availability.effective_height_mm = category["height_mm"]
            availability.opening_rules = category["opening_rules"]
            availability.save(
                update_fields=["is_playable", "height_basis", "effective_height_mm", "opening_rules"]
            )
            latest = availability.rates.order_by("-version").first()
            if not latest or not latest.enabled or latest.extraction.remark_hash != digest:
                availability.rates.update(enabled=False)
                version = RateVersion.objects.create(
                    availability=availability,
                    extraction=evidence,
                    version=(latest.version + 1 if latest else 1),
                    effective_from=now,
                )
                RateRule.objects.bulk_create(
                    [
                        RateRule(
                            rate_version=version,
                            **{
                                k: r[k]
                                for k in (
                                    "weekdays",
                                    "start_minute",
                                    "end_minute",
                                    "hourly_hkd",
                                    "evidence_quote",
                                )
                            },
                        )
                        for r in category["hourly_rules"]
                    ]
                )
        if park.opening_status == "CLOSED":
            cleanup_park(source_id, "SOURCE_CLOSED", now)
        elif park.availability.filter(is_playable=True).exists():
            park.operational_status, park.unavailable_reason, park.unavailable_at = "ACTIVE", "", None
            park.save(update_fields=["operational_status", "unavailable_reason", "unavailable_at"])
        return {"park_id": source_id, "status": status, "published_types": sorted(accepted_types)}

    result, _ = mutate(lambda: resources(parks=[source_id]), publish)
    return result


def sync_vacancy(payload=None, park_id=None):
    url = os.getenv("VACANCY_URL", VACANCY_URL)
    if park_id:
        url = url.rsplit("/", 1)[0] + f"/vacancy_{park_id}.json"
    payload = payload if payload is not None else fetch_json(url)
    rows = payload.get("car_park")
    if not isinstance(rows, list):
        raise ValueError("Incomplete vacancy response")
    now = timezone.now()
    updated = 0
    for row in rows:
        pid = str(row["park_id"])
        if not ParkingLot.objects.filter(pk=pid).exists():
            continue

        def update(row=row, pid=pid):
            count = 0
            for vehicle in row.get("vehicle_type", []):
                if vehicle.get("type") not in TYPE_NAMES:
                    continue
                for service in vehicle.get("service_category", []):
                    availability = ParkingAvailability.objects.filter(
                        park_id=pid, type_id=vehicle["type"], service_category=service.get("category")
                    ).first()
                    if not availability:
                        continue
                    at = parse_source_time(service.get("lastupdate"))
                    vacancy = service.get("vacancy", -1)
                    if isinstance(vacancy, bool) or not isinstance(vacancy, int):
                        vacancy = -1
                    kind = service.get("vacancy_type") or "UNKNOWN"
                    digest = hashlib.sha256(json.dumps(service, sort_keys=True).encode()).hexdigest()
                    VacancySnapshot.objects.create(
                        availability=availability,
                        vacancy_type=kind,
                        external_vacancy=vacancy,
                        operator_lastupdate=at,
                        received_at=now,
                        raw_payload_hash=digest,
                    )
                    # Late responses are retained as history but do not regress the current snapshot.
                    if at and availability.operator_lastupdate and at < availability.operator_lastupdate:
                        continue
                    availability.current_external_vacancy, availability.vacancy_type = vacancy, kind
                    availability.operator_lastupdate, availability.received_at = at, now
                    availability.save(
                        update_fields=[
                            "current_external_vacancy",
                            "vacancy_type",
                            "operator_lastupdate",
                            "received_at",
                        ]
                    )
                    count += 1
            park = ParkingLot.objects.get(pk=pid)
            published = park.availability.filter(service_category="HOURLY", rates__enabled=True).distinct()
            if published.exists() and not published.exclude(vacancy_type="C").exists():
                cleanup_park(pid, "ALL_CATEGORIES_CLOSED", now)
            else:
                for availability in published.filter(vacancy_type="C", is_playable=True):
                    cleanup_park(pid, "CATEGORY_CLOSED", now, availability.pk)
                if park.opening_status != "CLOSED":
                    published.exclude(vacancy_type="C").exclude(height_basis="UNKNOWN").update(
                        is_playable=True
                    )
                    if (
                        park.operational_status == "UNAVAILABLE"
                        and park.unavailable_reason == "ALL_CATEGORIES_CLOSED"
                        and published.filter(is_playable=True).exists()
                    ):
                        park.operational_status, park.unavailable_reason, park.unavailable_at = (
                            "ACTIVE",
                            "",
                            None,
                        )
                        park.save(
                            update_fields=["operational_status", "unavailable_reason", "unavailable_at"]
                        )
            return {"count": count}

        result, _ = mutate(lambda pid=pid: resources(parks=[pid]), update)
        updated += result["count"]
    return {"updated": updated, "received_at": now.isoformat()}


def refresh_for_write(availability_id):
    availability = ParkingAvailability.objects.select_related("park").get(pk=availability_id)
    if not availability.received_at or (timezone.now() - availability.received_at).total_seconds() > 60:
        try:
            sync_vacancy(park_id=availability.park_id)
        except (httpx.HTTPError, ValueError, urllib.error.URLError, TimeoutError):
            # The transaction still enforces source-time freshness; no fake timestamp update.
            pass
