"""Collector purchase pages: forms, status changes through the model rules, and access rules."""

from datetime import date
from decimal import Decimal as D

import pytest
import requests
from django.db.models import ProtectedError
from django.urls import reverse
from django.utils import timezone

from catalog.models import ImportRate
from collection.models import CollectionItem, Purchase
from pricing import services
from pricing.models import ExchangeRate

S = Purchase.Status


@pytest.fixture
def other_collector(django_user_model):
    return django_user_model.objects.create_user("someone_else", password="pw")


def form_data(figure, store, **fields):
    data = {
        "figure": figure.pk,
        "store": store.pk,
        "order_date": "2026-11-01",
        "estimated_cost": "180.00",
        "yen_price": "",
        "actual_cost": "",
    }
    data.update(fields)
    return data


def fetch_fails():
    raise requests.ConnectionError("offline")


# --- Create and edit --------------------------------------------------------------------------


@pytest.mark.django_db
def test_collector_logs_a_us_purchase_and_it_starts_as_ordered(client, collector, figure, us_store):
    client.force_login(collector)

    response = client.post(
        reverse("collection:purchase_create"), form_data(figure, us_store, yen_price="19800")
    )

    purchase = Purchase.objects.get()
    assert response.status_code == 302
    assert response.url == purchase.get_absolute_url()
    assert (purchase.user, purchase.status) == (collector, S.ORDERED)
    # US purchases are in USD: no yen price and no locked rates (BR11).
    assert purchase.yen_price is None
    assert purchase.locked_exchange_rate is None and purchase.locked_import_rate is None


@pytest.mark.django_db
def test_collector_logs_a_japan_purchase_with_locked_rates(
    client, collector, figure, japan_store, rates
):
    client.force_login(collector)

    client.post(
        reverse("collection:purchase_create"),
        form_data(figure, japan_store, yen_price="19800", estimated_cost="175.50"),
    )

    purchase = Purchase.objects.get()
    assert purchase.yen_price == D(19800)
    assert purchase.locked_exchange_rate == D("0.0062093")
    assert purchase.locked_import_rate == D("12.5")
    detail = client.get(purchase.get_absolute_url())
    assert "1 ¥ = $0.0062093" in detail.text
    assert "12.5%" in detail.text


@pytest.mark.django_db
def test_japan_purchase_needs_a_yen_price(client, collector, figure, japan_store, rates):
    client.force_login(collector)

    response = client.post(reverse("collection:purchase_create"), form_data(figure, japan_store))

    assert response.status_code == 200
    assert "Enter the yen price for a Japan store." in response.text
    assert not Purchase.objects.exists()


@pytest.mark.django_db
def test_japan_purchase_cant_be_saved_without_an_exchange_rate(
    client, monkeypatch, collector, figure, japan_store
):
    ImportRate.objects.create(effective_date=date(2026, 7, 24), rate_percent=D("12.5"))
    monkeypatch.setattr(services, "fetch_frankfurter_rate", fetch_fails)
    client.force_login(collector)

    response = client.post(
        reverse("collection:purchase_create"), form_data(figure, japan_store, yen_price="19800")
    )

    assert response.status_code == 200
    assert "No exchange rate is available right now" in response.text
    assert not Purchase.objects.exists()


@pytest.mark.django_db
def test_us_purchase_saves_without_an_exchange_rate(
    client, monkeypatch, collector, figure, us_store
):
    monkeypatch.setattr(services, "fetch_frankfurter_rate", fetch_fails)
    client.force_login(collector)

    client.post(reverse("collection:purchase_create"), form_data(figure, us_store))

    assert Purchase.objects.count() == 1


@pytest.mark.django_db
def test_editing_a_japan_purchase_keeps_its_locked_rates(
    client, collector, figure, japan_store, make_purchase, rates
):
    purchase = make_purchase(store=japan_store, yen_price=D(19800))
    ExchangeRate.objects.create(
        rate=D("0.0070000"), rate_date=date(2026, 12, 5), fetched_at=timezone.now()
    )
    ImportRate.objects.create(effective_date=date(2026, 12, 1), rate_percent=D(20))
    client.force_login(collector)

    response = client.post(
        reverse("collection:purchase_update", args=[purchase.pk]),
        form_data(figure, japan_store, yen_price="19800", actual_cost="190.00"),
    )

    assert response.status_code == 302
    purchase.refresh_from_db()
    assert purchase.actual_cost == D("190.00")
    assert purchase.locked_exchange_rate == D("0.0062093")
    assert purchase.locked_import_rate == D("12.5")


@pytest.mark.django_db
def test_status_cant_be_changed_through_the_edit_form(
    client, collector, figure, us_store, make_purchase
):
    purchase = make_purchase()
    client.force_login(collector)

    edit = client.get(reverse("collection:purchase_update", args=[purchase.pk]))
    assert 'name="status"' not in edit.text
    client.post(
        reverse("collection:purchase_update", args=[purchase.pk]),
        form_data(figure, us_store, status=S.DELIVERED),
    )

    purchase.refresh_from_db()
    assert purchase.status == S.ORDERED
    assert not CollectionItem.objects.exists()


@pytest.mark.django_db
def test_status_cant_be_set_when_creating_a_purchase(client, collector, figure, us_store):
    client.force_login(collector)
    client.post(
        reverse("collection:purchase_create"), form_data(figure, us_store, status=S.DELIVERED)
    )
    assert Purchase.objects.get().status == S.ORDERED


@pytest.mark.django_db
def test_archived_figures_and_stores_arent_offered_on_a_new_purchase(
    client, collector, make_figure, make_store
):
    make_figure("Old figure", archived=True)
    make_store("Closed store", archived=True)
    make_figure("Current figure")
    client.force_login(collector)

    page = client.get(reverse("collection:purchase_create")).text

    assert "Current figure" in page
    assert "Old figure" not in page
    assert "Closed store" not in page


# --- Status buttons ---------------------------------------------------------------------------


@pytest.mark.django_db
def test_us_order_moves_ordered_shipped_delivered_and_lands_in_the_collection(
    client, collector, make_purchase
):
    purchase = make_purchase()
    client.force_login(collector)
    url = reverse("collection:purchase_advance", args=[purchase.pk])

    client.post(url, {"status": S.SHIPPED})
    response = client.post(url, {"status": S.DELIVERED}, follow=True)

    purchase.refresh_from_db()
    assert purchase.status == S.DELIVERED
    assert CollectionItem.objects.get().purchase == purchase
    assert "added to your collection" in response.text


@pytest.mark.django_db
def test_invalid_move_shows_an_error_and_changes_nothing(client, collector, make_purchase):
    purchase = make_purchase()
    client.force_login(collector)

    response = client.post(
        reverse("collection:purchase_advance", args=[purchase.pk]),
        {"status": S.DELIVERED},
        follow=True,
    )

    assert "can&#x27;t move from Ordered to Delivered" in response.text
    purchase.refresh_from_db()
    assert purchase.status == S.ORDERED


@pytest.mark.django_db
def test_cancelling_a_shipped_order_shows_an_error(client, collector, make_purchase):
    purchase = make_purchase(status=S.SHIPPED)
    client.force_login(collector)

    response = client.post(reverse("collection:purchase_cancel", args=[purchase.pk]), follow=True)

    assert "only be cancelled before they ship" in response.text
    purchase.refresh_from_db()
    assert purchase.status == S.SHIPPED


@pytest.mark.django_db
def test_detail_shows_only_the_allowed_next_status_buttons(client, collector, make_purchase):
    purchase = make_purchase(status=S.SHIPPED)
    client.force_login(collector)

    page = client.get(purchase.get_absolute_url()).text

    assert "Mark as in customs" in page
    assert "Mark as delivered" in page
    assert "Mark as shipped" not in page
    assert "Cancel order" not in page


# --- Access -----------------------------------------------------------------------------------

OWN_URLS = [
    "collection:purchase_detail",
    "collection:purchase_update",
    "collection:purchase_delete",
    "collection:purchase_advance",
    "collection:purchase_cancel",
]


@pytest.mark.django_db
@pytest.mark.parametrize(
    "url",
    [reverse("collection:purchase_list"), reverse("collection:purchase_create")]
    + [reverse(name, args=[1]) for name in OWN_URLS],
)
def test_visitor_is_sent_to_login_for_every_purchase_url(client, url):
    response = client.get(url)
    assert response.status_code == 302
    assert response.url == f"{reverse('login')}?next={url}"


@pytest.mark.django_db
@pytest.mark.parametrize("name", OWN_URLS)
def test_another_collector_gets_404_for_my_purchase(
    client, make_purchase, other_collector, figure, us_store, name
):
    purchase = make_purchase()
    client.force_login(other_collector)

    # The detail page is read-only (GET); every other page changes something (POST).
    send = client.get if name == "collection:purchase_detail" else client.post
    response = send(
        reverse(name, args=[purchase.pk]),
        form_data(figure, us_store, estimated_cost="1.00", status=S.SHIPPED),
    )

    assert response.status_code == 404
    purchase.refresh_from_db()
    assert purchase.status == S.ORDERED
    assert purchase.estimated_cost == D("180.00")


@pytest.mark.django_db
@pytest.mark.parametrize("name", ["collection:purchase_detail", "collection:purchase_update"])
def test_another_collector_gets_404_on_get_too(client, make_purchase, other_collector, name):
    purchase = make_purchase()
    client.force_login(other_collector)
    assert client.get(reverse(name, args=[purchase.pk])).status_code == 404


@pytest.mark.django_db
@pytest.mark.parametrize("name", ["collection:purchase_advance", "collection:purchase_cancel"])
def test_advance_and_cancel_reject_get(client, collector, make_purchase, name):
    purchase = make_purchase()
    client.force_login(collector)

    assert client.get(reverse(name, args=[purchase.pk])).status_code == 405
    purchase.refresh_from_db()
    assert purchase.status == S.ORDERED


@pytest.mark.django_db
def test_list_shows_only_my_purchases(
    client, collector, other_collector, make_purchase, make_figure
):
    make_purchase(figure=make_figure("Mine"))
    make_purchase(figure=make_figure("Theirs"), user=other_collector)
    client.force_login(collector)

    page = client.get(reverse("collection:purchase_list")).text

    assert "Mine" in page
    assert "Theirs" not in page


@pytest.mark.django_db
def test_collector_deletes_own_purchase(client, collector, make_purchase):
    purchase = make_purchase()
    client.force_login(collector)

    response = client.post(reverse("collection:purchase_delete", args=[purchase.pk]))

    assert response.url == reverse("collection:purchase_list")
    assert not Purchase.objects.exists()


@pytest.mark.django_db
def test_navbar_shows_my_purchases_only_when_logged_in(client, collector):
    url = reverse("collection:purchase_list")
    assert url not in client.get(reverse("catalog:figure_list")).text
    client.force_login(collector)
    assert url in client.get(reverse("catalog:figure_list")).text


# --- BR14: catalog entries used by purchases can't be deleted ---------------------------------


@pytest.mark.django_db
def test_deleting_a_figure_or_store_used_by_a_purchase_is_blocked(make_purchase, figure, us_store):
    make_purchase()

    for entry in (figure, us_store):
        with pytest.raises(ProtectedError):
            entry.delete()


@pytest.mark.django_db
def test_deleting_a_figure_used_by_a_collection_item_is_blocked(collector, figure):
    CollectionItem.objects.create(user=collector, figure=figure)
    with pytest.raises(ProtectedError):
        figure.delete()


@pytest.mark.django_db
def test_admin_delete_of_a_store_used_by_a_purchase_is_refused(
    admin_client, make_purchase, us_store
):
    make_purchase()

    response = admin_client.post(
        reverse("admin:catalog_store_delete", args=[us_store.pk]), {"post": "yes"}
    )

    assert response.status_code == 200  # the "cannot delete" page, not a redirect
    assert "Cannot delete" in response.text or "would require deleting" in response.text
    assert us_store.__class__.objects.filter(pk=us_store.pk).exists()


@pytest.mark.django_db
def test_admin_shows_status_and_locked_rates_as_read_only(admin_client, make_purchase):
    purchase = make_purchase()
    page = admin_client.get(reverse("admin:collection_purchase_change", args=[purchase.pk])).text
    assert 'name="status"' not in page
    assert 'name="locked_exchange_rate"' not in page


# --- Estimated cost for Japan purchases -------------------------------------------------------


@pytest.mark.django_db
def test_blank_estimate_on_a_japan_purchase_is_the_landed_cost_at_the_locked_rates(
    client, collector, figure, japan_store, rates
):
    client.force_login(collector)

    response = client.post(
        reverse("collection:purchase_create"),
        form_data(figure, japan_store, yen_price="19800", estimated_cost=""),
    )

    assert response.status_code == 302
    purchase = Purchase.objects.get()
    # Doorzo: ¥300 flat, 0%, ¥6,000 shipping, at 0.0062093 and 12.5% (BR1, each line in cents):
    # $122.94 + $1.86 + $37.26 + $15.37 = $177.43
    assert purchase.estimated_cost == D("177.43")
    assert (
        purchase.estimated_cost
        == services.landed_cost(
            D(19800),
            D("0.0062093"),
            flat_fee_yen=D(300),
            proxy_percent=D(0),
            shipping_yen=D(6000),
            import_percent=D("12.5"),
        ).total
    )


@pytest.mark.django_db
def test_a_typed_estimate_on_a_japan_purchase_is_kept(
    client, collector, figure, japan_store, rates
):
    client.force_login(collector)
    client.post(
        reverse("collection:purchase_create"),
        form_data(figure, japan_store, yen_price="19800", estimated_cost="200.00"),
    )
    assert Purchase.objects.get().estimated_cost == D("200.00")


@pytest.mark.django_db
def test_us_purchase_still_needs_an_estimate(client, collector, figure, us_store):
    client.force_login(collector)

    response = client.post(
        reverse("collection:purchase_create"), form_data(figure, us_store, estimated_cost="")
    )

    assert response.status_code == 200
    assert "Enter the estimated cost in US dollars for a US store." in response.text
    assert not Purchase.objects.exists()


@pytest.mark.django_db
def test_clearing_the_estimate_on_edit_recalculates_it_with_the_locked_rates(
    client, collector, figure, japan_store, make_purchase, rates
):
    purchase = make_purchase(store=japan_store, yen_price=D(19800), estimated_cost=D("150.00"))
    ExchangeRate.objects.create(
        rate=D("0.0070000"), rate_date=date(2026, 12, 5), fetched_at=timezone.now()
    )
    client.force_login(collector)

    client.post(
        reverse("collection:purchase_update", args=[purchase.pk]),
        form_data(figure, japan_store, yen_price="19800", estimated_cost=""),
    )

    purchase.refresh_from_db()
    assert purchase.estimated_cost == D("177.43")  # the locked 0.0062093, not the new rate


# --- Thumbnails -------------------------------------------------------------------------------


@pytest.mark.django_db
def test_list_thumbnail_placeholder_is_the_compact_icon_only(client, collector, make_purchase):
    make_purchase()  # the figure has no photo
    client.force_login(collector)

    page = client.get(reverse("collection:purchase_list")).text

    assert "data-compact" in page
    assert "No photo yet" not in page
    assert "Scale figure" not in page
