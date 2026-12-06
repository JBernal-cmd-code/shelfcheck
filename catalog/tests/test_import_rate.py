"""BR16: the current import rate is the newest one already in effect."""

from datetime import timedelta
from decimal import Decimal as D

import pytest
from django.utils import timezone

from catalog.models import ImportRate


def add(days_from_today, percent):
    return ImportRate.objects.create(
        effective_date=timezone.localdate() + timedelta(days=days_from_today),
        rate_percent=D(percent),
    )


@pytest.mark.django_db
def test_newest_rate_in_effect_is_current():
    add(-200, "10")
    newest = add(-30, "12.5")
    assert ImportRate.current() == newest


@pytest.mark.django_db
def test_future_dated_rate_is_ignored_until_its_day():
    in_effect = add(-30, "12.5")
    add(1, "20")
    assert ImportRate.current() == in_effect


@pytest.mark.django_db
def test_rate_effective_today_is_current():
    today = add(0, "15")
    add(-30, "12.5")
    assert ImportRate.current() == today


@pytest.mark.django_db
def test_no_rate_in_effect_means_none():
    add(5, "12.5")
    assert ImportRate.current() is None
