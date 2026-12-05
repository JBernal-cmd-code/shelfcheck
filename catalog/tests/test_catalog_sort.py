import pytest
from django.urls import reverse


def listed_names(client, **params):
    response = client.get(reverse("catalog:figure_list"), params)
    assert response.status_code == 200
    return [figure.name for figure in response.context["figures"]]


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("sort", "expected"),
    [
        ("price", ["Cheap", "Mid", "Pricey", "Unpriced A", "Unpriced B"]),
        ("-price", ["Pricey", "Mid", "Cheap", "Unpriced A", "Unpriced B"]),
    ],
)
def test_figures_without_a_typical_price_sort_last_in_both_directions(
    client, make_figure, sort, expected
):
    make_figure("Unpriced B")
    make_figure("Mid", typical_price="180.00")
    make_figure("Unpriced A")
    make_figure("Pricey", typical_price="224.99")
    make_figure("Cheap", typical_price="18.00")

    assert listed_names(client, sort=sort) == expected
