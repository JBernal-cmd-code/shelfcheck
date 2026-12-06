from decimal import Decimal

import pytest
from django.template import Context, Template

from catalog.money import format_usd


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
