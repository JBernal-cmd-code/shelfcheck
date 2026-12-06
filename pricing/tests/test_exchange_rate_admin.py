"""ExchangeRate in the admin (manual rates), the model's validation, and the fetch_rate command."""

from datetime import date
from decimal import Decimal as D
from io import StringIO

import pytest
import requests
from django.core.exceptions import ValidationError
from django.core.management import CommandError, call_command
from django.urls import reverse

from pricing import services
from pricing.models import ExchangeRate

ADD_URL = reverse("admin:pricing_exchangerate_add")


def manual_rate_form(rate="0.0062093"):
    return {
        "rate": rate,
        "rate_date": "2026-12-04",
        "fetched_at_0": "2026-12-05",
        "fetched_at_1": "09:00:00",
        "source": "manual",
    }


@pytest.mark.django_db
def test_admin_can_add_a_manual_rate(admin_client):
    response = admin_client.post(ADD_URL, manual_rate_form())
    assert response.status_code == 302
    saved = ExchangeRate.objects.get()
    assert saved.rate == D("0.0062093")
    assert saved.source == ExchangeRate.Source.MANUAL


@pytest.mark.django_db
def test_non_staff_user_cannot_add_a_manual_rate(client, collector):
    client.force_login(collector)

    response = client.post(ADD_URL, manual_rate_form())

    assert response.status_code == 302
    assert response.url.startswith(reverse("admin:login"))
    assert ExchangeRate.objects.count() == 0


@pytest.mark.django_db
def test_visitor_cannot_add_a_manual_rate(client):
    response = client.post(ADD_URL, manual_rate_form())
    assert response.status_code == 302
    assert ExchangeRate.objects.count() == 0


@pytest.mark.django_db
@pytest.mark.parametrize("rate", ["0", "-0.006"])
def test_rate_must_be_greater_than_zero(rate):
    with pytest.raises(ValidationError) as error:
        ExchangeRate(rate=D(rate), rate_date=date(2026, 12, 4)).full_clean()
    assert "rate" in error.value.message_dict


def test_rate_display_has_no_trailing_zeros_or_exponent():
    assert ExchangeRate(rate=D("0.00620930")).rate_display == "0.0062093"
    assert ExchangeRate(rate=D("0.01000000")).rate_display == "0.01"


@pytest.mark.django_db
def test_fetch_rate_command_saves_a_new_row_even_when_a_fresh_one_exists(monkeypatch):
    ExchangeRate.objects.create(rate=D("0.006"), rate_date=date(2026, 12, 3))
    monkeypatch.setattr(
        services, "fetch_frankfurter_rate", lambda: (D("0.0062093"), date(2026, 12, 4))
    )
    out = StringIO()

    call_command("fetch_rate", stdout=out)

    newest = ExchangeRate.objects.first()
    assert ExchangeRate.objects.count() == 2
    assert newest.rate == D("0.0062093")
    assert newest.source == ExchangeRate.Source.API
    assert "1 ¥ = $0.0062093 as of 2026-12-04" in out.getvalue()


@pytest.mark.django_db
def test_fetch_rate_command_reports_a_failure(monkeypatch):
    def fail():
        raise requests.ConnectionError("offline")

    monkeypatch.setattr(services, "fetch_frankfurter_rate", fail)

    with pytest.raises(CommandError, match="Couldn't fetch the rate"):
        call_command("fetch_rate")
    assert ExchangeRate.objects.count() == 0
