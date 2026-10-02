from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest
from django.db import close_old_connections
from parking import services as s
from parking.locking import mutate
from parking.models import CoinTransaction, IdempotencyRecord, Player
from parking.rules import DomainError


def test_nickname_normalization_preserves_distinct_accents(db):
    plain = Player.objects.create(nickname="Jose", active_nickname_key="jose")
    accented = Player.objects.create(nickname="José", active_nickname_key="josé")
    assert s.nickname_player(" ＪＯＳＥ ").pk == plain.pk
    assert s.nickname_player(" JOSÉ ").pk == accented.pk


@pytest.mark.parametrize(
    "left,right",
    [
        (("scope", "Request"), ("scope", "request")),
        (("scope", "request"), ("scope", "request ")),
        (("Browser-A", "request"), ("Browser-a", "request")),
    ],
)
def test_opaque_idempotency_identifiers_are_exact(db, left, right):
    for scope, key in (left, right):
        result, _ = mutate(
            lambda: set(),
            lambda key=key: {"created": key},
            scope=scope,
            key=key,
            payload={"op": "identity-test"},
        )
        assert result["created"] == key
    assert IdempotencyRecord.objects.count() == 2


@pytest.mark.django_db(transaction=True)
def test_concurrent_canonical_nickname_has_one_signup(world):
    barrier = Barrier(2)

    def attempt(item):
        close_old_connections()
        barrier.wait()
        try:
            return s.register(item, item, "signup")[1]
        except DomainError as exc:
            return exc.status
        finally:
            close_old_connections()

    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(attempt, [" ＡＬＩＣＥ ", "alice"]))
    assert sorted(results) == [201, 409]
    player = Player.objects.get(active_nickname_key="alice")
    assert CoinTransaction.objects.filter(player=player, type="SIGNUP_GRANT").count() == 1
