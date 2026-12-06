"""Collector collection pages: adding figures directly, photos, and access rules."""

from datetime import date
from io import BytesIO

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db.models import ProtectedError
from django.urls import reverse
from PIL import Image

from collection.models import CollectionItem, Purchase


def png(name="my-frieren.png"):
    buffer = BytesIO()
    Image.new("RGB", (4, 4), "white").save(buffer, "PNG")
    return SimpleUploadedFile(name, buffer.getvalue(), "image/png")


@pytest.fixture
def other_collector(django_user_model):
    return django_user_model.objects.create_user("someone_else", password="pw")


@pytest.fixture
def item(collector, figure):
    return CollectionItem.objects.create(user=collector, figure=figure, notes="Mint in box")


def item_urls(pk):
    return [
        reverse("collection:item_detail", args=[pk]),
        reverse("collection:item_update", args=[pk]),
        reverse("collection:item_delete", args=[pk]),
    ]


# --- Add, edit, remove ------------------------------------------------------------------------


@pytest.mark.django_db
def test_collector_adds_a_figure_they_already_own_with_no_purchase(client, collector, figure):
    client.force_login(collector)

    response = client.post(
        reverse("collection:item_create"),
        {"figure": figure.pk, "date_added": "2025-07-05", "notes": "From a convention"},
    )

    item = CollectionItem.objects.get()
    assert response.status_code == 302
    assert response.url == item.get_absolute_url()
    assert (item.user, item.figure, item.purchase) == (collector, figure, None)
    assert item.date_added == date(2025, 7, 5)
    page = client.get(item.get_absolute_url())
    assert "Added directly" in page.text


@pytest.mark.django_db
def test_collector_uploads_a_photo_of_their_own_copy(client, collector, figure):
    client.force_login(collector)

    client.post(
        reverse("collection:item_create"),
        {"figure": figure.pk, "date_added": "2025-07-05", "photo": png()},
    )

    item = CollectionItem.objects.get()
    assert item.photo.name.startswith("collection/")
    listing = client.get(reverse("collection:item_list"))
    assert item.photo.url in listing.text


@pytest.mark.django_db
def test_a_file_that_isnt_an_image_is_rejected(client, collector, figure):
    client.force_login(collector)
    fake = SimpleUploadedFile("frieren.png", b"not an image", "image/png")

    response = client.post(
        reverse("collection:item_create"),
        {"figure": figure.pk, "date_added": "2025-07-05", "photo": fake},
    )

    assert response.status_code == 200
    assert "photo" in response.context["form"].errors
    assert not CollectionItem.objects.exists()


@pytest.mark.django_db
def test_archived_figures_are_not_offered_when_adding(client, collector, figure, make_figure):
    archived = make_figure("Old Figure", archived=True)
    client.force_login(collector)

    form = client.get(reverse("collection:item_create")).context["form"]
    offered = set(form.fields["figure"].queryset)
    assert figure in offered
    assert archived not in offered


@pytest.mark.django_db
def test_collector_edits_and_removes_their_own_item(client, collector, figure, item):
    client.force_login(collector)

    response = client.post(
        reverse("collection:item_update", args=[item.pk]),
        {"figure": figure.pk, "date_added": "2025-08-01", "notes": "Box a bit dented"},
    )
    item.refresh_from_db()
    assert response.status_code == 302
    assert item.notes == "Box a bit dented"

    response = client.post(reverse("collection:item_delete", args=[item.pk]))
    assert response.url == reverse("collection:item_list")
    assert not CollectionItem.objects.exists()


@pytest.mark.django_db
def test_an_item_from_a_delivered_order_keeps_its_figure_and_links_the_purchase(
    client, collector, make_purchase, make_figure
):
    purchase = make_purchase(status=Purchase.Status.SHIPPED)
    purchase.advance_to(Purchase.Status.DELIVERED)
    item = purchase.collection_item
    other = make_figure("Fern Luminasta")
    client.force_login(collector)

    page = client.get(item.get_absolute_url())
    assert purchase.get_absolute_url() in page.text

    client.post(
        reverse("collection:item_update", args=[item.pk]),
        {"figure": other.pk, "date_added": "2026-12-01", "notes": "Edited"},
    )
    item.refresh_from_db()
    assert item.figure == purchase.figure  # the disabled field ignores the posted figure
    assert item.notes == "Edited"


@pytest.mark.django_db
def test_removing_an_item_keeps_the_purchase(client, collector, make_purchase):
    purchase = make_purchase(status=Purchase.Status.SHIPPED)
    purchase.advance_to(Purchase.Status.DELIVERED)
    client.force_login(collector)

    client.post(reverse("collection:item_delete", args=[purchase.collection_item.pk]))

    assert Purchase.objects.filter(pk=purchase.pk).exists()


# --- Archive rule (BR14) ----------------------------------------------------------------------


@pytest.mark.django_db
def test_deleting_a_figure_used_by_a_collection_item_is_blocked(figure, item):
    with pytest.raises(ProtectedError):
        figure.delete()


# --- Access rules -----------------------------------------------------------------------------


@pytest.mark.django_db
def test_visitors_are_redirected_to_login_for_every_collection_url(client, item):
    login = reverse("login")
    for url in [
        reverse("collection:item_list"),
        reverse("collection:item_create"),
        *item_urls(item.pk),
    ]:
        response = client.get(url)
        assert response.status_code == 302, url
        assert response.url == f"{login}?next={url}"


@pytest.mark.django_db
def test_another_collector_gets_a_404_for_my_item(client, other_collector, item, figure):
    client.force_login(other_collector)

    for url in item_urls(item.pk):
        assert client.get(url).status_code == 404, url
    edit, delete = item_urls(item.pk)[1:]
    assert client.post(edit, {"figure": figure.pk, "date_added": "2025-01-01"}).status_code == 404
    assert client.post(delete).status_code == 404
    item.refresh_from_db()
    assert item.notes == "Mint in box"


@pytest.mark.django_db
def test_the_list_shows_only_my_own_items(client, collector, other_collector, figure, make_figure):
    mine = CollectionItem.objects.create(user=collector, figure=figure)
    theirs = CollectionItem.objects.create(
        user=other_collector, figure=make_figure("Someone Else's Figure")
    )
    client.force_login(collector)

    response = client.get(reverse("collection:item_list"))

    assert list(response.context["items"]) == [mine]
    assert "Someone Else&#x27;s Figure" not in response.text
    assert theirs.get_absolute_url() not in response.text


@pytest.mark.django_db
def test_empty_collection_shows_an_empty_state(client, collector):
    client.force_login(collector)
    response = client.get(reverse("collection:item_list"))
    assert "Your collection is empty" in response.text


@pytest.mark.django_db
def test_navbar_shows_my_collection_only_when_logged_in(client, collector):
    url = reverse("collection:item_list")
    assert f'href="{url}"' not in client.get(reverse("catalog:figure_list")).text
    client.force_login(collector)
    assert f'href="{url}"' in client.get(reverse("catalog:figure_list")).text
