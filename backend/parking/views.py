import json
import logging
import math
import secrets
from datetime import datetime
from decimal import Decimal, InvalidOperation
from functools import wraps

from django.conf import settings
from django.db import connection
from django.db.models import Count, Prefetch, Q, Sum
from django.http import JsonResponse
from django.middleware.csrf import get_token
from django.utils import timezone

from . import services as s
from .display import english_message, english_variant
from .locking import mutate, request_digest, resources
from .models import (
    CoinTransaction,
    IdempotencyRecord,
    ParkingAvailability,
    ParkingClaim,
    ParkingLot,
    ParkingSession,
    RateVersion,
    Reservation,
    VehicleModel,
)
from .rules import TYPE_NAMES, DomainError, money_text
from .sync import refresh_for_write, sync_vacancy

logger = logging.getLogger(__name__)


def endpoint(methods, auth=True):
    def decorate(fn):
        @wraps(fn)
        def wrapped(request, **kwargs):
            if request.method not in methods:
                return JsonResponse({"detail": "Method not allowed."}, status=405)
            try:
                request.player = s.authenticate(request.COOKIES.get("parking_session")) if auth else None
                request.data = json.loads(request.body or b"{}") if request.method == "POST" else {}
                if not isinstance(request.data, dict):
                    raise DomainError("The request body must be a JSON object.")
                return fn(request, **kwargs)
            except DomainError as exc:
                return JsonResponse({"detail": exc.detail, "code": exc.code}, status=exc.status)
            except (ValueError, TypeError, KeyError, json.JSONDecodeError):
                return JsonResponse({"detail": "Invalid request fields or timestamp format."}, status=400)
            except Exception:
                logger.exception("Request failed; mutation transaction rolled back")
                return JsonResponse(
                    {"detail": "The service encountered an error. Please try again later."}, status=500
                )

        return wrapped

    return decorate


def key(request):
    return request.headers.get("Idempotency-Key")


def response(result):
    data, status = result
    return JsonResponse(data, status=status)


def cookie(response, name, value, request, httponly=True):
    response.set_cookie(
        name,
        value,
        max_age=settings.COOKIE_MAX_AGE_HOURS * 3600,
        httponly=httponly,
        samesite="Lax",
        secure=request.is_secure(),
    )


@endpoint(["GET"], auth=False)
def bootstrap(request):
    client = request.COOKIES.get("parking_client") or secrets.token_urlsafe(24)
    player = None
    try:
        player = s.player_json(s.authenticate(request.COOKIES.get("parking_session")))
    except DomainError:
        pass
    out = JsonResponse(
        {"csrfToken": get_token(request), "player": player, "vehicle_types": TYPE_NAMES, "simulation": True}
    )
    cookie(out, "parking_client", client, request)
    return out


@endpoint(["GET"], auth=False)
def health(request):
    with connection.cursor() as cursor:
        cursor.execute("SELECT VERSION(), @@transaction_isolation")
        version, isolation = cursor.fetchone()
    return JsonResponse(
        {"status": "ok", "database": "mysql", "version": version, "isolation": isolation, "simulation": True}
    )


@endpoint(["POST"], auth=False)
def auth_action(request, operation):
    client = request.COOKIES.get("parking_client")
    s.require(client and len(client) <= 90, "Load the home page first to initialise your session.", 400)
    fn = s.register if operation == "register" else s.login
    data, status = fn(request.data["nickname"], client, key(request))
    out = JsonResponse({"player": data}, status=status)
    cookie(out, "parking_session", s.auth_token(client, key(request), data["id"]), request)
    return out


def model_json(model):
    return {
        "id": model.pk,
        "type_code": model.type_id,
        "brand": model.brand,
        "name": model.model_name,
        "variant": english_variant(model.variant),
        "height_mm": model.height_mm,
        "price_minor": model.purchase_price,
        "price": money_text(model.purchase_price),
        "recycle_minor": model.recycle_value,
        "recycle_value": money_text(model.recycle_value),
        "source_url": model.spec_source_url,
        "evidence": model.evidence_quote,
        "extracted_at": model.extracted_at.isoformat(),
    }


def availability_json(a, now, detail=False):
    state = s.occupancy(a, now)
    rate = (
        (a.map_rates[0] if a.map_rates else None)
        if hasattr(a, "map_rates")
        else a.rates.filter(enabled=True).order_by("-version").first()
    )
    rules = list(rate.rules.all()) if rate else []
    prices = [r.hourly_hkd for r in rules]
    data = {
        "id": a.pk,
        "type_code": a.type_id,
        "vacancy_type": a.vacancy_type,
        "is_playable": a.is_playable,
        "height_mm": a.effective_height_mm,
        "height_basis": a.height_basis,
        "operator_updated_at": a.operator_lastupdate.isoformat() if a.operator_lastupdate else None,
        "received_at": a.received_at.isoformat() if a.received_at else None,
        "hourly_min": str(min(prices)) if prices else None,
        "hourly_max": str(max(prices)) if prices else None,
        "occupancy": state,
        "can_operate": bool(rate)
        and a.park.opening_status != "CLOSED"
        and a.is_playable
        and state["fresh"]
        and state["exact"]
        and state["effective"] > 0,
    }
    if detail:
        data["opening_rules"] = a.opening_rules
        data["rate_version"] = rate.pk if rate else None
        data["rate_rules"] = (
            list(
                rate.rules.values(
                    "id", "weekdays", "start_minute", "end_minute", "hourly_hkd", "evidence_quote"
                )
            )
            if rate
            else []
        )
    return data


def park_json(park, now, detail=False):
    owner = (
        (park.map_claims[0] if park.map_claims else None)
        if hasattr(park, "map_claims")
        else park.claims.filter(released_at__isnull=True).select_related("player").first()
    )
    availability = (
        park.map_availability
        if hasattr(park, "map_availability")
        else park.availability.filter(service_category="HOURLY").select_related("park")
    )
    data = {
        "id": park.pk,
        "name": park.name_en or park.name_tc,
        "name_en": park.name_en,
        "district": park.district,
        "address": park.address,
        "latitude": park.latitude,
        "longitude": park.longitude,
        "opening_status": park.opening_status,
        "owner": {"id": owner.player_id, "nickname": owner.player.nickname} if owner else None,
        "availability": [availability_json(a, now, detail) for a in availability],
        "source_url": park.source_url,
    }
    if detail:
        from bs4 import BeautifulSoup

        data["remarks"] = {
            k: BeautifulSoup(v, "html.parser").get_text("\n", strip=True) for k, v in park.raw_remark.items()
        }
        data["source_updated_at"] = park.source_updated_at.isoformat() if park.source_updated_at else None
    return data


@endpoint(["GET"], auth=False)
def lots(request, park_id=None):
    now = timezone.now()
    qs = ParkingLot.objects.filter(operational_status="ACTIVE", availability__rates__enabled=True).distinct()
    if park_id:
        park = qs.filter(pk=park_id).first()
        s.require(park, "This car park was not found or is no longer available.", 404)
        return JsonResponse(park_json(park, now, True))
    query = request.GET.get("q", "").strip()
    if query:
        qs = qs.filter(
            Q(name_en__icontains=query) | Q(name_tc__icontains=query) | Q(name_sc__icontains=query)
        )
    if request.GET.get("district"):
        qs = qs.filter(district=request.GET["district"])
    code = request.GET.get("type")
    if code:
        qs = qs.filter(availability__type_id=code, availability__is_playable=True)
    if request.GET.get("bbox"):
        west, south, east, north = map(float, request.GET["bbox"].split(","))
        s.require(
            all(math.isfinite(x) for x in (west, south, east, north))
            and -180 <= west <= east <= 180
            and -90 <= south <= north <= 90,
            "Map bounds must contain valid, ordered longitude and latitude values.",
        )
        qs = qs.filter(longitude__gte=west, longitude__lte=east, latitude__gte=south, latitude__lte=north)
    offset = max(0, int(request.GET.get("offset", 0)))
    limit = min(100, max(1, int(request.GET.get("limit", 50))))
    # Filter height/price/vacancy against the same category, not unrelated joined rows.
    rows = []
    height = int(request.GET.get("height_mm", 0))
    s.require(height >= 0, "Vehicle height cannot be negative.")
    max_price = request.GET.get("max_price")
    try:
        price_limit = Decimal(max_price) if max_price is not None else None
    except InvalidOperation:
        raise s.DomainError("The maximum rate must be a valid number.") from None
    if price_limit is not None:
        s.require(
            price_limit.is_finite() and price_limit >= 0,
            "The maximum rate must be a finite, non-negative number.",
        )

    map_categories = (
        ParkingAvailability.objects.filter(service_category="HOURLY")
        .select_related("park")
        .annotate(map_active_count=Count("parking_sessions", filter=Q(parking_sessions__status="ACTIVE")))
        .prefetch_related(
            Prefetch(
                "reservations",
                queryset=Reservation.objects.filter(status="SCHEDULED", end_at__gt=now),
                to_attr="map_pending",
            ),
            Prefetch(
                "rates",
                queryset=RateVersion.objects.filter(enabled=True)
                .order_by("-version")
                .prefetch_related("rules"),
                to_attr="map_rates",
            ),
        )
    )
    qs = qs.prefetch_related(
        Prefetch("availability", queryset=map_categories, to_attr="map_availability"),
        Prefetch(
            "claims",
            queryset=ParkingClaim.objects.filter(released_at__isnull=True).select_related("player"),
            to_attr="map_claims",
        ),
    )
    for park in qs.order_by("park_id"):
        item = park_json(park, now)
        matches = [a for a in item["availability"] if (not code or a["type_code"] == code)]
        if height:
            matches = [
                a
                for a in matches
                if a["height_basis"] == "ASSUMED_UNLIMITED"
                or (a["height_mm"] is not None and a["height_mm"] >= height)
            ]
        if max_price is not None:
            matches = [
                a for a in matches if a["hourly_max"] is not None and Decimal(a["hourly_max"]) <= price_limit
            ]
        if request.GET.get("available") == "1":
            matches = [a for a in matches if a["can_operate"]]
        if matches:
            rows.append(item)
    return JsonResponse(
        {
            "results": rows[offset : offset + limit],
            "total": len(rows),
            "offset": offset,
            "limit": limit,
            "districts": list(
                ParkingLot.objects.filter(operational_status="ACTIVE")
                .exclude(district="")
                .values_list("district", flat=True)
                .distinct()
                .order_by("district")
            ),
        }
    )


@endpoint(["GET"], auth=False)
def vehicle_models(request):
    return JsonResponse(
        {
            "results": [
                model_json(m) for m in VehicleModel.objects.filter(is_active=True).order_by("type_id", "id")
            ]
        }
    )


@endpoint(["GET", "POST"])
def vehicles(request):
    if request.method == "POST":
        return response(s.purchase(request.player.pk, int(request.data["model_id"]), key(request)))
    return JsonResponse(
        {
            "results": [
                {"id": v.pk, "status": v.status, "model": model_json(v.model)}
                for v in request.player.vehicles.select_related("model").order_by("-id")
            ]
        }
    )


@endpoint(["POST"])
def recycle(request, vehicle_id):
    return response(s.recycle(request.player.pk, vehicle_id, key(request)))


@endpoint(["POST"])
def claim(request, park_id):
    return response(s.claim(request.player.pk, park_id, key(request)))


@endpoint(["GET"])
def my_claims(request):
    rows = []
    for c in request.player.claims.filter(released_at__isnull=True).select_related("park"):
        park = park_json(c.park, timezone.now())
        income = (
            CoinTransaction.objects.filter(
                player=request.player,
                type="PARKING_INCOME",
                reference__in=[
                    f"charge:{x}"
                    for x in ParkingSession.objects.filter(
                        availability__park=c.park, owner_at_start=request.player, charge__isnull=False
                    ).values_list("charge__id", flat=True)
                ],
            ).aggregate(total=Sum("amount"))["total"]
            or 0
        )
        rows.append(
            {
                "id": c.pk,
                "park": park,
                "income": money_text(income),
                "income_minor": income,
                "active_sessions": ParkingSession.objects.filter(
                    availability__park=c.park, status="ACTIVE"
                ).count(),
            }
        )
    return JsonResponse({"results": rows})


def session_json(session):
    charge = getattr(session, "charge", None)
    return {
        "id": session.pk,
        "vehicle_id": session.vehicle_id,
        "park_id": session.availability.park_id,
        "park_name": session.availability.park.name_en or session.availability.park.name_tc,
        "status": session.status,
        "started_at": session.started_at.isoformat(),
        "ended_at": session.ended_at.isoformat() if session.ended_at else None,
        "end_reason": session.end_reason,
        "owner_id_at_start": session.owner_at_start_id,
        "reservation_id": session.reservation_id,
        "charge": s.charge_json(charge) if charge else None,
    }


@endpoint(["GET", "POST"])
def parking_sessions(request):
    if request.method == "POST":
        aid = int(request.data["availability_id"])
        s.get(ParkingAvailability, aid)
        refresh_for_write(aid)
        return response(
            s.start_parking(request.player.pk, int(request.data["vehicle_id"]), aid, key(request))
        )
    qs = (
        ParkingSession.objects.filter(vehicle__player=request.player)
        .select_related("availability__park", "charge")
        .order_by("-id")[:100]
    )
    return JsonResponse({"results": [session_json(x) for x in qs]})


@endpoint(["POST"])
def parking_end(request, session_id):
    return response(s.end_parking(request.player.pk, session_id, key(request)))


@endpoint(["GET", "POST"])
def reservations(request):
    if request.method == "POST":
        aid = int(request.data["availability_id"])
        s.get(ParkingAvailability, aid)
        start = datetime.fromisoformat(request.data["start_at"].replace("Z", "+00:00"))
        end = datetime.fromisoformat(request.data["end_at"].replace("Z", "+00:00"))
        refresh_for_write(aid)
        return response(
            s.reserve(request.player.pk, int(request.data["vehicle_id"]), aid, start, end, key(request))
        )
    qs = (
        Reservation.objects.filter(vehicle__player=request.player)
        .select_related("availability__park")
        .order_by("-id")[:100]
    )
    return JsonResponse(
        {
            "results": [
                {
                    "id": r.pk,
                    "vehicle_id": r.vehicle_id,
                    "park_name": r.availability.park.name_en or r.availability.park.name_tc,
                    "start_at": r.start_at.isoformat(),
                    "end_at": r.end_at.isoformat(),
                    "status": r.status,
                    "failure_reason": english_message(r.failure_reason),
                    "quoted_rate_version_id": r.rate_version_id,
                }
                for r in qs
            ]
        }
    )


@endpoint(["POST"])
def reservation_cancel(request, reservation_id):
    return response(s.cancel_reservation(request.player.pk, reservation_id, key(request)))


@endpoint(["GET"])
def wallet(request):
    request.player.refresh_from_db()
    rows = request.player.transactions.order_by("-id")[:100]
    return JsonResponse(
        {
            "player": s.player_json(request.player),
            "transactions": [
                {
                    "id": x.pk,
                    "type": x.type,
                    "amount_minor": x.amount,
                    "amount": money_text(x.amount),
                    "balance_after": money_text(x.balance_after),
                    "reference": x.reference,
                    "correlation_id": x.correlation_id,
                    "created_at": x.created_at.isoformat(),
                }
                for x in rows
            ],
        }
    )


@endpoint(["POST"], auth=False)
def end_game(request):
    s.require(request.data.get("confirm") is True, "Please confirm that you want to end your game.")
    client_id = request.COOKIES.get("parking_client")
    s.require(client_id and len(client_id) <= 90, "Load the home page first to initialise your session.")
    try:
        player = s.authenticate(request.COOKIES.get("parking_session"))
    except DomainError:
        receipt = IdempotencyRecord.objects.filter(
            scope=f"exit:{client_id}",
            key=key(request),
            request_hash=request_digest({"op": "end_game"}),
        ).first()
        if not receipt:
            raise
        out = JsonResponse(receipt.response, status=receipt.status_code)
    else:
        out = response(s.end_game(player.pk, key(request), client_id=client_id))
    out.delete_cookie("parking_session", samesite="Lax")
    return out


@endpoint(["POST"])
def refresh(request, park_id):
    # A database lease merges requests without holding a transaction during the network fetch.
    def lease():
        qs = ParkingAvailability.objects.filter(park_id=park_id)
        latest = qs.order_by("-last_manual_refresh_at").first()
        s.require(latest, "Car park not found.", 404)
        now = timezone.now()
        if latest.last_manual_refresh_at and (now - latest.last_manual_refresh_at).total_seconds() < 30:
            return {"refresh": False}
        qs.update(last_manual_refresh_at=now)
        return {"refresh": True}

    result, _ = mutate(lambda: resources(parks=[park_id]), lease)
    if result["refresh"]:
        try:
            sync_vacancy(park_id=park_id)
        except Exception:
            return JsonResponse(
                {"detail": "Refresh failed. The previous data has been retained.", "cached": True}, status=503
            )
    return JsonResponse({"refreshed": result["refresh"]})
