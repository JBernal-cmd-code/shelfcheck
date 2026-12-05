import re

import pytest
from django.urls import reverse

FEATURES = [
    "Spot marked-up prices",
    "See the real cost from Japan",
    "Track your orders and collection",
]


@pytest.mark.django_db
def test_layout_uses_night_theme_from_local_static_files(client):
    html = client.get(reverse("catalog:figure_list")).content.decode()

    assert 'data-theme="night"' in html
    assert "/static/css/tailwind.css" in html
    assert "/static/django-htmx/" in html or "/static/django_htmx/" in html
    external = re.findall(r'(?:src|href)="(https?://[^"]+)"', html)
    assert external == []


@pytest.mark.django_db
def test_layout_has_footer_with_app_name(client):
    html = client.get(reverse("catalog:figure_list")).content.decode()
    footer = html.split("<footer", 1)[1]
    assert "ShelfCheck" in footer


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("url_name", "label"), [("login", "Log in"), ("accounts:signup", "Register")]
)
def test_navbar_marks_the_current_page(client, url_name, label):
    html = client.get(reverse(url_name)).content.decode()
    nav = html.split("</nav>", 1)[0]
    current = re.findall(r'<a [^>]*aria-current="page"[^>]*>([^<]+)</a>', nav)
    assert [text.strip() for text in current] == [label]


@pytest.mark.django_db
@pytest.mark.parametrize("url_name", ["login", "accounts:signup"])
def test_pages_explain_what_shelfcheck_does(client, url_name):
    html = client.get(reverse(url_name)).content.decode()
    for feature in FEATURES:
        assert feature in html


@pytest.mark.django_db
def test_login_error_is_shown_in_an_alert(client):
    response = client.post(reverse("login"), {"username": "nobody", "password": "wrong"})
    html = response.content.decode()
    assert 'class="alert alert-error' in html
    assert "Please enter a correct username and password" in html
