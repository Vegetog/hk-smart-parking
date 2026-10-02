import hashlib
import hmac
import secrets
import unicodedata
from datetime import timedelta

from django.conf import settings
from django.db.models import Q
from django.utils import timezone

from .locking import mutate, request_digest, resources
from .models import (
    AuthSession,
    ChargeLine,
    CoinTransaction,
    IdempotencyRecord,
    ParkingAvailability,
    ParkingCharge,
    ParkingClaim,
    ParkingLot,
    ParkingSession,
    Player,
    PlayerVehicle,
    Reservation,
    VehicleModel,
)
from .rules import DomainError, charge_blocks, max_overlap, money_minor, money_text, open_during, stale


def require(condition, detail, status=400, code="INVALID_OPERATION"):
    if not condition:
        raise DomainError(detail, status, code)


def get(model, pk):
    try:
        return model.objects.get(pk=pk)
    except (model.DoesNotExist, ValueError, TypeError):
        raise DomainError("Record not found.", 404, "NOT_FOUND") from None


def player_valid(pk):
    player = Player.objects.select_for_update().get(pk=pk)
    require(player.status == "ACTIVE", "This player has ended their game.", 401)
    return player


def player_json(player):
    return {
        "id": player.pk,
        "nickname": player.nickname if player.status == "ACTIVE" else "Former player",
        "balance_minor": player.coin_balance,
        "balance": money_text(player.coin_balance),
    }


def ledger(player, kind, amount, reference, correlation=None):
    player.refresh_from_db()
    player.coin_balance += amount
    player.save(update_fields=["coin_balance"])
    CoinTransaction.objects.create(
        player=player,
        type=kind,
        amount=amount,
        balance_after=player.coin_balance,
        reference=reference,
        correlation_id=correlation or reference,
    )


def issue_session(player_id):
    token = secrets.token_urlsafe(32)
    now = timezone.now()

    def issue():
        player = player_valid(player_id)
        AuthSession.objects.filter(player=player, revoked_at__isnull=True).update(revoked_at=now)
        AuthSession.objects.create(
            player=player,
            token_hash=hashlib.sha256(token.encode()).hexdigest(),
            expires_at=now + timedelta(hours=settings.COOKIE_MAX_AGE_HOURS),
        )
        return player_json(player)

    result, _ = mutate(lambda: resources(players=[player_id]), issue)
    return token, result


def authenticate(token):
    if not token:
        raise DomainError("Please sign in first.", 401, "UNAUTHENTICATED")
    session = (
        AuthSession.objects.select_related("player")
        .filter(
            token_hash=hashlib.sha256(token.encode()).hexdigest(),
            revoked_at__isnull=True,
            expires_at__gt=timezone.now(),
            player__status="ACTIVE",
        )
        .first()
    )
    require(session, "Your session has expired. Sign in again with your nickname.", 401, "UNAUTHENTICATED")
    return session.player


def register(nickname, client_id, key):
    nickname = unicodedata.normalize("NFKC", str(nickname)).strip()
    require(1 <= len(nickname) <= 40, "Your nickname must contain 1–40 characters.")
    normalized = nickname.casefold()
    park_id = (
        ParkingLot.objects.filter(operational_status="ACTIVE", availability__is_playable=True)
        .exclude(pk__in=ParkingClaim.objects.filter(released_at__isnull=True).values("park_id"))
        .order_by("?")
        .values_list("pk", flat=True)
        .first()
    )

    # A replay need not find a new free park. The result is read before operation().
    def create():
        require(
            not Player.objects.filter(active_nickname_key=normalized).exists(),
            "This nickname is already in use. Choose Sign in.",
            409,
            "NICKNAME_TAKEN",
        )
        require(
            park_id is not None,
            "No car park is available for a new player. Please try again later.",
            409,
            "NO_INITIAL_PARK",
        )
        park = get(ParkingLot, park_id)
        require(
            park.operational_status == "ACTIVE" and park.availability.filter(is_playable=True).exists(),
            "This car park is no longer available.",
            409,
        )
        require(
            not ParkingClaim.objects.filter(park=park, released_at__isnull=True).exists(),
            "This car park has just been assigned. Please try again.",
            409,
        )
        player = Player.objects.create(nickname=nickname, active_nickname_key=normalized)
        ledger(player, "SIGNUP_GRANT", money_minor(settings.INITIAL_COIN_BALANCE), f"signup:{player.pk}")
        ParkingClaim.objects.create(player=player, park=park, claim_type="INITIAL", cost=0)
        # Authentication record creation participates in the registration transaction.
        token = auth_token(client_id, key, player.pk)
        AuthSession.objects.create(
            player=player,
            token_hash=hashlib.sha256(token.encode()).hexdigest(),
            expires_at=timezone.now() + timedelta(hours=settings.COOKIE_MAX_AGE_HOURS),
        )
        return player_json(player)

    return mutate(
        lambda: resources(
            parks=[park_id] if park_id else [],
            extras=["0:nickname:" + hashlib.sha256(normalized.encode()).hexdigest()],
        ),
        create,
        scope=f"anon:{client_id}",
        key=key,
        payload={"op": "register", "nickname": nickname},
        status=201,
    )


def auth_token(client_id, key, player_id):
    return hmac.new(
        settings.SECRET_KEY.encode(), f"session:{client_id}:{key}:{player_id}".encode(), hashlib.sha256
    ).hexdigest()


def login(nickname, client_id, key):
    player = nickname_player(nickname)

    def action():
        current = player_valid(player.pk)
        now = timezone.now()
        AuthSession.objects.filter(player=current, revoked_at__isnull=True).update(revoked_at=now)
        token = auth_token(client_id, key, current.pk)
        AuthSession.objects.create(
            player=current,
            token_hash=hashlib.sha256(token.encode()).hexdigest(),
            expires_at=now + timedelta(hours=settings.COOKIE_MAX_AGE_HOURS),
        )
        return player_json(current)

    return mutate(
        lambda: resources(players=[player.pk]),
        action,
        scope=f"anon:{client_id}",
        key=key,
        payload={"op": "login", "nickname": str(nickname).strip().casefold()},
    )


def nickname_player(nickname):
    normalized = unicodedata.normalize("NFKC", str(nickname)).strip().casefold()
    player = Player.objects.filter(active_nickname_key=normalized, status="ACTIVE").first()
    require(player, "Nickname not found. Create a player first.", 404)
    return player


def purchase(player_id, model_id, key):
    def action():
        player = player_valid(player_id)
        model = get(VehicleModel, model_id)
        require(model.is_active, "This vehicle model is no longer available to buy.")
        require(player.coin_balance >= model.purchase_price, "Not enough coins.", code="INSUFFICIENT_BALANCE")
        vehicle = PlayerVehicle.objects.create(
            player=player, model=model, purchased_price=model.purchase_price
        )
        ledger(player, "VEHICLE_PURCHASE", -model.purchase_price, f"vehicle:{vehicle.pk}")
        return {"vehicle_id": vehicle.pk, "player": player_json(player)}

    return mutate(
        lambda: resources(players=[player_id], extras=["0:vehicle-catalog"]),
        action,
        scope=f"player:{player_id}",
        key=key,
        payload={"op": "purchase", "model": model_id},
        status=201,
    )


def recycle(player_id, vehicle_id, key):
    def action():
        player = player_valid(player_id)
        vehicle = get(PlayerVehicle, vehicle_id)
        require(vehicle.player_id == player_id, "You cannot operate another player’s vehicle.", 403)
        require(vehicle.status == "ACTIVE", "This vehicle has already been recycled.", 409)
        require(
            not vehicle.parking_sessions.filter(status="ACTIVE").exists()
            and not vehicle.reservations.filter(status__in=["SCHEDULED", "ACTIVE"]).exists(),
            "End this vehicle’s parking and cancel its reservations before recycling it.",
            409,
        )
        vehicle.status, vehicle.recycled_at = "RECYCLED", timezone.now()
        vehicle.save(update_fields=["status", "recycled_at"])
        ledger(player, "VEHICLE_RECYCLE", vehicle.model.recycle_value, f"vehicle:{vehicle.pk}")
        return {"vehicle_id": vehicle.pk, "player": player_json(player)}

    return mutate(
        lambda: resources(players=[player_id], vehicles=[vehicle_id]),
        action,
        scope=f"player:{player_id}",
        key=key,
        payload={"op": "recycle", "vehicle": vehicle_id},
    )


def claim(player_id, park_id, key):
    def action():
        player = player_valid(player_id)
        park = ParkingLot.objects.select_for_update().get(pk=park_id)
        require(
            park.operational_status == "ACTIVE" and park.availability.filter(is_playable=True).exists(),
            "This car park is unavailable.",
            404,
        )
        require(
            not ParkingClaim.objects.filter(park=park, released_at__isnull=True).exists(),
            "This car park already has an operator.",
            409,
        )
        require(
            player.claims.filter(released_at__isnull=True).count() < settings.MAX_ACTIVE_CLAIMS,
            "You can operate up to 5 car parks.",
            409,
        )
        amount = money_minor(settings.ADDITIONAL_CLAIM_COST)
        require(player.coin_balance >= amount, "Not enough coins.")
        record = ParkingClaim.objects.create(player=player, park=park, claim_type="PAID", cost=amount)
        ledger(player, "PARKING_CLAIM", -amount, f"claim:{record.pk}")
        return {"claim_id": record.pk, "player": player_json(player)}

    get(ParkingLot, park_id)
    return mutate(
        lambda: resources(players=[player_id], parks=[park_id]),
        action,
        scope=f"player:{player_id}",
        key=key,
        payload={"op": "claim", "park": park_id},
        status=201,
    )


def occupancy(availability, now=None, exclude_reservation=None):
    now = now or timezone.now()
    if hasattr(availability, "map_pending"):
        active = availability.map_active_count
        intervals = [
            (r.start_at, r.end_at)
            for r in availability.map_pending
            if r.end_at > now and r.pk != exclude_reservation
        ]
    else:
        active = availability.parking_sessions.filter(status="ACTIVE").count()
        pending = availability.reservations.filter(status="SCHEDULED", end_at__gt=now)
        if exclude_reservation:
            pending = pending.exclude(pk=exclude_reservation)
        intervals = list(pending.values_list("start_at", "end_at"))
    holds = sum(start <= now < end for start, end in intervals)
    exact = availability.vacancy_type == "A" and availability.current_external_vacancy >= 0
    fresh = not stale(availability.operator_lastupdate, now, settings.STALE_AFTER_SECONDS)
    capacity = availability.current_external_vacancy if exact else 0
    future_peak = max_overlap(intervals)
    return {
        "external": availability.current_external_vacancy,
        "active": active,
        "holds": holds,
        "effective": max(0, capacity - active - holds) if exact else None,
        "direct_capacity": max(0, capacity - active - future_peak) if exact else 0,
        "fresh": fresh,
        "exact": exact,
    }


def compatible(player, vehicle, availability, now, reservation=False):
    require(
        player.status == "ACTIVE" and vehicle.status == "ACTIVE",
        "This player or vehicle is no longer active.",
        code="INCOMPATIBLE",
    )
    require(vehicle.player_id == player.pk, "You cannot operate another player’s vehicle.", 403)
    require(player.coin_balance > 0, "Your balance must be positive.", code="BALANCE")
    park = availability.park
    require(
        park.operational_status == "ACTIVE" and park.opening_status != "CLOSED" and availability.is_playable,
        "This car park or vehicle type is unavailable.",
        code="INCOMPATIBLE",
    )
    require(
        not ParkingClaim.objects.filter(park=park, player=player, released_at__isnull=True).exists(),
        "You cannot park at a car park you operate.",
        403,
        "INCOMPATIBLE",
    )
    require(
        availability.type_id == vehicle.model.type_id,
        "This vehicle type is not supported.",
        code="INCOMPATIBLE",
    )
    require(
        availability.height_basis != "UNKNOWN"
        and (
            availability.height_basis == "ASSUMED_UNLIMITED"
            or (
                availability.effective_height_mm is not None
                and vehicle.model.height_mm <= availability.effective_height_mm
            )
        ),
        "The vehicle exceeds the height limit, or the limit is unknown.",
        code="INCOMPATIBLE",
    )
    if park.opening_status != "OPEN":
        require(
            open_during(availability.opening_rules, now, now + timedelta(seconds=1)),
            "The car park is closed or its opening hours are unknown.",
            code="INCOMPATIBLE",
        )
    state = occupancy(availability, now)
    require(state["fresh"] and state["exact"], "Availability data is missing or stale.", code="DATA_STALE")
    require(
        not vehicle.parking_sessions.filter(status="ACTIVE").exists(),
        "This vehicle is already parked.",
        409,
        "INCOMPATIBLE",
    )
    rate = availability.rates.filter(enabled=True).order_by("-version").first()
    require(rate, "No valid hourly rate is available.", code="INCOMPATIBLE")
    return rate, state


def _start(player, vehicle, availability, now, reservation=None):
    rate, state = compatible(player, vehicle, availability, now)
    if reservation:
        # Own hold must not consume its own admission slot.
        state = occupancy(availability, now, reservation.pk)
        older_holds = (
            availability.reservations.filter(status="SCHEDULED", start_at__lte=now, end_at__gt=now)
            .filter(
                Q(start_at__lt=reservation.start_at) | Q(start_at=reservation.start_at, pk__lt=reservation.pk)
            )
            .count()
        )
        require(
            state["external"] - state["active"] - older_holds > 0,
            "No capacity is available now.",
            409,
            "NO_CAPACITY",
        )
    else:
        require(
            not vehicle.reservations.filter(status="SCHEDULED").exists(),
            "This vehicle has a reservation and cannot start open-ended parking.",
            409,
        )
        require(
            state["direct_capacity"] > 0,
            "Capacity is full or held for accepted reservations.",
            409,
            "NO_CAPACITY",
        )
    owner = ParkingClaim.objects.filter(park=availability.park, released_at__isnull=True).first()
    session = ParkingSession.objects.create(
        vehicle=vehicle,
        availability=availability,
        rate_version=rate,
        owner_at_start_id=owner.player_id if owner else None,
        reservation=reservation,
        started_at=now,
    )
    if reservation:
        reservation.status = "ACTIVE"
        reservation.save(update_fields=["status"])
    return session


def start_parking(player_id, vehicle_id, availability_id, key, now=None):
    now = now or timezone.now()
    park_id = get(ParkingAvailability, availability_id).park_id

    def action():
        player = player_valid(player_id)
        availability = ParkingAvailability.objects.select_for_update().get(pk=availability_id)
        session = _start(player, get(PlayerVehicle, vehicle_id), availability, now)
        return {"session_id": session.pk, "occupancy": occupancy(availability, now)}

    return mutate(
        lambda: resources(players=[player_id], parks=[park_id], vehicles=[vehicle_id]),
        action,
        scope=f"player:{player_id}",
        key=key,
        payload={"op": "start", "vehicle": vehicle_id, "availability": availability_id},
        status=201,
    )


def charge_json(charge):
    return {
        "id": charge.pk,
        "session_id": charge.session_id,
        "duration_seconds": charge.actual_duration_seconds,
        "free": charge.grace_exempted,
        "billed_hours": charge.billed_hours,
        "total_minor": charge.total_fee_coins,
        "total": money_text(charge.total_fee_coins),
        "settled_at": charge.settled_at.isoformat(),
        "lines": [
            {
                "hour_index": x.hour_index,
                "block_start_at": x.block_start_at.isoformat(),
                "rate_rule_id": x.rate_rule_id,
                "amount_minor": x.line_fee_coins,
                "amount": money_text(x.line_fee_coins),
            }
            for x in charge.lines.all()
        ],
    }


def _settle(session, at, reason):
    existing = ParkingCharge.objects.filter(session=session).first()
    if existing:
        return existing
    require(session.status == "ACTIVE", "This parking session cannot be settled in its current state.", 409)
    rules = list(
        session.rate_version.rules.values("id", "weekdays", "start_minute", "end_minute", "hourly_hkd")
    )
    result = charge_blocks(
        session.started_at, max(at, session.started_at), rules, settings.FREE_GRACE_SECONDS
    )
    charge = ParkingCharge.objects.create(
        session=session,
        actual_duration_seconds=result["seconds"],
        grace_threshold_seconds=settings.FREE_GRACE_SECONDS,
        grace_exempted=result["hours"] == 0,
        billed_hours=result["hours"],
        total_fee_coins=result["total"],
        settled_at=at,
    )
    ChargeLine.objects.bulk_create(
        [
            ChargeLine(
                charge=charge,
                rate_rule_id=x["rate_rule_id"],
                hour_index=x["hour_index"],
                block_start_at=x["block_start_at"],
                hourly_fee_coins=x["amount"],
                line_fee_coins=x["amount"],
            )
            for x in result["lines"]
        ]
    )
    if result["total"]:
        reference = f"charge:{charge.pk}"
        payer = Player.objects.select_for_update().get(pk=session.vehicle.player_id)
        ledger(payer, "PARKING_FEE", -result["total"], reference)
        if session.owner_at_start_id:
            owner = Player.objects.select_for_update().get(pk=session.owner_at_start_id)
            ledger(owner, "PARKING_INCOME", result["total"], reference)
    session.status, session.ended_at, session.end_reason = "COMPLETED", at, reason
    session.save(update_fields=["status", "ended_at", "end_reason"])
    if session.reservation_id:
        Reservation.objects.filter(pk=session.reservation_id).update(status="COMPLETED")
    return charge


def end_parking(player_id, session_id, key, now=None):
    now = now or timezone.now()
    original = get(ParkingSession, session_id)

    def action():
        player_valid(player_id)
        session = ParkingSession.objects.select_for_update().get(pk=session_id)
        require(session.vehicle.player_id == player_id, "You cannot end another player’s parking.", 403)
        charge = _settle(session, now, "PLAYER")
        return {"charge": charge_json(charge), "player": player_json(get(Player, player_id))}

    return mutate(
        lambda: resources(
            players=[player_id, original.owner_at_start_id],
            parks=[original.availability.park_id],
            vehicles=[original.vehicle_id],
        ),
        action,
        scope=f"player:{player_id}",
        key=key,
        payload={"op": "end", "session": session_id},
    )


def reserve(player_id, vehicle_id, availability_id, start, end, key, now=None):
    now = now or timezone.now()
    require(start.tzinfo is not None and end.tzinfo is not None, "Timestamps must include a time zone.")
    park_id = get(ParkingAvailability, availability_id).park_id

    def action():
        require(
            now + timedelta(minutes=1) <= start <= now + timedelta(hours=24),
            "Reservations must start 1 minute to 24 hours from now.",
        )
        require(
            timedelta(minutes=5) <= end - start <= timedelta(hours=24),
            "Reservation duration must be 5 minutes to 24 hours.",
        )
        player = player_valid(player_id)
        vehicle = get(PlayerVehicle, vehicle_id)
        availability = ParkingAvailability.objects.select_for_update().get(pk=availability_id)
        rate, state = compatible(player, vehicle, availability, now, reservation=True)
        require(
            state["effective"] > 0,
            "No space with an exact available count is available now.",
            409,
            "NO_CAPACITY",
        )
        if availability.opening_rules or availability.park.opening_status != "OPEN":
            require(
                open_during(availability.opening_rules, start, end),
                "The reservation crosses a closed period or unknown opening hours.",
            )
        require(
            not vehicle.reservations.filter(
                status__in=["SCHEDULED", "ACTIVE"], start_at__lt=end, end_at__gt=start
            ).exists(),
            "This vehicle already has an overlapping reservation.",
            409,
        )
        pending = availability.reservations.filter(status="SCHEDULED", start_at__lt=end, end_at__gt=start)
        # All active sessions count conservatively until they actually finish.
        bound = state["external"] - state["active"]
        peak = max_overlap(pending.values_list("start_at", "end_at"), start, end)
        require(peak + 1 <= bound, "This time slot has no remaining capacity.", 409, "NO_CAPACITY")
        record = Reservation.objects.create(
            vehicle=vehicle, availability=availability, rate_version=rate, start_at=start, end_at=end
        )
        return {"reservation_id": record.pk, "status": record.status}

    return mutate(
        lambda: resources(players=[player_id], parks=[park_id], vehicles=[vehicle_id]),
        action,
        scope=f"player:{player_id}",
        key=key,
        payload={
            "op": "reserve",
            "vehicle": vehicle_id,
            "availability": availability_id,
            "start": start.isoformat(),
            "end": end.isoformat(),
        },
        status=201,
    )


def cancel_reservation(player_id, reservation_id, key, now=None):
    now = now or timezone.now()
    record = get(Reservation, reservation_id)

    def action():
        player_valid(player_id)
        reservation = Reservation.objects.select_for_update().get(pk=reservation_id)
        require(
            reservation.vehicle.player_id == player_id, "You cannot cancel another player’s reservation.", 403
        )
        require(
            reservation.status == "SCHEDULED" and now < reservation.start_at,
            "Reservations can only be cancelled before they start.",
            409,
        )
        reservation.status = "CANCELLED"
        reservation.save(update_fields=["status"])
        return {"reservation_id": reservation.pk, "status": reservation.status}

    return mutate(
        lambda: resources(
            players=[player_id], parks=[record.availability.park_id], vehicles=[record.vehicle_id]
        ),
        action,
        scope=f"player:{player_id}",
        key=key,
        payload={"op": "cancel", "reservation": reservation_id},
    )


def process_reservation(reservation_id, now=None):
    now = now or timezone.now()
    initial = get(Reservation, reservation_id)

    def action():
        record = Reservation.objects.select_for_update().get(pk=reservation_id)
        if record.status == "ACTIVE" and record.end_at <= now:
            _settle(record.parking_session, record.end_at, "SCHEDULED")
        elif record.status == "SCHEDULED" and record.start_at <= now:
            if record.end_at <= now:
                record.status, record.failure_reason = (
                    "FAILED_MISSED",
                    "The reservation could not start within its scheduled window.",
                )
                record.save(update_fields=["status", "failure_reason"])
            else:
                try:
                    _start(
                        get(Player, record.vehicle.player_id),
                        record.vehicle,
                        record.availability,
                        now,
                        record,
                    )
                except DomainError as exc:
                    record.status = {
                        "BALANCE": "FAILED_BALANCE",
                        "DATA_STALE": "FAILED_DATA_STALE",
                        "NO_CAPACITY": "FAILED_NO_CAPACITY",
                    }.get(exc.code, "FAILED_INCOMPATIBLE")
                    record.failure_reason = exc.detail
                    record.save(update_fields=["status", "failure_reason"])
        return {"reservation_id": record.pk}

    return mutate(
        lambda: resources(
            players=[initial.vehicle.player_id],
            parks=[initial.availability.park_id],
            vehicles=[initial.vehicle_id],
        ),
        action,
    )


def cleanup_park(park_id, reason, at=None, availability_id=None):
    at = at or timezone.now()

    def action():
        park = ParkingLot.objects.select_for_update().get(pk=park_id)
        availability = park.availability.all()
        if availability_id:
            availability = availability.filter(pk=availability_id)
        elif park.operational_status == "UNAVAILABLE":
            return {"park_id": park_id, "already_unavailable": True}
        for session in ParkingSession.objects.filter(
            availability__in=availability, status="ACTIVE"
        ).select_related("vehicle", "rate_version"):
            _settle(session, at, "SYSTEM_UNAVAILABLE")
        Reservation.objects.filter(availability__in=availability, status="SCHEDULED").update(
            status="CANCELLED_BY_SYSTEM", failure_reason=reason
        )
        availability.update(is_playable=False)
        if not availability_id:
            ParkingClaim.objects.filter(park=park, released_at__isnull=True).update(
                released_at=at, release_reason="SYSTEM_UNAVAILABLE"
            )
            park.operational_status, park.unavailable_reason, park.unavailable_at = "UNAVAILABLE", reason, at
            park.save(update_fields=["operational_status", "unavailable_reason", "unavailable_at"])
        return {"park_id": park_id, "reason": reason}

    return mutate(lambda: resources(parks=[park_id]), action)


def end_game(player_id, key, now=None, client_id=None):
    now = now or timezone.now()

    def discover():
        parks = set(
            ParkingClaim.objects.filter(player_id=player_id, released_at__isnull=True).values_list(
                "park_id", flat=True
            )
        )
        parks.update(
            Reservation.objects.filter(vehicle__player_id=player_id, status="SCHEDULED").values_list(
                "availability__park_id", flat=True
            )
        )
        return resources(players=[player_id], parks=parks)

    def action():
        player = player_valid(player_id)
        require(
            not ParkingSession.objects.filter(vehicle__player=player, status="ACTIVE").exists(),
            "End all your active parking before ending the game.",
            409,
        )
        Reservation.objects.filter(vehicle__player=player, status="SCHEDULED").update(
            status="CANCELLED_BY_PLAYER_EXIT", failure_reason="The player ended their game."
        )
        ParkingClaim.objects.filter(player=player, released_at__isnull=True).update(
            released_at=now, release_reason="PLAYER_EXIT"
        )
        AuthSession.objects.filter(player=player, revoked_at__isnull=True).update(revoked_at=now)
        player.status, player.deleted_at, player.active_nickname_key = "DELETED", now, None
        player.save(update_fields=["status", "deleted_at", "active_nickname_key"])
        if client_id:
            # An exit receipt is not an authenticated session. It only replays this result
            # after the browser has processed the session-cookie deletion.
            IdempotencyRecord.objects.create(
                scope=f"exit:{client_id}",
                key=key,
                request_hash=request_digest({"op": "end_game"}),
                response={"ended": True},
                status_code=200,
            )
        return {"ended": True}

    return mutate(discover, action, scope=f"player:{player_id}", key=key, payload={"op": "end_game"})
