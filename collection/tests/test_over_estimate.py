"""BR12: a purchase is over its estimate when actual > estimate × 1.10 (strictly)."""

from decimal import Decimal as D

import pytest
from django.urls import reverse

from collection.services import is_over_estimate


@pytest.mark.parametrize(
    ("estimate", "actual", "over"),
    [
        (D("100.00"), D("110.00"), False),  # exactly 10% over doesn't count
        (D("100.00"), D("110.01"), True),  # just above 10%
        (D("100.00"), None, False),  # no actual cost yet
        (D("100.00"), D("90.00"), False),  # under the estimate
        (D("70.00"), D("82.50"), True),  # the seeded AmiAmi order
    ],
)
def test_is_over_estimate(estimate, actual, over):
    assert is_over_estimate(estimate, actual) is over


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("actual", "badge"),
    [("110.00", False), ("110.01", True), (None, False)],
)
def test_over_estimate_badge_on_list_and_detail(client, collector, make_purchase, actual, badge):
    purchase = make_purchase(
        estimated_cost=D("100.00"), actual_cost=None if actual is None else D(actual)
    )
    client.force_login(collector)

    for url in (
        reverse("collection:purchase_list"),
        reverse("collection:purchase_detail", args=[purchase.pk]),
    ):
        response = client.get(url)
        assert ("Over estimate" in response.text) is badge, url
