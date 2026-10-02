from datetime import timedelta
from unittest.mock import patch

import pytest
from django.test import Client
from parking import services
from parking.models import AuthSession, CoinTransaction, ParkingClaim, Player, PlayerVehicle


def signed_client(world):
    client = Client(enforce_csrf_checks=True)
    csrf = client.get("/api/bootstrap").json()["csrfToken"]
    response = client.post(
        "/api/sessions",
        {"nickname": world["players"][0].nickname},
        content_type="application/json",
        HTTP_X_CSRFTOKEN=csrf,
        HTTP_IDEMPOTENCY_KEY="login-api",
    )
    assert response.status_code == 200
    return client, csrf


def test_csrf_session_and_ownership(world):
    before_grants = CoinTransaction.objects.filter(type="SIGNUP_GRANT").count()
    client, csrf = signed_client(world)
    assert CoinTransaction.objects.filter(type="SIGNUP_GRANT").count() == before_grants
    assert Client().get("/api/my/vehicles").status_code == 401
    own_park = client.post(
        "/api/parking-sessions",
        {"vehicle_id": world["vehicles"][0].pk, "availability_id": world["parks"][0].availability.get().pk},
        content_type="application/json",
        HTTP_X_CSRFTOKEN=csrf,
        HTTP_IDEMPOTENCY_KEY="own-park",
    )
    assert own_park.status_code == 403
    assert (
        client.post(
            "/api/vehicles",
            {"model_id": world["model"].pk},
            content_type="application/json",
            HTTP_IDEMPOTENCY_KEY="buy",
        ).status_code
        == 403
    )
    wrong = client.post(
        f"/api/vehicles/{world['vehicles'][1].pk}/recycle",
        {},
        content_type="application/json",
        HTTP_X_CSRFTOKEN=csrf,
        HTTP_IDEMPOTENCY_KEY="wrong-owner",
    )
    assert wrong.status_code == 403
    assert PlayerVehicle.objects.get(pk=world["vehicles"][1].pk).status == "ACTIVE"
    assert client.cookies["parking_session"]["httponly"]
    public = client.get(f"/api/parking-lots/{world['parks'][0].pk}").json()
    assert set(public["owner"]) == {"id", "nickname"}


def test_purchase_api_idempotency(world):
    client, csrf = signed_client(world)
    kwargs = dict(content_type="application/json", HTTP_X_CSRFTOKEN=csrf, HTTP_IDEMPOTENCY_KEY="buy-once")
    first = client.post("/api/vehicles", {"model_id": world["model"].pk}, **kwargs)
    replay = client.post("/api/vehicles", {"model_id": world["model"].pk}, **kwargs)
    assert first.status_code == replay.status_code == 201
    assert first.json() == replay.json()
    assert CoinTransaction.objects.filter(type="VEHICLE_PURCHASE").count() == 1


def test_end_game_can_replay_after_cookie_revocation_without_restoring_access(world):
    client, csrf = signed_client(world)
    kwargs = dict(content_type="application/json", HTTP_X_CSRFTOKEN=csrf, HTTP_IDEMPOTENCY_KEY="exit-once")
    first = client.post("/api/end-game", {"confirm": True}, **kwargs)
    assert first.status_code == 200
    replay = client.post("/api/end-game", {"confirm": True}, **kwargs)
    assert replay.status_code == 200 and replay.json() == first.json()
    assert client.get("/api/my/vehicles").status_code == 401
    kwargs["HTTP_IDEMPOTENCY_KEY"] = "unknown-exit"
    assert client.post("/api/end-game", {"confirm": True}, **kwargs).status_code == 401
    kwargs["HTTP_IDEMPOTENCY_KEY"] = "exit-once"
    client.cookies["parking_client"] = "different-browser"
    assert client.post("/api/end-game", {"confirm": True}, **kwargs).status_code == 401


def test_registration_rolls_back_on_session_failure(world):
    before = (Player.objects.count(), CoinTransaction.objects.count(), ParkingClaim.objects.count())
    with patch.object(AuthSession.objects, "create", side_effect=RuntimeError("injected failure")):
        with pytest.raises(RuntimeError):
            services.register("Rollback tester", "rollback-client", "signup")
    assert before == (Player.objects.count(), CoinTransaction.objects.count(), ParkingClaim.objects.count())


def test_settlement_rolls_back_both_wallets_on_income_failure(world):
    player, owner = world["players"]
    started, _ = services.start_parking(
        player.pk,
        world["vehicles"][0].pk,
        world["parks"][1].availability.get().pk,
        "start-fault",
        world["now"],
    )
    original = services.ledger

    def fail_income(p, kind, *args, **kwargs):
        if kind == "PARKING_INCOME":
            raise RuntimeError("injected income failure")
        return original(p, kind, *args, **kwargs)

    with patch("parking.services.ledger", side_effect=fail_income), pytest.raises(RuntimeError):
        services.end_parking(
            player.pk, started["session_id"], "end-fault", world["now"] + timedelta(seconds=601)
        )
    player.refresh_from_db()
    owner.refresh_from_db()
    assert player.coin_balance == owner.coin_balance == 1000000
    assert not CoinTransaction.objects.filter(type__in=["PARKING_FEE", "PARKING_INCOME"]).exists()
    from parking.models import ParkingCharge, ParkingSession

    assert not ParkingCharge.objects.exists()
    assert ParkingSession.objects.get(pk=started["session_id"]).status == "ACTIVE"


def test_specification_update_never_changes_owned_vehicle(world):
    from parking.catalog import publish_vehicle

    model = world["model"]
    identity = {k: getattr(model, k) for k in ("type_id", "brand", "model_name", "variant")}
    facts = {
        k: getattr(model, k)
        for k in (
            "height_mm",
            "purchase_price",
            "recycle_value",
            "spec_source_url",
            "evidence_quote",
            "provenance",
        )
    }
    facts["height_mm"] = 2500
    result = publish_vehicle(identity, facts)
    world["vehicles"][0].refresh_from_db()
    model.refresh_from_db()
    assert result["model_id"] != model.pk
    assert not model.is_active
    assert world["vehicles"][0].model.height_mm == 1500
