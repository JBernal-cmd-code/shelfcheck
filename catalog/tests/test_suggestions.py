"""Collectors suggest figures. A suggestion isn't a Figure, so it stays out of the catalog and
every figure choice until the admin approves it. Collectors only ever see their own."""

from datetime import date
from io import BytesIO

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from PIL import Image

from catalog.forms import OTHER
from catalog.models import Figure, FigureSuggestion, Manufacturer, Series

NAME = "Himmel 1/7 Scale Figure"


def png(name="himmel.png"):
    buffer = BytesIO()
    Image.new("RGB", (4, 4), "white").save(buffer, "PNG")
    return SimpleUploadedFile(name, buffer.getvalue(), "image/png")


def form_data(**fields):
    data = {
        "name": NAME,
        "series_choice": OTHER,
        "series_new": "Frieren",
        "manufacturer_choice": OTHER,
        "manufacturer_new": "Kotobukiya",
        "characters": "Himmel",
        "figure_type": "scale",
        "release_date": "2027-03-31",
    }
    data.update(fields)
    return data


@pytest.fixture
def other_collector(django_user_model):
    return django_user_model.objects.create_user("someone_else", password="pw")


@pytest.fixture
def suggestion(collector):
    return FigureSuggestion.objects.create(
        suggested_by=collector,
        name=NAME,
        series_name="Frieren",
        manufacturer_name="Kotobukiya",
        characters="Himmel",
        figure_type="scale",
        release_date=date(2027, 3, 31),
    )


# --- Submitting -------------------------------------------------------------------------------


@pytest.mark.django_db
def test_collector_suggests_a_figure_and_it_is_saved_as_pending(client, collector):
    client.force_login(collector)

    response = client.post(reverse("catalog:suggestion_create"), form_data(photo=png()))

    suggestion = FigureSuggestion.objects.get()
    assert response.status_code == 302
    assert response.url == reverse("catalog:suggestion_list")
    assert suggestion.suggested_by == collector
    assert suggestion.status == FigureSuggestion.Status.PENDING
    assert suggestion.photo.name.startswith("suggestions/")
    assert not Figure.objects.exists()  # nothing reaches the catalog yet


@pytest.mark.django_db
def test_status_in_the_post_is_ignored(client, collector):
    client.force_login(collector)
    client.post(reverse("catalog:suggestion_create"), form_data(status="approved"))
    assert FigureSuggestion.objects.get().status == FigureSuggestion.Status.PENDING
    assert not Figure.objects.exists()


@pytest.mark.django_db
def test_a_file_that_isnt_an_image_is_rejected(client, collector):
    client.force_login(collector)
    fake = SimpleUploadedFile("himmel.png", b"not an image", "image/png")

    response = client.post(reverse("catalog:suggestion_create"), form_data(photo=fake))

    assert "photo" in response.context["form"].errors
    assert not FigureSuggestion.objects.exists()


@pytest.mark.django_db
def test_required_fields_are_required(client, collector):
    client.force_login(collector)
    response = client.post(reverse("catalog:suggestion_create"), {})
    errors = response.context["form"].errors
    assert {"name", "series_choice", "manufacturer_choice", "figure_type", "release_date"} <= set(
        errors
    )
    assert "characters" not in errors and "photo" not in errors


@pytest.mark.django_db
def test_a_figure_already_in_the_catalog_is_caught(client, collector, make_figure):
    make_figure(NAME, series="Frieren")
    client.force_login(collector)

    response = client.post(
        reverse("catalog:suggestion_create"),
        form_data(name="himmel 1/7 scale figure", series_new="FRIEREN"),
    )

    assert "already in the catalog" in str(response.context["form"].errors["name"])
    assert not FigureSuggestion.objects.exists()


@pytest.mark.django_db
def test_suggesting_the_same_figure_twice_is_caught_but_others_can_suggest_it(
    client, collector, other_collector, suggestion
):
    client.force_login(collector)
    response = client.post(reverse("catalog:suggestion_create"), form_data())
    assert "already suggested" in str(response.context["form"].errors["name"])

    client.force_login(other_collector)
    response = client.post(reverse("catalog:suggestion_create"), form_data())
    assert response.status_code == 302
    assert FigureSuggestion.objects.count() == 2


def options(page, prefix):
    """The (value, label) pairs of a dropdown, in order."""
    import re

    select = re.search(rf'<select name="{prefix}_choice".*?</select>', page, re.DOTALL).group(0)
    return re.findall(r'<option value="([^"]*)"[^>]*>([^<]*)</option>', select)


@pytest.mark.django_db
def test_series_and_manufacturer_are_dropdowns_of_existing_names_with_other_last(
    client, collector, make_figure
):
    make_figure("Fern Luminasta", series="Frieren", manufacturer="SEGA")
    make_figure("Old Figure", series="Archived Series", manufacturer="Old Maker")
    Series.objects.filter(name="Archived Series").update(archived=True)
    Manufacturer.objects.filter(name="Old Maker").update(archived=True)
    client.force_login(collector)

    page = client.get(reverse("catalog:suggestion_create")).text

    assert options(page, "series") == [
        ("", "Choose a series"),
        ("Frieren", "Frieren"),
        (OTHER, "Other (type a new one)"),
    ]
    assert options(page, "manufacturer") == [
        ("", "Choose a manufacturer"),
        ("SEGA", "SEGA"),
        (OTHER, "Other (type a new one)"),
    ]
    assert "<datalist" not in page


@pytest.mark.django_db
def test_new_name_boxes_work_without_javascript(client, collector):
    """The boxes are in the page and visible by default with their note; only the script hides
    them, and it keys off these data attributes."""
    client.force_login(collector)

    page = client.get(reverse("catalog:suggestion_create")).text

    for prefix in ["series", "manufacturer"]:
        assert f'data-other-select="{prefix}"' in page
        assert f'data-other-input="{prefix}"' in page
    assert page.count("data-other-box") == 2
    assert page.count(" data-nojs-note>") == 2
    assert " hidden" not in page.split("<form")[1].split("</form>")[0]
    assert "Leave it blank when you pick a series from the list" in page


@pytest.mark.django_db
def test_picking_existing_names_saves_them_as_they_are(client, collector, make_figure):
    make_figure("Fern Luminasta", series="Frieren", manufacturer="SEGA")
    client.force_login(collector)

    client.post(
        reverse("catalog:suggestion_create"),
        form_data(
            series_choice="Frieren",
            series_new="",
            manufacturer_choice="SEGA",
            manufacturer_new="",
        ),
    )

    suggestion = FigureSuggestion.objects.get()
    assert (suggestion.series_name, suggestion.manufacturer_name) == ("Frieren", "SEGA")


@pytest.mark.django_db
def test_other_saves_the_typed_name_tidied(client, collector):
    client.force_login(collector)

    client.post(
        reverse("catalog:suggestion_create"),
        form_data(series_new="  Dandadan  ", manufacturer_new="Max   Factory"),
    )

    suggestion = FigureSuggestion.objects.get()
    assert (suggestion.series_name, suggestion.manufacturer_name) == ("Dandadan", "Max Factory")


@pytest.mark.django_db
def test_other_without_a_typed_name_is_an_error(client, collector):
    client.force_login(collector)

    response = client.post(reverse("catalog:suggestion_create"), form_data(series_new=""))

    assert response.context["form"].errors["series_new"] == ["Type the new series name."]
    assert not FigureSuggestion.objects.exists()


@pytest.mark.django_db
def test_nothing_picked_and_nothing_typed_is_an_error(client, collector):
    client.force_login(collector)

    response = client.post(
        reverse("catalog:suggestion_create"),
        form_data(manufacturer_choice="", manufacturer_new=""),
    )

    assert "Choose a manufacturer" in response.context["form"].errors["manufacturer_choice"][0]


@pytest.mark.django_db
def test_without_javascript_a_typed_name_with_nothing_picked_is_accepted(client, collector):
    client.force_login(collector)

    client.post(
        reverse("catalog:suggestion_create"),
        form_data(series_choice="", series_new="Dandadan"),
    )

    assert FigureSuggestion.objects.get().series_name == "Dandadan"


@pytest.mark.django_db
def test_picking_from_the_list_and_typing_a_name_asks_which_one(client, collector, make_figure):
    make_figure("Fern Luminasta", series="Frieren")
    client.force_login(collector)

    response = client.post(
        reverse("catalog:suggestion_create"),
        form_data(series_choice="Frieren", series_new="Dandadan"),
    )

    assert "Leave this blank" in response.context["form"].errors["series_new"][0]
    assert not FigureSuggestion.objects.exists()


@pytest.mark.django_db
def test_a_name_that_isnt_in_the_list_is_rejected(client, collector, make_figure):
    make_figure("Old Figure", series="Archived Series")
    Series.objects.filter(name="Archived Series").update(archived=True)
    client.force_login(collector)

    response = client.post(
        reverse("catalog:suggestion_create"), form_data(series_choice="Archived Series")
    )

    assert "series_choice" in response.context["form"].errors
    assert not FigureSuggestion.objects.exists()


@pytest.mark.django_db
def test_a_typed_new_name_that_matches_an_existing_one_is_reused_on_approval(
    client, collector, make_figure
):
    existing = make_figure("Fern Luminasta", series="Frieren", manufacturer="SEGA")
    client.force_login(collector)
    client.post(
        reverse("catalog:suggestion_create"),
        form_data(series_new="frieren", manufacturer_new="sega"),
    )

    figure = FigureSuggestion.objects.get().approve()

    assert (figure.series, figure.manufacturer) == (existing.series, existing.manufacturer)
    assert Series.objects.count() == 1 and Manufacturer.objects.count() == 1


# --- The pending rule -------------------------------------------------------------------------


@pytest.mark.django_db
def test_a_pending_suggestion_is_hidden_from_the_catalog_and_every_figure_choice(
    client, collector, suggestion, make_figure
):
    make_figure("Frieren 1/7 Scale Figure", series="Frieren")
    client.force_login(collector)

    pages = {
        "catalog": client.get(reverse("catalog:figure_list")),
        "search": client.get(reverse("catalog:figure_list"), {"q": "Himmel"}),
        "purchase form": client.get(reverse("collection:purchase_create")),
        "collection form": client.get(reverse("collection:item_create")),
    }

    for page, response in pages.items():
        assert response.status_code == 200, page
        assert NAME not in response.text, page
    assert "No figures match" in pages["search"].text
    assert list(Figure.objects.values_list("name", flat=True)) == ["Frieren 1/7 Scale Figure"]


@pytest.mark.django_db
def test_rejected_suggestions_stay_hidden(client, collector, suggestion):
    suggestion.reject()
    client.force_login(collector)
    response = client.get(reverse("catalog:figure_list"), {"q": "Himmel"})
    assert NAME not in response.text.split("No figures match")[0]
    assert not Figure.objects.exists()


# --- My suggestions ---------------------------------------------------------------------------


@pytest.mark.django_db
def test_my_suggestions_shows_each_status(client, collector, suggestion):
    approved = FigureSuggestion.objects.create(
        suggested_by=collector,
        name="Fern Nendoroid",
        series_name="Frieren",
        manufacturer_name="Good Smile Company",
        figure_type="scale",
        release_date=date(2027, 1, 1),
    )
    figure = approved.approve()
    rejected = FigureSuggestion.objects.create(
        suggested_by=collector,
        name="Typo Figure",
        series_name="Frieren",
        manufacturer_name="SEGA",
        figure_type="prize",
        release_date=date(2027, 1, 1),
    )
    rejected.reject()
    client.force_login(collector)

    page = client.get(reverse("catalog:suggestion_list")).text

    assert NAME in page and "Pending" in page
    assert "Approved" in page and figure.get_absolute_url() in page
    assert "Typo Figure" in page and "Rejected" in page


@pytest.mark.django_db
def test_other_collectors_never_see_my_suggestions(client, other_collector, suggestion):
    client.force_login(other_collector)

    response = client.get(reverse("catalog:suggestion_list"))

    assert list(response.context["suggestions"]) == []
    assert NAME not in response.text
    assert "No suggestions yet" in response.text


@pytest.mark.django_db
def test_visitors_are_redirected_to_login_for_suggestion_pages(client):
    login = reverse("login")
    for url in [reverse("catalog:suggestion_list"), reverse("catalog:suggestion_create")]:
        response = client.get(url)
        assert response.status_code == 302, url
        assert response.url == f"{login}?next={url}"
    assert client.post(reverse("catalog:suggestion_create"), form_data()).status_code == 302
    assert not FigureSuggestion.objects.exists()


# --- Links ------------------------------------------------------------------------------------


@pytest.mark.django_db
def test_an_empty_search_links_to_a_prefilled_suggestion(client, collector):
    client.force_login(collector)

    page = client.get(reverse("catalog:figure_list"), {"q": "Himmel & Frieren"}).text

    url = reverse("catalog:suggestion_create") + "?name=Himmel%20%26%20Frieren"
    assert f'href="{url}"' in page
    form = client.get(url).context["form"]
    assert form["name"].value() == "Himmel & Frieren"


@pytest.mark.django_db
def test_no_suggest_link_on_an_empty_page_without_a_search(client, make_figure):
    make_figure("Fern Luminasta", figure_type="prize")
    page = client.get(reverse("catalog:figure_list"), {"type": "ichiban_kuji"}).text
    assert "No figures match" in page
    assert "data-suggest-empty" not in page


@pytest.mark.django_db
def test_suggest_links_on_the_catalog_and_the_figure_forms(client, collector):
    assert "data-suggest-link" not in client.get(reverse("catalog:figure_list")).text

    client.force_login(collector)
    for url in [
        reverse("catalog:figure_list"),
        reverse("collection:item_create"),
        reverse("collection:purchase_create"),
    ]:
        page = client.get(url).text
        assert f'href="{reverse("catalog:suggestion_create")}"' in page, url
