"""The compare page's "Log purchase from this estimate" opens the purchase form prefilled."""

from decimal import Decimal

import pytest
from django.urls import reverse

from collection.models import Purchase


@pytest.mark.django_db
def test_purchase_form_opens_prefilled_from_the_estimate(client, collector, figure, japan_store):
    client.force_login(collector)
    response = client.get(
        reverse("collection:purchase_create"),
        {
            "figure": figure.pk,
            "store": japan_store.pk,
            "yen_price": "28000",
            "estimated_cost": "211.40",
        },
    )

    assert response.status_code == 200
    form = response.context["form"]
    assert not form.is_bound  # just a starting point: no errors shown, nothing validated
    assert form["figure"].value() == figure.pk
    assert form["store"].value() == japan_store.pk
    assert Decimal(form["yen_price"].value()) == Decimal(28000)
    assert Decimal(form["estimated_cost"].value()) == Decimal("211.40")
    assert Purchase.objects.count() == 0


def prefill(client, **params):
    return client.get(reverse("collection:purchase_create"), params)


@pytest.mark.django_db
@pytest.mark.parametrize(
    "params",
    [
        {"store": "999999"},  # no such store
        {"store": "abc", "figure": "-1"},
        {"yen_price": "lots", "estimated_cost": "free"},
        {"yen_price": "0", "estimated_cost": "-5"},  # fail the model's own minimums
    ],
)
def test_hand_edited_prefill_values_are_dropped_without_crashing(client, collector, params):
    client.force_login(collector)

    response = prefill(client, **params)

    assert response.status_code == 200
    form = response.context["form"]
    assert not form.errors
    for name in params:
        assert form[name].value() is None, name


@pytest.mark.django_db
def test_prefill_with_a_us_store_drops_the_yen_price(client, collector, figure, us_store):
    client.force_login(collector)

    form = prefill(
        client, figure=figure.pk, store=us_store.pk, yen_price="28000", estimated_cost="180.00"
    ).context["form"]

    assert form["store"].value() == us_store.pk
    assert form["yen_price"].value() is None
    assert form["estimated_cost"].value() == Decimal("180.00")


@pytest.mark.django_db
def test_prefill_ignores_an_archived_store(client, collector, make_store):
    archived = make_store("Closed Shop", archived=True)
    client.force_login(collector)

    form = prefill(client, store=archived.pk).context["form"]

    assert form["store"].value() is None


@pytest.mark.django_db
def test_visitor_following_the_prefill_link_is_sent_to_login_and_back(client, figure, japan_store):
    url = reverse("collection:purchase_create")
    query = f"figure={figure.pk}&store={japan_store.pk}&yen_price=28000&estimated_cost=211.40"

    response = client.get(f"{url}?{query}")

    assert response.status_code == 302
    assert response.url.startswith(reverse("login") + "?next=")
    assert "estimated_cost" in response.url  # the prefill survives the login redirect
