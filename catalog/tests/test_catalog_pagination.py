import html
import re
from urllib.parse import parse_qs, urlsplit

import pytest
from django.urls import reverse

from catalog.models import Figure, Manufacturer, Series


def next_link(response):
    match = re.search(r'href="([^"]*)" rel="next"', response.content.decode())
    assert match, "page has no Next link"
    return html.unescape(match.group(1))


@pytest.mark.django_db
def test_next_page_keeps_search_filters_and_sort(client, make_figure):
    for n in range(1, 15):  # 14 matches: more than one page of 12
        make_figure(f"Frieren {n:02}", series="Frieren", manufacturer="Claynel")
    # Each of these misses exactly one of the filters.
    make_figure("Frieren Prize", figure_type=Figure.FigureType.PRIZE)
    make_figure("Frieren Touhou Crossover", series="Touhou Project")
    make_figure("Frieren Banpresto", manufacturer="Banpresto")
    make_figure("Reimu Hakurei")
    params = {
        "q": "frieren",
        "series": str(Series.objects.get(name="Frieren").pk),
        "type": Figure.FigureType.SCALE,
        "manufacturer": str(Manufacturer.objects.get(name="Claynel").pk),
        "sort": "-name",
    }

    first = client.get(reverse("catalog:figure_list"), params)
    link = next_link(first)
    second = client.get(link)

    assert {key: values[0] for key, values in parse_qs(urlsplit(link).query).items()} == {
        **params,
        "page": "2",
    }
    assert [figure.name for figure in second.context["figures"]] == ["Frieren 02", "Frieren 01"]
