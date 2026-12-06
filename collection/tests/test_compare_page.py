"""The compare page's collection features: the store fee warning (BR13) and "Log purchase from
this estimate". They live here because `pricing` code never imports `collection`."""

import html
import re
from datetime import date
from decimal import Decimal as D
from urllib.parse import parse_qs, urlsplit

import pytest
import requests
from django.urls import reverse

from pricing import services
from pricing.models import ExchangeRate

LOG_LINK = re.compile(r'<a href="([^"]+)"[^>]*data-log-purchase')


def compare(client, figure, store, **params):
    params = {"yen_price": "28000", "store": store.pk, **params}
    return client.get(reverse("pricing:compare", args=[figure.pk]), params)


def fetch_fails():
    raise requests.ConnectionError("offline")


@pytest.fixture
def flag_store(make_purchase, django_user_model):
    """Give a store three over-estimate purchases from two collectors (BR13)."""

    def flag(store, **fields):
        other = django_user_model.objects.create_user("big_spender", password="pw")
        for i, user in enumerate([None, None, other]):
            make_purchase(
                user=user,
                store=store,
                order_date=date(2026, 10, i + 1),
                estimated_cost=D("100.00"),
                actual_cost=D("987.65"),
                **fields,
            )

    return flag


# --- Log purchase from this estimate ----------------------------------------------------------


@pytest.mark.django_db
def test_log_purchase_link_carries_the_estimate_and_opens_the_form_prefilled(
    client, collector, figure, japan_store, rates
):
    client.force_login(collector)

    response = compare(client, figure, japan_store)
    total = response.context["result"].total

    links = LOG_LINK.findall(response.text)
    assert len(links) == 1
    url = html.unescape(links[0])
    split = urlsplit(url)
    assert split.path == reverse("collection:purchase_create")
    assert parse_qs(split.query) == {
        "figure": [str(figure.pk)],
        "store": [str(japan_store.pk)],
        "yen_price": ["28000"],
        "estimated_cost": [str(total)],
    }
    form = client.get(url).context["form"]
    assert form["figure"].value() == figure.pk
    assert form["store"].value() == japan_store.pk
    assert form["yen_price"].value() == D(28000)
    assert form["estimated_cost"].value() == total


@pytest.mark.django_db
def test_log_purchase_link_is_in_the_htmx_partial_too(
    client, collector, figure, japan_store, rates
):
    client.force_login(collector)
    url = reverse("pricing:compare", args=[figure.pk])
    response = client.get(
        url, {"yen_price": "28000", "store": japan_store.pk}, headers={"HX-Request": "true"}
    )
    assert "data-log-purchase" in response.text


@pytest.mark.django_db
def test_log_purchase_link_is_hidden_for_visitors(client, figure, japan_store, rates):
    response = compare(client, figure, japan_store)
    assert response.context["result"] is not None  # the breakdown is shown...
    assert "data-log-purchase" not in response.text  # ...but not the button


@pytest.mark.django_db
def test_log_purchase_link_is_hidden_when_there_is_no_exchange_rate(
    client, collector, figure, japan_store, monkeypatch
):
    monkeypatch.setattr(services, "fetch_frankfurter_rate", fetch_fails)
    assert not ExchangeRate.objects.exists()
    client.force_login(collector)

    response = compare(client, figure, japan_store)

    assert 'data-alert="no-rate"' in response.text
    assert "data-log-purchase" not in response.text


# --- Store fee warning (BR13) -----------------------------------------------------------------


@pytest.mark.django_db
def test_fee_warning_shows_for_a_flagged_store_and_not_for_another(
    client, figure, japan_store, make_store, flag_store, rates
):
    flag_store(japan_store, yen_price=D(10000))
    fair = make_store("AmiAmi", japan_store.Region.JAPAN, flat_fee_yen=D(0))

    flagged = compare(client, figure, japan_store)
    other = compare(client, figure, fair)

    assert 'data-alert="fee-warning"' in flagged.text
    assert "Doorzo often cost more than estimated" in flagged.text
    assert 'data-alert="fee-warning"' not in other.text


@pytest.mark.django_db
def test_fee_warning_is_in_the_htmx_partial(client, figure, japan_store, flag_store, rates):
    flag_store(japan_store, yen_price=D(10000))
    response = client.get(
        reverse("pricing:compare", args=[figure.pk]),
        {"yen_price": "28000", "store": japan_store.pk},
        headers={"HX-Request": "true"},
    )
    assert 'data-alert="fee-warning"' in response.text


@pytest.mark.django_db
def test_fee_warning_still_shows_when_there_is_no_exchange_rate(
    client, figure, japan_store, flag_store, rates, monkeypatch
):
    flag_store(japan_store, yen_price=D(10000))
    ExchangeRate.objects.all().delete()
    monkeypatch.setattr(services, "fetch_frankfurter_rate", fetch_fails)

    response = compare(client, figure, japan_store)

    assert 'data-alert="no-rate"' in response.text
    assert 'data-alert="fee-warning"' in response.text


@pytest.mark.django_db
def test_fee_warning_shows_only_the_flag_never_other_collectors_purchases(
    client, django_user_model, figure, japan_store, flag_store, rates
):
    flag_store(japan_store, yen_price=D(10000))
    viewer = django_user_model.objects.create_user("viewer", password="pw")
    client.force_login(viewer)

    response = compare(client, figure, japan_store)

    assert 'data-alert="fee-warning"' in response.text
    for detail in ["big_spender", ">collector<", "987.65", "$987", "Oct 1, 2026", "100.00"]:
        assert detail not in response.text, detail
    assert not re.search(r"/purchases/\d+/", response.text)  # no link to any purchase
