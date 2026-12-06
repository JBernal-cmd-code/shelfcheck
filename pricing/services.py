"""Pricing calculations (BR3, BR4, BR6). Plain functions, testable without the database."""

from decimal import ROUND_HALF_UP, Decimal

from .constants import MARKUP_THRESHOLD, MIN_REPORTS_FOR_FLAG, TYPICAL_PRICE_WINDOW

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
