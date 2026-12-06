"""Once the admin approves a suggestion, its figure works everywhere a catalog figure does.
(In `collection` because it touches the compare page and the purchase and collection forms.)"""

from datetime import date

import pytest
from django.urls import reverse

from catalog.models import FigureSuggestion


@pytest.mark.django_db
def test_an_approved_suggestion_can_be_compared_reported_bought_and_collected(
    client, collector, rates, japan_store
):
    suggestion = FigureSuggestion.objects.create(
        suggested_by=collector,
        name="Himmel 1/7 Scale Figure",
        series_name="Frieren",
        manufacturer_name="Kotobukiya",
        figure_type="scale",
        release_date=date(2027, 3, 31),
    )
    figure = suggestion.approve()
    client.force_login(collector)

    search = client.get(reverse("catalog:figure_list"), {"q": "Himmel"})
    compare = client.get(
        reverse("pricing:compare", args=[figure.pk]),
        {"yen_price": "28000", "store": japan_store.pk},
    )
    report = client.get(reverse("pricing:report_create", args=[figure.pk]))
    purchase_form = client.get(reverse("collection:purchase_create")).context["form"]
    item_form = client.get(reverse("collection:item_create")).context["form"]

    assert list(search.context["figures"]) == [figure]
    assert compare.context["result"] is not None
    assert report.status_code == 200
    assert figure in purchase_form.fields["figure"].queryset
    assert figure in item_form.fields["figure"].queryset
