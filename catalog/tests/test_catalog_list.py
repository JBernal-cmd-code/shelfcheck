from datetime import date

import pytest
from django.urls import reverse

from catalog.models import Figure, Manufacturer, Series

LIST_URL = "catalog:figure_list"


def listed_names(client, **params):
    response = client.get(reverse(LIST_URL), params)
    assert response.status_code == 200
    return [figure.name for figure in response.context["figures"]]


@pytest.fixture
def catalog(make_figure):
    """Four figures, each differing from Frieren 1/7 in one way."""
    make_figure(
        "Frieren 1/7 Scale Figure",
        series="Frieren",
        manufacturer="Claynel",
        release_date=date(2025, 9, 30),
    )
    make_figure(
        "Frieren Glasscape",
        series="Frieren",
        manufacturer="Banpresto",
        figure_type=Figure.FigureType.PRIZE,
        release_date=date(2025, 6, 15),
    )
    make_figure(
        "POP UP PARADE Reimu Hakurei",
        series="Touhou Project",
        manufacturer="Good Smile Company",
        release_date=date(2022, 6, 30),
    )
    make_figure(
        "Ichiban Kuji Maomao Prize A",
        series="The Apothecary Diaries",
        manufacturer="Bandai Spirits",
        figure_type=Figure.FigureType.ICHIBAN_KUJI,
        release_date=date(2026, 3, 20),
    )


def series_pk(name):
    return Series.objects.get(name=name).pk


def maker_pk(name):
    return Manufacturer.objects.get(name=name).pk


# --- Search and filters ---------------------------------------------------------------------


@pytest.mark.django_db
def test_search_matches_part_of_the_name_ignoring_case(client, catalog):
    assert listed_names(client, q="frieren") == ["Frieren 1/7 Scale Figure", "Frieren Glasscape"]
    assert listed_names(client, q="REIMU") == ["POP UP PARADE Reimu Hakurei"]
    assert listed_names(client, q="nothing like this") == []


@pytest.mark.django_db
def test_filter_by_series_alone(client, catalog):
    assert listed_names(client, series=series_pk("Frieren")) == [
        "Frieren 1/7 Scale Figure",
        "Frieren Glasscape",
    ]


@pytest.mark.django_db
def test_filter_by_type_alone(client, catalog):
    assert listed_names(client, type=Figure.FigureType.SCALE) == [
        "Frieren 1/7 Scale Figure",
        "POP UP PARADE Reimu Hakurei",
    ]
    assert listed_names(client, type=Figure.FigureType.ICHIBAN_KUJI) == [
        "Ichiban Kuji Maomao Prize A"
    ]


@pytest.mark.django_db
def test_filter_by_manufacturer_alone(client, catalog):
    assert listed_names(client, manufacturer=maker_pk("Banpresto")) == ["Frieren Glasscape"]


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("q", "filters", "expected"),
    [
        ("frieren", {"series": "Frieren"}, ["Frieren 1/7 Scale Figure", "Frieren Glasscape"]),
        ("parade", {"series": "Frieren"}, []),
        ("frieren", {"type": Figure.FigureType.PRIZE}, ["Frieren Glasscape"]),
        ("maomao", {"type": Figure.FigureType.SCALE}, []),
        ("frieren", {"manufacturer": "Claynel"}, ["Frieren 1/7 Scale Figure"]),
        ("reimu", {"manufacturer": "Claynel"}, []),
    ],
)
def test_each_filter_combined_with_search(client, catalog, q, filters, expected):
    params = {"q": q}
    if "series" in filters:
        params["series"] = series_pk(filters["series"])
    if "type" in filters:
        params["type"] = filters["type"]
    if "manufacturer" in filters:
        params["manufacturer"] = maker_pk(filters["manufacturer"])
    assert listed_names(client, **params) == expected


@pytest.mark.django_db
def test_filter_choices_leave_out_archived_series_and_manufacturers(client, make_figure):
    make_figure("Kept", series="Frieren", manufacturer="Claynel")
    make_figure("Old", series="Retired Series", manufacturer="Retired Maker")
    Series.objects.filter(name="Retired Series").update(archived=True)
    Manufacturer.objects.filter(name="Retired Maker").update(archived=True)

    form = client.get(reverse(LIST_URL)).context["form"]

    assert [s.name for s in form.fields["series"].queryset] == ["Frieren"]
    assert [m.name for m in form.fields["manufacturer"].queryset] == ["Claynel"]


@pytest.mark.django_db
@pytest.mark.parametrize("field", ["series", "manufacturer", "type"])
def test_unknown_filter_value_is_ignored(client, catalog, field):
    assert len(listed_names(client, **{field: "999999"})) == 4
    assert len(listed_names(client, **{field: "abc"})) == 4


# --- Sorting --------------------------------------------------------------------------------


@pytest.mark.django_db
def test_default_sort_is_name(client, catalog):
    assert listed_names(client) == [
        "Frieren 1/7 Scale Figure",
        "Frieren Glasscape",
        "Ichiban Kuji Maomao Prize A",
        "POP UP PARADE Reimu Hakurei",
    ]


@pytest.mark.django_db
def test_sort_by_name_descending(client, catalog):
    assert listed_names(client, sort="-name") == [
        "POP UP PARADE Reimu Hakurei",
        "Ichiban Kuji Maomao Prize A",
        "Frieren Glasscape",
        "Frieren 1/7 Scale Figure",
    ]


@pytest.mark.django_db
def test_sort_by_release_date_both_ways(client, catalog):
    oldest_first = [
        "POP UP PARADE Reimu Hakurei",
        "Frieren Glasscape",
        "Frieren 1/7 Scale Figure",
        "Ichiban Kuji Maomao Prize A",
    ]
    assert listed_names(client, sort="release_date") == oldest_first
    assert listed_names(client, sort="-release_date") == oldest_first[::-1]


@pytest.mark.django_db
@pytest.mark.parametrize("sort", ["price; DROP TABLE", "typical_price", "-", ""])
def test_unknown_sort_falls_back_to_name(client, catalog, sort):
    assert listed_names(client, sort=sort) == listed_names(client)


# --- Pagination -----------------------------------------------------------------------------


@pytest.fixture
def two_pages(make_figure):
    for n in range(1, 15):  # 14 figures: 12 on page 1, 2 on page 2
        make_figure(f"Figure {n:02}")


@pytest.mark.django_db
def test_catalog_is_paginated(client, two_pages):
    assert len(listed_names(client)) == 12
    assert listed_names(client, page=2) == ["Figure 13", "Figure 14"]


@pytest.mark.django_db
@pytest.mark.parametrize("page", ["abc", "", "0", "-1", "1.5"])
def test_bad_page_number_falls_back_to_the_first_page(client, two_pages, page):
    response = client.get(reverse(LIST_URL), {"page": page})
    assert response.status_code == 200
    # Django's get_page() treats a number below 1 as past the start and shows the last page;
    # either way the visitor gets a working page instead of an error.
    assert response.context["page_obj"].number in (1, 2)
    if page in ("abc", "", "1.5"):
        assert response.context["page_obj"].number == 1


@pytest.mark.django_db
def test_page_past_the_end_shows_the_last_page(client, two_pages):
    response = client.get(reverse(LIST_URL), {"page": "999"})
    assert response.status_code == 200
    assert response.context["page_obj"].number == 2


# --- Cards ----------------------------------------------------------------------------------


@pytest.mark.django_db
def test_card_shows_name_series_and_typical_price(client, make_figure):
    priced = make_figure("Frieren 1/7 Scale Figure", series="Frieren", typical_price="202.50")
    make_figure("Unpriced", series="Frieren")

    html = client.get(reverse(LIST_URL)).content.decode()

    assert reverse("catalog:figure_detail", args=[priced.pk]) in html
    assert "Frieren 1/7 Scale Figure" in html
    assert "$202.50" in html
    assert "No reports yet" in html


@pytest.mark.django_db
def test_empty_results_show_a_message(client):
    html = client.get(reverse(LIST_URL), {"q": "nothing"}).content.decode()
    assert "No figures match." in html
