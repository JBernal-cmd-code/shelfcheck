import pytest
from django.urls import reverse


@pytest.mark.django_db
def test_archived_figure_is_hidden_from_browsing_but_its_detail_page_still_loads(
    client, make_figure
):
    make_figure("Frieren 1/7 Scale Figure")
    retired = make_figure("Frieren Glasscape", archived=True)
    list_url = reverse("catalog:figure_list")

    listed = [f.name for f in client.get(list_url).context["figures"]]
    searched = [f.name for f in client.get(list_url, {"q": "Glasscape"}).context["figures"]]
    detail = client.get(reverse("catalog:figure_detail", args=[retired.pk]))

    assert listed == ["Frieren 1/7 Scale Figure"]
    assert searched == []
    assert detail.status_code == 200
    assert "Frieren Glasscape" in detail.content.decode()
    assert ">Archived<" in detail.content.decode()
