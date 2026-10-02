"""Canonical resource locks plus transaction-scoped idempotency.

Discovery is repeated under locks: a changed participant set restarts the transaction,
preventing a cleanup/claim race from bypassing wallet locks.
"""

import hashlib
import json
import time

from django.db import IntegrityError, OperationalError, transaction

from .models import IdempotencyRecord, ParkingClaim, ParkingSession, Reservation, ResourceLock
from .rules import DomainError


def resources(players=(), parks=(), vehicles=(), extras=()):
    player_ids = {int(x) for x in players if x is not None}
    park_ids = {str(x) for x in parks}
    vehicle_ids = {int(x) for x in vehicles}
    if park_ids:
        player_ids.update(
            ParkingClaim.objects.filter(park_id__in=park_ids, released_at__isnull=True).values_list(
                "player_id", flat=True
            )
        )
        sessions = ParkingSession.objects.filter(availability__park_id__in=park_ids, status="ACTIVE")
        player_ids.update(sessions.values_list("vehicle__player_id", flat=True))
        player_ids.update(x for x in sessions.values_list("owner_at_start_id", flat=True) if x)
        vehicle_ids.update(sessions.values_list("vehicle_id", flat=True))
        reservations = Reservation.objects.filter(availability__park_id__in=park_ids, status="SCHEDULED")
        player_ids.update(reservations.values_list("vehicle__player_id", flat=True))
        vehicle_ids.update(reservations.values_list("vehicle_id", flat=True))
    return (
        set(extras)
        | {f"1:player:{x:020}" for x in player_ids}
        | {f"2:park:{x}" for x in park_ids}
        | {f"3:vehicle:{x:020}" for x in vehicle_ids}
    )


class RetryDiscovery(Exception):
    pass


def request_digest(payload):
    return hashlib.sha256(
        json.dumps(payload, sort_keys=True, ensure_ascii=False, default=str).encode()
    ).hexdigest()


def mutate(discover, operation, *, scope=None, key=None, payload=None, status=200):
    if scope is not None and (not key or len(key) > 100):
        raise DomainError(
            "Write requests require an Idempotency-Key of 1–100 characters.", code="IDEMPOTENCY_REQUIRED"
        )
    digest = request_digest(payload)
    idem_lock = f"0:idem:{hashlib.sha256(f'{scope}:{key}'.encode()).hexdigest()}" if scope else None
    for attempt in range(5):
        keys = discover()
        if idem_lock:
            keys.add(idem_lock)
        # Resource rows are durable coordination objects; creation is outside the business transaction.
        ResourceLock.objects.bulk_create([ResourceLock(key=k) for k in sorted(keys)], ignore_conflicts=True)
        try:
            with transaction.atomic():
                for k in sorted(keys):
                    ResourceLock.objects.select_for_update().get(pk=k)
                if not discover().issubset(keys):
                    raise RetryDiscovery()
                if scope:
                    record = IdempotencyRecord.objects.filter(scope=scope, key=key).first()
                    if record:
                        if record.request_hash != digest:
                            raise DomainError(
                                "An idempotency key cannot be reused for a different request.",
                                409,
                                "IDEMPOTENCY_MISMATCH",
                            )
                        return record.response, record.status_code
                result = operation()
                if scope:
                    IdempotencyRecord.objects.create(
                        scope=scope, key=key, request_hash=digest, response=result, status_code=status
                    )
                return result, status
        except RetryDiscovery:
            continue
        except OperationalError as exc:
            if exc.args[0] not in (1205, 1213):
                raise
            time.sleep(0.01 * (attempt + 1))
        except IntegrityError as exc:
            raise DomainError(
                "The resource has changed. Please submit a new request.", 409, "CONSTRAINT_CONFLICT"
            ) from exc
    raise DomainError(
        "Concurrent activity prevented this action. Please try again shortly.", 409, "RETRYABLE_CONFLICT"
    )
