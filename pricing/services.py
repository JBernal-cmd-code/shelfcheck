"""Pricing calculations (BR1, BR3, BR4, BR6, BR15). The calculations are plain functions,
testable without the database; the exchange rate lookup reads and saves ExchangeRate rows."""

from dataclasses import dataclass
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

import requests
from django.utils import timezone

from .constants import (
    EXCHANGE_RATE_MAX_AGE,
    MARKUP_THRESHOLD,
    MIN_REPORTS_FOR_FLAG,
    TYPICAL_PRICE_WINDOW,
)

CENTS = Decimal("0.01")


def median(prices):
    """The middle value; with an even count, the average of the two middle values."""
    ordered = sorted(prices)
    mid = len(ordered) // 2
    if len(ordered) % 2:
        return ordered[mid]
    return (ordered[mid - 1] + ordered[mid]) / 2


def typical_price(reports):
    """BR3: the median of the 10 most recent reports by date seen, rounded to cents.

    `reports` is (date_seen, price) pairs in the order they were entered. The sort is stable, so
    when two reports share a date seen, the one entered later counts as more recent. No reports
    means no typical price.
    """
    reports = list(reports)
    if not reports:
        return None
    newest = sorted(reports, key=lambda report: report[0])[-TYPICAL_PRICE_WINDOW:]
    return median([price for _, price in newest]).quantize(CENTS, rounding=ROUND_HALF_UP)


def is_marked_up(price, typical, report_count):
    """BR6: at least 25% above the typical price, once the figure has 3+ reports in total.

    `report_count` is every report for the figure, not just the 10 in the window. Prices far
    below typical are never flagged.
    """
    if typical is None or report_count < MIN_REPORTS_FOR_FLAG:
        return False
    return price >= typical * (1 + MARKUP_THRESHOLD)


def recalculate_typical_price(figure):
    """BR4: store the figure's typical price and report count so the catalog can sort by price.

    Called by the price report save/delete signals.
    """
    reports = list(figure.price_reports.order_by("pk").values_list("date_seen", "price"))
    figure.typical_price = typical_price(reports)
    figure.report_count = len(reports)
    figure.save(update_fields=["typical_price", "report_count"])


# --- Landed cost (BR1) ------------------------------------------------------------------------


@dataclass(frozen=True)
class LandedCost:
    """Every line of the Japan cost in USD. The total is the sum of the lines as shown."""

    figure_usd: Decimal
    proxy_fee: Decimal
    shipping: Decimal
    import_fee: Decimal
    total: Decimal


def to_cents(amount):
    return amount.quantize(CENTS, rounding=ROUND_HALF_UP)


def landed_cost(yen_price, rate, *, flat_fee_yen, proxy_percent, shipping_yen, import_percent):
    """BR1: what buying from a Japan store really costs, line by line, in USD.

    Yen amounts (price, flat fee, shipping) are converted with the same rate. Percents are normal
    percents (12.5 means 12.5%). The import fee is charged on the figure's USD price only, not on
    the proxy fee or shipping. Each line is rounded to cents, and the total is the sum of the
    rounded lines so the breakdown always adds up on screen.
    """
    figure_usd = yen_price * rate
    proxy_fee = flat_fee_yen * rate + figure_usd * proxy_percent / 100
    shipping = shipping_yen * rate
    import_fee = figure_usd * import_percent / 100
    lines = [to_cents(amount) for amount in (figure_usd, proxy_fee, shipping, import_fee)]
    return LandedCost(*lines, total=sum(lines))


# --- Exchange rate (BR15) ---------------------------------------------------------------------

FRANKFURTER_URL = "https://api.frankfurter.dev/v1/latest"
FETCH_TIMEOUT_SECONDS = 5


def fetch_frankfurter_rate():
    """The single network call: today's ECB JPY → USD rate as (Decimal rate, rate date).

    The JSON is parsed with Decimal so the rate never passes through a float.
    """
    response = requests.get(
        FRANKFURTER_URL,
        params={"base": "JPY", "symbols": "USD"},
        timeout=FETCH_TIMEOUT_SECONDS,
    )
    response.raise_for_status()
    data = response.json(parse_float=Decimal)
    rate = data["rates"]["USD"]
    if not isinstance(rate, Decimal) or rate <= 0:
        raise ValueError(f"Unexpected rate from Frankfurter: {rate!r}")
    return rate, date.fromisoformat(data["date"])


@dataclass(frozen=True)
class CurrentRate:
    """The rate to use. `rate` is None when nothing is saved and the fetch failed. `is_stale`
    means the live rate was unavailable, so an older saved rate is being used."""

    rate: object = None
    is_stale: bool = False


# Anything that can go wrong with the request or a malformed reply. InvalidOperation (a bad
# number) is an ArithmeticError.
FETCH_ERRORS = (requests.RequestException, KeyError, TypeError, ValueError, ArithmeticError)


def refresh_rate():
    """Fetch the live rate and save it as a new row. Raises one of FETCH_ERRORS on failure."""
    from .models import ExchangeRate  # models imports this module, so import lazily

    rate, rate_date = fetch_frankfurter_rate()
    return ExchangeRate.objects.create(
        rate=rate, rate_date=rate_date, source=ExchangeRate.Source.API
    )


def get_current_rate():
    """BR15: the newest saved rate if it's under 24 hours old; otherwise a freshly fetched one.

    When the fetch fails, the last saved rate is used and marked stale. With nothing saved
    either, there is no rate and the Japan side of the compare page says so.
    """
    from .models import ExchangeRate

    saved = ExchangeRate.objects.order_by("-fetched_at", "-pk").first()
    if saved is not None and timezone.now() - saved.fetched_at < EXCHANGE_RATE_MAX_AGE:
        return CurrentRate(saved)
    try:
        return CurrentRate(refresh_rate())
    except FETCH_ERRORS:
        return CurrentRate(saved, is_stale=saved is not None)


# --- US vs. Japan verdict ---------------------------------------------------------------------


@dataclass(frozen=True)
class Verdict:
    """Which route is cheaper ("us", "japan", or "same") and by how much. `cheaper` is None when
    there is nothing to compare, e.g. a figure with no US reports."""

    cheaper: str | None = None
    difference: Decimal | None = None


def compare_routes(us_price, japan_total):
    if us_price is None or japan_total is None:
        return Verdict()
    if us_price == japan_total:
        return Verdict("same", Decimal("0.00"))
    cheaper = "us" if us_price < japan_total else "japan"
    return Verdict(cheaper, abs(us_price - japan_total))
