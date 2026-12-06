from decimal import Decimal

import pytest
from django.template import Context, Template

from catalog.money import format_percent, format_usd, format_yen


@pytest.mark.parametrize(
    ("value", "shown"),
    [
        (Decimal("1800.00"), "$1,800.00"),
        (Decimal("1234567.5"), "$1,234,567.50"),
        (Decimal("999.99"), "$999.99"),
        (Decimal(18), "$18.00"),
        (None, "-"),
    ],
)
def test_format_usd_adds_thousands_commas_and_cents(value, shown):
    assert format_usd(value) == shown


def test_usd_template_filter():
    html = Template("{% load money %}{{ price|usd }}").render(Context({"price": Decimal(1800)}))
    assert html == "$1,800.00"


@pytest.mark.parametrize(
    ("value", "shown"),
    [(Decimal(19800), "¥19,800"), (Decimal(300), "¥300"), (Decimal(0), "¥0"), (None, "-")],
)
def test_format_yen_adds_thousands_commas_and_no_decimals(value, shown):
    assert format_yen(value) == shown


@pytest.mark.parametrize(
    ("value", "shown"),
    [
        (Decimal("12.50"), "12.5%"),
        (Decimal("10.00"), "10%"),
        (Decimal("0.00"), "0%"),
        (Decimal(100), "100%"),
        (None, "-"),
    ],
)
def test_format_percent_drops_trailing_zeros_without_scientific_notation(value, shown):
    assert format_percent(value) == shown
