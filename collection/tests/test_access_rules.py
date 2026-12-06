"""Phase 7 gap check against the PRD Access Rules table. Each test names the row it covers.
Rows already covered elsewhere are listed in docs/verification.md (Phase 7) with their tests."""

import re
from decimal import Decimal

import pytest
from django.urls import reverse

from catalog.models import Series
from collection.models import CollectionItem
from pricing.models import PriceReport

LOG_LINK = re.compile(r"data-log-purchase")


@pytest.fixture
def other_collector(django_user_model):
    return django_user_model.objects.create_user("someone_else", password="pw")


@pytest.fixture
def as_role(client, collector, admin_user):
    """Log the test client in as a visitor (no one), a collector, or the admin."""

    def login(role):
        if role == "collector":
            client.force_login(collector)
        elif role == "admin":
            client.force_login(admin_user)
        return client

    return login


ROLES = ["visitor", "collector", "admin"]


# --- Browse, search, filter, sort / view details / compare: everyone ✅ -----------------------


@pytest.mark.django_db
@pytest.mark.parametrize("role", ROLES)
def test_every_role_can_browse_search_filter_and_sort_the_catalog(as_role, role, figure):
    client = as_role(role)
    params = {"q": "Frieren", "series": figure.series.pk, "sort": "-typical_price", "page": 1}

    response = client.get(reverse("catalog:figure_list"), params)

    assert response.status_code == 200
    assert figure.name in response.text


@pytest.mark.django_db
@pytest.mark.parametrize("role", ROLES)
def test_every_role_can_view_figure_details_and_price_reports(as_role, role, figure, make_report):
    make_report(figure, "180.00")
    client = as_role(role)

    response = client.get(reverse("catalog:figure_detail", args=[figure.pk]))

    assert response.status_code == 200
    assert "$180.00" in response.text


@pytest.mark.django_db
@pytest.mark.parametrize("role", ROLES)
def test_every_role_can_use_the_compare_page(as_role, role, figure, japan_store, rates):
    client = as_role(role)

    response = client.get(
        reverse("pricing:compare", args=[figure.pk]),
        {"yen_price": "28000", "store": japan_store.pk},
    )

    assert response.status_code == 200
    assert response.context["result"] is not None


# --- Report a price: admin ✅ (visitor redirect and collector are tested in pricing) ----------


@pytest.mark.django_db
def test_admin_can_report_a_price_on_the_site(client, admin_user, figure, us_store):
    client.force_login(admin_user)

    response = client.post(
        reverse("pricing:report_create", args=[figure.pk]),
        {"store": us_store.pk, "price": "180.00", "date_seen": "2026-11-01"},
    )

    assert response.status_code == 302
    assert PriceReport.objects.filter(reporter=admin_user, figure=figure).exists()


# --- Edit / delete a price report: admin can change any report --------------------------------


@pytest.mark.django_db
def test_admin_can_edit_another_collectors_report_in_the_admin(
    admin_client, figure, us_store, make_report
):
    report = make_report(figure, "1800.00")

    response = admin_client.post(
        reverse("admin:pricing_pricereport_change", args=[report.pk]),
        {
            "figure": figure.pk,
            "store": us_store.pk,
            "reporter": report.reporter.pk,
            "price": "180.00",
            "date_seen": "2026-11-01",
        },
    )

    assert response.status_code == 302
    report.refresh_from_db()
    assert report.price == Decimal("180.00")


@pytest.mark.django_db
def test_admin_can_delete_another_collectors_report_in_the_admin(admin_client, figure, make_report):
    report = make_report(figure, "1800.00")

    response = admin_client.post(
        reverse("admin:pricing_pricereport_delete", args=[report.pk]), {"post": "yes"}
    )

    assert response.status_code == 302
    assert not PriceReport.objects.filter(pk=report.pk).exists()


@pytest.mark.django_db
def test_collector_cannot_open_the_report_admin(client, collector, figure, make_report):
    report = make_report(figure, "180.00")
    client.force_login(collector)

    response = client.get(reverse("admin:pricing_pricereport_change", args=[report.pk]))

    assert response.status_code == 302
    assert reverse("admin:login") in response.url


# --- "Log purchase from this estimate": hidden for visitors, shown for collector and admin ----


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("role", "shown"), [("visitor", False), ("collector", True), ("admin", True)]
)
def test_log_purchase_link_shows_only_for_logged_in_users(
    as_role, role, shown, figure, japan_store, rates
):
    client = as_role(role)

    response = client.get(
        reverse("pricing:compare", args=[figure.pk]),
        {"yen_price": "28000", "store": japan_store.pk},
    )

    assert bool(LOG_LINK.search(response.text)) is shown


# --- Purchases and collection items: admin works through the Django admin ---------------------


@pytest.mark.django_db
def test_admin_sees_every_collectors_purchases_in_the_admin(
    admin_client, make_purchase, other_collector
):
    mine = make_purchase()
    theirs = make_purchase(user=other_collector)

    response = admin_client.get(reverse("admin:collection_purchase_changelist"))

    assert response.status_code == 200
    shown = {p.pk for p in response.context["cl"].result_list}
    assert {mine.pk, theirs.pk} <= shown


@pytest.mark.django_db
def test_admin_sees_every_collectors_collection_items_in_the_admin(
    admin_client, collector, other_collector, figure
):
    mine = CollectionItem.objects.create(user=collector, figure=figure)
    theirs = CollectionItem.objects.create(user=other_collector, figure=figure)

    response = admin_client.get(reverse("admin:collection_collectionitem_changelist"))

    assert response.status_code == 200
    shown = {i.pk for i in response.context["cl"].result_list}
    assert {mine.pk, theirs.pk} <= shown


@pytest.mark.django_db
@pytest.mark.parametrize("model", ["purchase", "collectionitem"])
def test_collector_cannot_open_the_purchase_or_collection_admin(client, collector, model):
    client.force_login(collector)

    response = client.get(reverse(f"admin:collection_{model}_changelist"))

    assert response.status_code == 302
    assert reverse("admin:login") in response.url


# --- Manage catalog, stores, fees, import rates, exchange rates: admin only -------------------

MANAGED = [
    "catalog_series",
    "catalog_manufacturer",
    "catalog_character",
    "catalog_figure",
    "catalog_store",
    "catalog_importrate",
    "pricing_exchangerate",
]


@pytest.mark.django_db
@pytest.mark.parametrize("model", MANAGED)
def test_admin_can_open_every_catalog_management_page(admin_client, model):
    for page in ("changelist", "add"):
        response = admin_client.get(reverse(f"admin:{model}_{page}"))
        assert response.status_code == 200


@pytest.mark.django_db
@pytest.mark.parametrize("model", MANAGED)
@pytest.mark.parametrize("role", ["visitor", "collector"])
def test_visitors_and_collectors_cannot_manage_the_catalog(as_role, role, model):
    client = as_role(role)

    for page in ("changelist", "add"):
        response = client.get(reverse(f"admin:{model}_{page}"))
        assert response.status_code == 302
        assert reverse("admin:login") in response.url


# --- Archive catalog entries: admin only -----------------------------------------------------


@pytest.mark.django_db
@pytest.mark.parametrize("role", ["visitor", "collector"])
def test_visitors_and_collectors_cannot_archive(as_role, role):
    series = Series.objects.create(name="Touhou Project")
    client = as_role(role)

    client.post(
        reverse("admin:catalog_series_changelist"),
        {"action": "archive_selected", "_selected_action": [series.pk]},
    )

    series.refresh_from_db()
    assert series.archived is False


# --- Register, log in, log out ---------------------------------------------------------------


@pytest.mark.django_db
def test_collector_can_log_out_and_log_back_in(client, collector):
    client.force_login(collector)

    assert client.post(reverse("logout")).status_code == 302
    assert "_auth_user_id" not in client.session

    response = client.post(reverse("login"), {"username": "collector", "password": "pw"})
    assert response.status_code == 302
    assert client.session["_auth_user_id"] == str(collector.pk)
