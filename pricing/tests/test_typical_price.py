from datetime import date
from decimal import Decimal

import pytest

from pricing.services import typical_price


def reports(*pairs):
    """(day in Nov 2026, price) pairs, in the order they were entered."""
    return [(date(2026, 11, day), Decimal(price)) for day, price in pairs]


@pytest.mark.parametrize(
    ("entered", "expected"),
    [
        pytest.param(reports((1, "180"), (2, "224.99"), (3, "200")), "200.00", id="odd count"),
        pytest.param(reports((1, "180"), (2, "200")), "190.00", id="even count averages middle"),
        pytest.param(reports((1, "180")), "180.00", id="one report"),
        pytest.param(
            # Prototype set B: Sideshow $180, Crunchyroll $224.99, and the fabricated $1,800 typo.
            reports((1, "180"), (2, "224.99"), (3, "180"), (4, "224.99"), (5, "180"), (6, "1800")),
            "202.50",
            id="prototype typo moves median to 202.50 not mean 465",
        ),
        pytest.param(
            # 12 reports entered out of date order. The two oldest by date seen ($900) are
            # entered last, so a window by entry order would wrongly include them.
            reports(*[(day, "100") for day in range(3, 13)], (1, "900"), (2, "900")),
            "100.00",
            id="window is the 10 most recent by date seen",
        ),
        pytest.param(
            # 11 reports: the oldest ($10) falls out of the window, leaving 5×$50 and 5×$60.
            reports(
                (1, "10"),
                *[(day, "50") for day in range(2, 7)],
                *[(day, "60") for day in range(7, 12)],
            ),
            "55.00",
            id="oldest report falls out of the window",
        ),
    ],
)
def test_typical_price_is_median_of_10_most_recent_by_date_seen(entered, expected):
    assert typical_price(entered) == Decimal(expected)


def test_no_reports_means_no_typical_price():
    assert typical_price([]) is None


def test_same_date_seen_ties_keep_the_later_entered_reports():
    # 11 reports all seen on one day: six $50s entered first, then five $60s. The window drops
    # exactly one report, the first one entered, leaving 5×$50 and 5×$60.
    entered = reports(*[(1, "50")] * 6, *[(1, "60")] * 5)
    assert typical_price(entered) == Decimal("55.00")


@pytest.mark.django_db
def test_same_date_seen_ties_resolve_the_same_way_in_the_database(make_figure, make_report):
    figure = make_figure("Frieren 1/7 Scale Figure")
    for price in ["50"] * 6 + ["60"] * 5:
        make_report(figure, price, date(2026, 11, 1))

    figure.refresh_from_db()
    assert figure.typical_price == Decimal("55.00")
    assert figure.report_count == 11


def test_median_of_even_count_is_the_average_of_the_two_middle_values():
    from pricing.services import median

    assert median([Decimal(4), Decimal(1), Decimal(3), Decimal(2)]) == Decimal("2.5")
