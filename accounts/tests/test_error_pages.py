import pytest
from django.urls import reverse


@pytest.mark.django_db
def test_unknown_url_shows_a_friendly_404_page_in_the_base_layout(client, settings):
    settings.DEBUG = False

    response = client.get("/this-page-does-not-exist/")

    assert response.status_code == 404
    html = response.content.decode()
    assert "<nav" in html and "ShelfCheck" in html
    assert "Page not found" in html
    assert f'href="{reverse("catalog:figure_list")}"' in html
    assert "Back to the catalog" in html


@pytest.mark.django_db
def test_permission_denied_shows_a_friendly_403_page(rf):
    from django.contrib.auth.models import AnonymousUser
    from django.core.exceptions import PermissionDenied
    from django.views.defaults import permission_denied

    request = rf.get("/")
    request.user = AnonymousUser()
    response = permission_denied(request, PermissionDenied())

    assert response.status_code == 403
    html = response.content.decode()
    assert "<nav" in html and "Not allowed" in html and "Back to the catalog" in html
