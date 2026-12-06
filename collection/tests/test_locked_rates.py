"""BR11: a Japan-store purchase keeps the rates it was recorded with. US purchases have none."""

from datetime import date
from decimal import Decimal

import pytest
from django.utils import timezone

from catalog.models import ImportRate
from pricing.models import ExchangeRate


@pytest.mark.django_db
def test_japan_purchase_locks_todays_rates_and_later_changes_dont_touch_it(
    make_purchase, japan_store, rates
):
    purchase = make_purchase(store=japan_store, yen_price=Decimal(19800))
    purchase.refresh_from_db()
    assert purchase.locked_exchange_rate == Decimal("0.0062093")
    assert purchase.locked_import_rate == Decimal("12.5")

    # The rates change, and the collector later edits the purchase.
    ExchangeRate.objects.create(
        rate=Decimal("0.0070000"), rate_date=date(2026, 12, 5), fetched_at=timezone.now()
    )
    ImportRate.objects.create(effective_date=date(2026, 12, 1), rate_percent=Decimal(20))
    purchase.actual_cost = Decimal("190.00")
    purchase.full_clean()
    purchase.save()

    purchase.refresh_from_db()
    assert purchase.locked_exchange_rate == Decimal("0.0062093")
    assert purchase.locked_import_rate == Decimal("12.5")


@pytest.mark.django_db
def test_us_purchase_leaves_both_locked_rates_empty(make_purchase, us_store, rates):
    purchase = make_purchase(store=us_store)
    purchase.refresh_from_db()
    assert purchase.locked_exchange_rate is None
    assert purchase.locked_import_rate is None
