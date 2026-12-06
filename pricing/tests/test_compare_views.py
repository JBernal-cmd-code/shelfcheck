"""The compare page (BR1, BR15, BR17). A fresh saved rate is used, so nothing is fetched unless a
test mocks the fetch itself."""

from datetime import date, timedelta
from decimal import Decimal as D

import pytest
import requests
from django.urls import reverse
from django.utils import timezone

from catalog.models import ImportRate, Store
from pricing import services
from pricing.models import ExchangeRate


@pytest.fixture
def figure(make_figure):
    return make_figure("Frieren 1/7 Scale Figure")


@pytest.fixture
def rates(db):
    ImportRate.objects.create(effective_date=date(2026, 7, 24), rate_percent=D("12.5"))
    return ExchangeRate.objects.create(
        rate=D("0.0062093"), rate_date=date(2026, 12, 4), fetched_at=timezone.now()
    )


@pytest.fixture
def amiami(make_store):
    return make_store("AmiAmi", Store.Region.JAPAN, flat_fee_yen=D(0), default_shipping_yen=D(5990))


def compare_url(figure):
    return reverse("pricing:compare", args=[figure.pk])


@pytest.mark.django_db
def test_htmx_request_gets_only_the_breakdown_and_a_normal_request_gets_the_full_page(
    client, figure, rates, amiami
):
    url = compare_url(figure)
    params = {"yen_price": "19800", "store": amiami.pk}

    full = client.get(url, params)
    partial = client.get(url, params, headers={"HX-Request": "true"})

    for response in (full, partial):
        assert response.status_code == 200
        assert "Japan total" in response.text
        assert "$175.50" in response.text  # research Appendix B
    assert "<html" in full.text and 'name="yen_price"' in full.text
    assert "<html" not in partial.text
    assert 'name="yen_price"' not in partial.text  # the form isn't swapped, so it isn't resent
    assert "<nav" not in partial.text


@pytest.fixture
def doorzo(make_store):
    return make_store("Doorzo", Store.Region.JAPAN)  # ¥300 flat, 0%, ¥6,000 shipping


def get(client, figure, **params):
    return client.get(compare_url(figure), params)


# --- Access and the page itself ---------------------------------------------------------------


@pytest.mark.django_db
def test_visitor_can_use_the_compare_page(client, figure, rates, amiami):
    assert get(client, figure).status_code == 200
    response = get(client, figure, yen_price="19800", store=amiami.pk)
    assert response.status_code == 200
    assert "$175.50" in response.text


@pytest.mark.django_db
def test_empty_page_asks_for_a_yen_price_without_showing_errors(client, figure, rates, amiami):
    response = get(client, figure)
    assert "Enter a yen price and pick a store" in response.text
    assert "alert-error" not in response.text


@pytest.mark.django_db
def test_detail_page_links_to_compare(client, figure):
    response = client.get(figure.get_absolute_url())
    assert f'href="{compare_url(figure)}"' in response.text
    assert "Compare costs" in response.text


@pytest.mark.django_db
def test_form_submits_with_get_and_htmx_attributes(client, figure, rates):
    html = get(client, figure).text
    assert 'method="get"' in html
    assert f'hx-get="{compare_url(figure)}"' in html
    assert 'hx-trigger="input changed delay:300ms, change"' in html
    assert 'hx-target="#breakdown"' in html


# --- BR17: nothing is saved --------------------------------------------------------------------


def all_row_counts():
    from django.apps import apps

    return {model.__name__: model.objects.count() for model in apps.get_models()}


@pytest.mark.django_db
def test_compare_page_saves_nothing(client, collector, figure, rates, amiami):
    before = all_row_counts()
    client.force_login(collector)
    before = all_row_counts()  # logging in saves a session row; count after it

    get(client, figure)
    get(client, figure, yen_price="19800", store=amiami.pk)
    get(client, figure, yen_price="19800", store=amiami.pk, shipping_yen="2500")
    client.get(compare_url(figure), {"yen_price": "abc"}, headers={"HX-Request": "true"})

    assert all_row_counts() == before


# --- Bad input shows an error, never a crash ---------------------------------------------------


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("yen_price", "message"),
    [
        ("0", "Enter a yen price greater than ¥0."),
        ("-500", "Enter a yen price greater than ¥0."),
        ("abc", "Enter the yen price as a whole number"),
        ("", "Enter the yen price."),
        ("19800.5", "Yen prices are whole numbers"),
    ],
)
@pytest.mark.parametrize("htmx", [False, True])
def test_bad_yen_price_shows_an_error(client, figure, rates, amiami, yen_price, message, htmx):
    headers = {"HX-Request": "true"} if htmx else {}
    response = client.get(
        compare_url(figure), {"yen_price": yen_price, "store": amiami.pk}, headers=headers
    )
    assert response.status_code == 200
    assert message in response.text
    assert "data-total" not in response.text


@pytest.mark.django_db
@pytest.mark.parametrize(("shipping", "message"), [("-1", "be negative"), ("x", "whole")])
def test_bad_shipping_override_shows_an_error(client, figure, rates, amiami, shipping, message):
    response = get(client, figure, yen_price="19800", store=amiami.pk, shipping_yen=shipping)
    assert response.status_code == 200
    assert message in response.text
    assert "data-total" not in response.text


# --- Store choices ------------------------------------------------------------------------------


@pytest.mark.django_db
def test_only_japan_stores_that_are_not_archived_are_offered(
    client, figure, rates, amiami, doorzo, make_store
):
    make_store("Sideshow")  # US
    make_store("Old Proxy", Store.Region.JAPAN, archived=True)

    response = get(client, figure)

    offered = list(response.context["form"].fields["store"].queryset)
    assert offered == [amiami, doorzo]
    assert ">Sideshow<" not in response.text
    assert ">Old Proxy<" not in response.text


@pytest.mark.django_db
@pytest.mark.parametrize("store_name", ["Sideshow", "Old Proxy"])
def test_submitting_a_store_that_is_not_offered_is_an_error(
    client, figure, rates, make_store, store_name
):
    us = make_store("Sideshow")
    archived = make_store("Old Proxy", Store.Region.JAPAN, archived=True)
    store = us if store_name == "Sideshow" else archived

    response = get(client, figure, yen_price="19800", store=store.pk)

    assert "Choose one of the Japan stores." in response.text
    assert "data-total" not in response.text


# --- Store defaults and shipping override -------------------------------------------------------


@pytest.mark.django_db
def test_picking_a_store_uses_its_fees_and_default_shipping(client, figure, rates, doorzo):
    response = get(client, figure, yen_price="19800", store=doorzo.pk)
    text = response.text
    assert "Proxy fee at Doorzo (¥300 + 0%)" in text
    assert "$1.86" in text  # 300 × 0.0062093
    assert "Shipping (¥6,000, Doorzo default)" in text
    assert "$37.26" in text
    assert "Import fee (12.5% of the figure price)" in text


@pytest.mark.django_db
def test_shipping_override_replaces_the_store_default(client, figure, rates, doorzo):
    response = get(client, figure, yen_price="19800", store=doorzo.pk, shipping_yen="2500")
    assert "Shipping (¥2,500, your quote)" in response.text
    assert "$15.52" in response.text
    assert "$37.26" not in response.text


# --- Verdict ------------------------------------------------------------------------------------


def priced(make_figure, typical):
    return make_figure("Priced Figure", typical_price=typical, report_count=4)


@pytest.mark.django_db
def test_japan_cheaper(client, make_figure, rates, amiami):
    figure = priced(make_figure, "180.00")  # vs. Japan $175.50
    response = get(client, figure, yen_price="19800", store=amiami.pk)
    assert 'data-verdict="japan"' in response.text
    assert "Cheaper by $4.50" in response.text


@pytest.mark.django_db
def test_us_cheaper(client, make_figure, rates, amiami):
    figure = priced(make_figure, "150.00")
    response = get(client, figure, yen_price="19800", store=amiami.pk)
    assert 'data-verdict="us"' in response.text
    assert "Cheaper by $25.50" in response.text


@pytest.mark.django_db
def test_same_price_has_no_cheaper_badge(client, make_figure, rates, amiami):
    figure = priced(make_figure, "175.50")
    response = get(client, figure, yen_price="19800", store=amiami.pk)
    assert 'data-verdict="same"' in response.text
    assert "Cheaper by" not in response.text


@pytest.mark.django_db
def test_no_us_reports_means_no_verdict(client, figure, rates, amiami):
    response = get(client, figure, yen_price="19800", store=amiami.pk)
    assert 'data-verdict="none"' in response.text
    assert "No US price reports yet" in response.text
    assert "Cheaper by" not in response.text
    assert "$175.50" in response.text  # the Japan side still works


def test_compare_routes_service():
    assert services.compare_routes(D("180.00"), D("175.50")) == services.Verdict("japan", D("4.50"))
    assert services.compare_routes(D("150.00"), D("175.50")) == services.Verdict("us", D("25.50"))
    assert services.compare_routes(None, D("175.50")) == services.Verdict()
    assert services.compare_routes(D("180.00"), None) == services.Verdict()


# --- Rate line, stale warning, and no rate ------------------------------------------------------


@pytest.mark.django_db
def test_rate_and_its_date_are_shown(client, figure, rates, amiami):
    response = get(client, figure, yen_price="19800", store=amiami.pk)
    assert "Rate: 1 ¥ = $0.0062093 as of Dec 4, 2026" in response.text
    assert "Using last saved rate" not in response.text


def fetch_fails():
    raise requests.ConnectionError("offline")


@pytest.mark.django_db
def test_failed_fetch_shows_the_stale_warning_and_still_calculates(
    client, monkeypatch, figure, rates, amiami
):
    rates.fetched_at = timezone.now() - timedelta(hours=30)
    rates.save()
    monkeypatch.setattr(services, "fetch_frankfurter_rate", fetch_fails)

    response = get(client, figure, yen_price="19800", store=amiami.pk)

    assert "Using last saved rate. Live rate unavailable." in response.text
    assert "$175.50" in response.text
    assert "Rate: 1 ¥ = $0.0062093 as of Dec 4, 2026" in response.text


@pytest.mark.django_db
def test_no_rate_at_all_shows_a_message_and_the_rest_of_the_app_works(
    client, monkeypatch, figure, amiami
):
    ImportRate.objects.create(effective_date=date(2026, 7, 24), rate_percent=D("12.5"))
    monkeypatch.setattr(services, "fetch_frankfurter_rate", fetch_fails)

    response = get(client, figure, yen_price="19800", store=amiami.pk)

    assert response.status_code == 200
    assert 'data-alert="no-rate"' in response.text
    assert "No exchange rate is available" in response.text
    assert "data-total" not in response.text
    assert "Rate: 1 ¥" not in response.text
    assert "Using last saved rate" not in response.text
    assert client.get(reverse("catalog:figure_list")).status_code == 200
    assert client.get(figure.get_absolute_url()).status_code == 200


@pytest.mark.django_db
def test_no_import_rate_in_effect_shows_a_message(client, figure, amiami):
    ExchangeRate.objects.create(rate=D("0.0062093"), rate_date=date(2026, 12, 4))
    ImportRate.objects.create(
        effective_date=timezone.localdate() + timedelta(days=1), rate_percent=D(20)
    )
    response = get(client, figure, yen_price="19800", store=amiami.pk)
    assert 'data-alert="no-import-rate"' in response.text
    assert "data-total" not in response.text
