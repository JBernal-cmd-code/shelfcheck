from datetime import date, timedelta
from decimal import Decimal

import pytest
from django.test import Client
from django.urls import reverse
from django.utils import timezone

from catalog.models import Store
from pricing.models import PriceReport


@pytest.fixture
def figure(make_figure):
    return make_figure("Frieren 1/7 Scale Figure")


@pytest.fixture
def other_collector(django_user_model):
    return django_user_model.objects.create_user("someone_else", password="pw")


def create_url(figure):
    return reverse("pricing:report_create", args=[figure.pk])


def form_data(store, price="180.00", date_seen="2026-11-01"):
    return {"store": store.pk, "price": price, "date_seen": date_seen}


# --- Access --------------------------------------------------------------------------------


@pytest.mark.django_db
def test_visitor_is_sent_to_login_and_back_to_the_report_form(client, figure, collector):
    url = create_url(figure)

    response = client.get(url)
    assert response.status_code == 302
    assert response.url == f"{reverse('login')}?next={url}"

    login = client.post(reverse("login"), {"username": "collector", "password": "pw", "next": url})
    assert login.status_code == 302
    assert login.url == url
    assert client.get(url).status_code == 200


@pytest.mark.django_db
@pytest.mark.parametrize("name", ["pricing:report_update", "pricing:report_delete"])
def test_visitor_is_sent_to_login_for_edit_and_delete(client, figure, make_report, name):
    report = make_report(figure, "180.00")
    response = client.get(reverse(name, args=[report.pk]))
    assert response.status_code == 302
    assert response.url.startswith(reverse("login"))


@pytest.mark.django_db
@pytest.mark.parametrize("method", ["get", "post"])
@pytest.mark.parametrize("name", ["pricing:report_update", "pricing:report_delete"])
def test_another_collector_gets_404_for_my_report(
    client, figure, make_report, other_collector, name, method
):
    report = make_report(figure, "180.00")
    client.force_login(other_collector)

    url = reverse(name, args=[report.pk])
    response = getattr(client, method)(url, form_data(report.store, price="999.00"))

    assert response.status_code == 404
    report.refresh_from_db()
    assert report.price == Decimal("180.00")


@pytest.mark.django_db
def test_collector_can_edit_own_report_and_typical_price_updates(
    client, figure, make_report, collector
):
    report = make_report(figure, "180.00")
    client.force_login(collector)

    response = client.post(
        reverse("pricing:report_update", args=[report.pk]), form_data(report.store, "200.00")
    )

    assert response.status_code == 302
    assert response.url == figure.get_absolute_url()
    figure.refresh_from_db()
    assert figure.typical_price == Decimal("200.00")


@pytest.mark.django_db
def test_collector_can_delete_own_report_and_typical_price_clears(
    client, figure, make_report, collector
):
    report = make_report(figure, "180.00")
    client.force_login(collector)

    response = client.post(reverse("pricing:report_delete", args=[report.pk]))

    assert response.status_code == 302
    assert not PriceReport.objects.exists()
    figure.refresh_from_db()
    assert figure.typical_price is None
    assert figure.report_count == 0


@pytest.mark.django_db
def test_archived_figure_takes_no_new_reports(client, make_figure, collector):
    archived = make_figure("Old Figure", archived=True)
    client.force_login(collector)
    assert client.get(create_url(archived)).status_code == 404


# --- The form ------------------------------------------------------------------------------


@pytest.mark.django_db
def test_form_lists_only_us_stores_that_arent_archived(client, figure, make_store, collector):
    make_store("Sideshow")
    make_store("GameStop")
    make_store("Closed US Store", archived=True)
    make_store("Doorzo", region=Store.Region.JAPAN)
    client.force_login(collector)

    form = client.get(create_url(figure)).context["form"]

    assert [s.name for s in form.fields["store"].queryset] == ["GameStop", "Sideshow"]


@pytest.mark.django_db
def test_form_rejects_a_japan_store_posted_by_hand(client, figure, make_store, collector):
    japan = make_store("Doorzo", region=Store.Region.JAPAN)
    client.force_login(collector)

    response = client.post(create_url(figure), form_data(japan))

    assert response.status_code == 200
    assert "store" in response.context["form"].errors
    assert not PriceReport.objects.exists()


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("price", "0"),
        ("price", "-10.00"),
        ("date_seen", (timezone.localdate() + timedelta(days=1)).isoformat()),
    ],
)
def test_form_rejects_bad_price_or_future_date_inline(
    client, figure, make_store, collector, field, value
):
    store = make_store()
    client.force_login(collector)
    data = form_data(store) | {field: value}

    response = client.post(create_url(figure), data)

    assert response.status_code == 200
    assert field in response.context["form"].errors
    assert "input-error" in response.content.decode()
    assert not PriceReport.objects.exists()


@pytest.mark.django_db
def test_collector_reports_a_price_and_sees_it_on_the_figure(client, figure, make_store, collector):
    store = make_store()
    client.force_login(collector)

    response = client.post(create_url(figure), form_data(store, "180.00"), follow=True)

    report = PriceReport.objects.get()
    assert (report.figure, report.store, report.reporter) == (figure, store, collector)
    html = response.content.decode()
    assert "Thanks! Your price report was added." in html
    assert "$180.00" in html
    assert "based on 1 report<" in html


@pytest.mark.django_db
def test_editing_a_report_keeps_its_now_archived_store_as_a_choice(
    client, figure, make_report, collector
):
    report = make_report(figure, "180.00")
    report.store.archived = True
    report.store.save()
    client.force_login(collector)

    response = client.post(
        reverse("pricing:report_update", args=[report.pk]), form_data(report.store, "190.00")
    )

    assert response.status_code == 302


# --- Detail page and cards -----------------------------------------------------------------


@pytest.mark.django_db
def test_detail_and_card_show_based_on_n_reports(client, figure, make_report):
    for day, price in [(1, "180.00"), (2, "224.99"), (3, "180.00")]:
        make_report(figure, price, date(2026, 11, day))

    detail = client.get(figure.get_absolute_url()).content.decode()
    listing = client.get(reverse("catalog:figure_list")).content.decode()

    for html in (detail, listing):
        assert "$180.00" in html
        assert "based on 3 reports" in html


@pytest.mark.django_db
def test_detail_flags_marked_up_reports(client, figure, make_report):
    for day, price in [(1, "180.00"), (2, "180.00"), (3, "1800.00")]:
        make_report(figure, price, date(2026, 11, day))

    html = client.get(figure.get_absolute_url()).content.decode()

    assert html.count(">Marked up<") == 1
    flagged = html.split(">Marked up<")[0].rsplit("data-report", 1)[1]
    assert "$1,800.00" in flagged


@pytest.mark.django_db
def test_edit_and_delete_only_show_on_my_own_reports(
    client, figure, make_report, collector, other_collector
):
    mine = make_report(figure, "180.00", date(2026, 11, 1))
    theirs = make_report(figure, "190.00", date(2026, 11, 2), reporter=other_collector)
    client.force_login(collector)

    html = client.get(figure.get_absolute_url()).content.decode()

    assert reverse("pricing:report_update", args=[mine.pk]) in html
    assert reverse("pricing:report_delete", args=[mine.pk]) in html
    assert reverse("pricing:report_update", args=[theirs.pk]) not in html
    assert reverse("pricing:report_delete", args=[theirs.pk]) not in html


@pytest.mark.django_db
def test_visitor_sees_report_a_price_button_but_no_edit_links(client, figure, make_report):
    report = make_report(figure, "180.00")

    html = client.get(figure.get_absolute_url()).content.decode()

    assert create_url(figure) in html
    assert reverse("pricing:report_update", args=[report.pk]) not in html


@pytest.mark.django_db
def test_catalog_sorts_by_real_typical_prices(client, make_figure, make_report):
    cheap, pricey, unpriced = (make_figure(n) for n in ["Cheap", "Pricey", "Unpriced"])
    make_report(cheap, "29.99")
    make_report(pricey, "180.00")

    def names(sort):
        response = client.get(reverse("catalog:figure_list"), {"sort": sort})
        return [f.name for f in response.context["figures"]]

    assert names("price") == ["Cheap", "Pricey", "Unpriced"]
    assert names("-price") == ["Pricey", "Cheap", "Unpriced"]
    assert unpriced  # no reports, so it sorts last both ways


# --- Admin ---------------------------------------------------------------------------------


@pytest.mark.django_db
def test_admin_bulk_delete_recalculates_typical_price(admin_client, figure, make_report):
    keep = make_report(figure, "180.00", date(2026, 11, 1))
    typo = make_report(figure, "1800.00", date(2026, 11, 2))

    admin_client.post(
        "/admin/pricing/pricereport/",
        {"action": "delete_selected", "_selected_action": [typo.pk], "post": "yes"},
    )

    assert list(PriceReport.objects.all()) == [keep]
    figure.refresh_from_db()
    assert (figure.typical_price, figure.report_count) == (Decimal("180.00"), 1)


@pytest.mark.django_db
def test_admin_report_form_offers_only_us_stores(admin_client, make_store):
    make_store("Sideshow")
    make_store("Doorzo", region=Store.Region.JAPAN)

    html = admin_client.get("/admin/pricing/pricereport/add/").content.decode()

    assert "Sideshow" in html
    assert "Doorzo" not in html


@pytest.mark.django_db
def test_prices_over_999_show_with_a_thousands_comma(
    client, admin_user, figure, make_report, collector
):
    report = make_report(figure, "1800.00")
    client.force_login(collector)
    admin_client = Client()  # its own session, so the collector login doesn't replace it
    admin_client.force_login(admin_user)

    pages = [
        client.get(figure.get_absolute_url()),
        client.get(reverse("catalog:figure_list")),
        client.get(reverse("pricing:report_delete", args=[report.pk])),
        admin_client.get("/admin/pricing/pricereport/"),
        admin_client.get("/admin/catalog/figure/"),
    ]

    for page in pages:
        html = page.content.decode()
        assert "1,800.00" in html
        assert "1800.00" not in html
