"""BR13: a store is flagged when >= 3 of its last 10 purchases with an actual cost are over
estimate (BR12), across all collectors."""

from datetime import date, timedelta
from decimal import Decimal as D

import pytest

from collection.services import has_fee_warning, store_has_fee_warning

START = date(2026, 1, 1)
OVER = (D("100.00"), D("120.00"))
FAIR = (D("100.00"), D("100.00"))


def history(*pairs):
    """(order date, estimated, actual) triples, one day apart, oldest first."""
    return [(START + timedelta(days=i), est, act) for i, (est, act) in enumerate(pairs)]


def test_three_over_estimate_flags_the_store_and_two_do_not():
    assert has_fee_warning(history(OVER, OVER, FAIR, FAIR)) is False
    assert has_fee_warning(history(OVER, OVER, OVER, FAIR)) is True


def test_purchases_without_an_actual_cost_are_ignored():
    not_costed = (D("100.00"), None)
    # Two over estimate among ten uncosted ones: still under the minimum.
    assert has_fee_warning(history(OVER, *[not_costed] * 10, OVER, FAIR)) is False
    # Uncosted purchases don't push older costed ones out of the window of 10.
    assert has_fee_warning(history(OVER, OVER, OVER, *[not_costed] * 10, *[FAIR] * 7)) is True


def test_only_the_ten_most_recent_costed_purchases_count():
    # Three old over-estimate purchases, then ten fair ones: the old ones fall out of the window.
    assert has_fee_warning(history(OVER, OVER, OVER, *[FAIR] * 10)) is False
    # With only nine fair ones after them, the newest of the three is still in the window... and
    # one isn't enough.
    assert has_fee_warning(history(OVER, OVER, OVER, *[FAIR] * 9)) is False
    # Seven fair ones keep all three in the window.
    assert has_fee_warning(history(OVER, OVER, OVER, *[FAIR] * 7)) is True


def test_window_is_by_order_date_not_entry_order():
    rows = history(*[FAIR] * 10)
    # Three over-estimate purchases entered last but ordered long before the fair ones.
    old = [(date(2025, 1, d), *OVER) for d in (1, 2, 3)]
    assert has_fee_warning(rows + old) is False


def test_exactly_ten_percent_over_does_not_count():
    at_ten = (D("100.00"), D("110.00"))
    assert has_fee_warning(history(at_ten, at_ten, at_ten)) is False


def test_no_purchases_means_no_flag():
    assert has_fee_warning([]) is False


@pytest.mark.django_db
def test_store_warning_counts_every_collectors_purchases(
    make_purchase, django_user_model, us_store, make_store
):
    other = django_user_model.objects.create_user("other", password="pw")
    make_purchase(actual_cost=D("200.00"))
    make_purchase(actual_cost=D("200.00"))
    assert store_has_fee_warning(us_store) is False
    make_purchase(user=other, actual_cost=D("200.00"))
    assert store_has_fee_warning(us_store) is True
    # Another store's purchases are its own.
    assert store_has_fee_warning(make_store("GameStop")) is False
    assert store_has_fee_warning(None) is False
