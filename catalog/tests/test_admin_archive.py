import pytest
from django.urls import reverse

from catalog.models import Series


@pytest.mark.django_db
def test_archive_selected_archives_only_the_chosen_entries(admin_client):
    chosen = Series.objects.create(name="Touhou Project")
    also_chosen = Series.objects.create(name="Summer Wars")
    untouched = Series.objects.create(name="Frieren: Beyond Journey's End")

    response = admin_client.post(
        reverse("admin:catalog_series_changelist"),
        {"action": "archive_selected", "_selected_action": [chosen.pk, also_chosen.pk]},
    )

    assert response.status_code == 302
    for series in (chosen, also_chosen, untouched):
        series.refresh_from_db()
    assert chosen.archived is True
    assert also_chosen.archived is True
    assert untouched.archived is False
