import re

import pytest
from django.urls import reverse


@pytest.mark.django_db
def test_visitor_can_open_the_catalog_and_a_detail_page(client, make_figure):
    figure = make_figure("Frieren 1/7 Scale Figure")

    assert client.get(reverse("catalog:figure_list")).status_code == 200
    assert client.get(reverse("catalog:figure_detail", args=[figure.pk])).status_code == 200


@pytest.mark.django_db
def test_catalog_is_the_home_page(client):
    assert reverse("catalog:figure_list") == "/"


@pytest.mark.django_db
@pytest.mark.parametrize("on_detail", [False, True])
def test_navbar_catalog_link_is_marked_current(client, make_figure, on_detail):
    figure = make_figure("Frieren 1/7 Scale Figure")
    url = (
        reverse("catalog:figure_detail", args=[figure.pk])
        if on_detail
        else reverse("catalog:figure_list")
    )

    nav = client.get(url).content.decode().split("</nav>", 1)[0]
    current = re.findall(r'<a [^>]*aria-current="page"[^>]*>([^<]+)</a>', nav)

    assert [text.strip() for text in current] == ["Catalog"]
