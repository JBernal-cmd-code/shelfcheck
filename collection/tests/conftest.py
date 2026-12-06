from datetime import date
from decimal import Decimal

import pytest
from django.utils import timezone

from catalog.models import ImportRate, Store
from collection.models import Purchase
from pricing.models import ExchangeRate


@pytest.fixture
def rates(db):
    """A fresh saved exchange rate (so nothing is fetched) and the research import rate."""
    ImportRate.objects.create(effective_date=date(2026, 7, 24), rate_percent=Decimal("12.5"))
    return ExchangeRate.objects.create(
        rate=Decimal("0.0062093"), rate_date=date(2026, 12, 4), fetched_at=timezone.now()
    )


@pytest.fixture
def figure(make_figure):
    return make_figure("Frieren 1/7 Scale Figure", release_date=date(2025, 9, 30))


@pytest.fixture
def us_store(make_store):
    return make_store("Sideshow")


@pytest.fixture
def japan_store(make_store):
    return make_store("Doorzo", Store.Region.JAPAN)


@pytest.fixture
def make_purchase(db, collector, figure, us_store):
    """Save a purchase through full_clean() so the model rules run. A US-store order by default;
    pass `status` to place it there directly (test setup only, skipping advance_to())."""

    def make(*, status=None, user=None, store=None, **fields):
        fields.setdefault("estimated_cost", Decimal("180.00"))
        fields.setdefault("order_date", date(2026, 11, 1))
        fields.setdefault("figure", figure)
        purchase = Purchase(user=user or collector, store=store or us_store, **fields)
        purchase.full_clean()
        purchase.save()
        if status is not None:
            Purchase.objects.filter(pk=purchase.pk).update(status=status)
            purchase.refresh_from_db()
        return purchase

    return make
