"""BR15: the current exchange rate, its 24-hour freshness, and the fallback. The fetch is always
mocked; no test touches the network."""

from datetime import date, timedelta
from decimal import Decimal as D

import pytest
import requests
from django.utils import timezone

from pricing import services
from pricing.models import ExchangeRate


def save_rate(rate="0.0062093", age=timedelta(hours=1), rate_date=date(2026, 12, 4)):
    return ExchangeRate.objects.create(
        rate=D(rate), rate_date=rate_date, fetched_at=timezone.now() - age
    )


def fetch_fails():
    raise requests.ConnectionError("offline")


@pytest.mark.django_db
def test_failed_fetch_falls_back_to_the_last_saved_rate_and_marks_it_stale(monkeypatch):
    saved = save_rate(age=timedelta(hours=30))
    monkeypatch.setattr(services, "fetch_frankfurter_rate", fetch_fails)

    current = services.get_current_rate()

    assert current.rate == saved
    assert current.is_stale is True
    assert ExchangeRate.objects.count() == 1


def fetch_succeeds(rate="0.0062168", rate_date=date(2026, 12, 7)):
    return lambda: (D(rate), rate_date)


def fetch_must_not_run():
    raise AssertionError("A fresh saved rate should be used without fetching.")


@pytest.mark.django_db
def test_fresh_saved_rate_is_used_without_fetching(monkeypatch):
    saved = save_rate(age=timedelta(hours=23))
    monkeypatch.setattr(services, "fetch_frankfurter_rate", fetch_must_not_run)

    assert services.get_current_rate() == services.CurrentRate(saved, is_stale=False)


@pytest.mark.django_db
def test_stale_saved_rate_is_replaced_by_a_new_fetched_row(monkeypatch):
    save_rate(age=timedelta(hours=25))
    monkeypatch.setattr(services, "fetch_frankfurter_rate", fetch_succeeds())

    current = services.get_current_rate()

    assert ExchangeRate.objects.count() == 2
    assert current.is_stale is False
    assert current.rate.rate == D("0.0062168")
    assert current.rate.rate_date == date(2026, 12, 7)
    assert current.rate.source == ExchangeRate.Source.API
    # The new row is now the current one, so the next lookup doesn't fetch again.
    monkeypatch.setattr(services, "fetch_frankfurter_rate", fetch_must_not_run)
    assert services.get_current_rate().rate == current.rate


@pytest.mark.django_db
def test_no_saved_rate_fetches_one(monkeypatch):
    monkeypatch.setattr(services, "fetch_frankfurter_rate", fetch_succeeds())
    current = services.get_current_rate()
    assert current.rate.rate == D("0.0062168")
    assert current.is_stale is False


@pytest.mark.django_db
def test_failed_fetch_with_nothing_saved_means_no_rate(monkeypatch):
    monkeypatch.setattr(services, "fetch_frankfurter_rate", fetch_fails)

    assert services.get_current_rate() == services.CurrentRate(None, is_stale=False)
    assert ExchangeRate.objects.count() == 0


@pytest.mark.django_db
def test_newest_saved_rate_wins_even_if_manual(monkeypatch):
    save_rate("0.0060000", age=timedelta(hours=3))
    manual = save_rate("0.0061000", age=timedelta(hours=1))
    monkeypatch.setattr(services, "fetch_frankfurter_rate", fetch_must_not_run)
    assert services.get_current_rate().rate == manual


@pytest.mark.django_db
@pytest.mark.parametrize(
    "error", [requests.Timeout("slow"), requests.HTTPError("503"), KeyError("rates")]
)
def test_any_fetch_failure_falls_back(monkeypatch, error):
    saved = save_rate(age=timedelta(days=3))

    def fail():
        raise error

    monkeypatch.setattr(services, "fetch_frankfurter_rate", fail)
    assert services.get_current_rate() == services.CurrentRate(saved, is_stale=True)


# --- The fetch itself (requests.get is mocked) ----------------------------------------------


class FakeResponse:
    def __init__(self, text, status=200):
        self.text = text
        self.status = status

    def raise_for_status(self):
        if self.status >= 400:
            raise requests.HTTPError(str(self.status))

    def json(self, **kwargs):
        import json

        return json.loads(self.text, **kwargs)


FRANKFURTER_BODY = '{"amount":1.0,"base":"JPY","date":"2026-12-04","rates":{"USD":0.0062093}}'


def test_fetch_asks_frankfurter_v1_with_a_timeout_and_parses_a_decimal(monkeypatch):
    calls = []

    def fake_get(url, **kwargs):
        calls.append((url, kwargs))
        return FakeResponse(FRANKFURTER_BODY)

    monkeypatch.setattr(services.requests, "get", fake_get)

    rate, rate_date = services.fetch_frankfurter_rate()

    assert type(rate) is D
    assert rate == D("0.0062093")  # exact: a float would not compare equal to this Decimal
    assert rate_date == date(2026, 12, 4)
    url, kwargs = calls[0]
    assert url == "https://api.frankfurter.dev/v1/latest"
    assert kwargs["params"] == {"base": "JPY", "symbols": "USD"}
    assert kwargs["timeout"] == 5


@pytest.mark.parametrize(
    "response",
    [
        FakeResponse("Service Unavailable", status=503),
        FakeResponse("<html>not json</html>"),
        FakeResponse('{"date":"2026-12-04","rates":{}}'),
        FakeResponse('{"date":"2026-12-04","rates":{"USD":0}}'),
        FakeResponse('{"date":"soon","rates":{"USD":0.0062}}'),
    ],
)
def test_fetch_raises_a_fetch_error_for_a_bad_reply(monkeypatch, response):
    monkeypatch.setattr(services.requests, "get", lambda url, **kwargs: response)
    with pytest.raises(services.FETCH_ERRORS):
        services.fetch_frankfurter_rate()
