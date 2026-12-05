import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse

PASSWORD = "figure-shelf-2026"


@pytest.mark.django_db
@pytest.mark.parametrize("url_name", ["catalog:figure_list", "login", "accounts:signup"])
def test_visitor_can_open_public_pages(client, url_name):
    assert client.get(reverse(url_name)).status_code == 200


@pytest.mark.django_db
def test_visitor_navbar_shows_login_and_register(client):
    html = client.get(reverse("catalog:figure_list")).content.decode()
    assert reverse("login") in html
    assert reverse("accounts:signup") in html
    assert "Log out" not in html


@pytest.mark.django_db
def test_signup_creates_user_and_logs_them_in(client):
    response = client.post(
        reverse("accounts:signup"),
        {"username": "mika", "password1": PASSWORD, "password2": PASSWORD},
        follow=True,
    )

    assert get_user_model().objects.filter(username="mika").exists()
    assert response.context["user"].is_authenticated
    assert response.context["user"].username == "mika"
    html = response.content.decode()
    assert "mika" in html
    assert "Log out" in html


@pytest.mark.django_db
def test_logout_rejects_get(client, django_user_model):
    user = django_user_model.objects.create_user("mika", password=PASSWORD)
    client.force_login(user)

    assert client.get(reverse("logout")).status_code == 405
    assert client.get(reverse("catalog:figure_list")).context["user"].is_authenticated


@pytest.mark.django_db
def test_logout_works_with_post(client, django_user_model):
    user = django_user_model.objects.create_user("mika", password=PASSWORD)
    client.force_login(user)

    response = client.post(reverse("logout"), follow=True)

    assert not response.context["user"].is_authenticated


@pytest.mark.django_db
def test_login_logs_user_in(client, django_user_model):
    django_user_model.objects.create_user("mika", password=PASSWORD)

    response = client.post(
        reverse("login"), {"username": "mika", "password": PASSWORD}, follow=True
    )

    assert response.context["user"].is_authenticated


@pytest.mark.django_db
def test_non_staff_user_is_sent_to_admin_login(client, django_user_model):
    user = django_user_model.objects.create_user("mika", password=PASSWORD)
    client.force_login(user)

    response = client.get("/admin/")

    assert response.status_code == 302
    assert response.url.startswith(reverse("admin:login"))


@pytest.mark.django_db
def test_staff_user_can_open_admin(admin_client):
    assert admin_client.get("/admin/").status_code == 200
