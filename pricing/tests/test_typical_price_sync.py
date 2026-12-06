from datetime import date
from decimal import Decimal

import pytest

from pricing.models import PriceReport


def stored(figure):
    figure.refresh_from_db()
    return figure.typical_price, figure.report_count


@pytest.mark.django_db
def test_stored_typical_price_follows_every_report_change(make_figure, make_report):
    figure = make_figure("Frieren 1/7 Scale Figure")

    first = make_report(figure, "180.00", date(2026, 11, 1))
    assert stored(figure) == (Decimal("180.00"), 1)

    second = make_report(figure, "224.99", date(2026, 11, 2))
    make_report(figure, "200.00", date(2026, 11, 3))
    assert stored(figure) == (Decimal("200.00"), 3)

    second.price = Decimal("1800.00")  # edit
    second.save()
    assert stored(figure) == (Decimal("200.00"), 3)
    first.price = Decimal("300.00")
    first.save()
    assert stored(figure) == (Decimal("300.00"), 3)

    first.delete()
    assert stored(figure) == (Decimal("1000.00"), 2)

    # The admin's "Delete selected" goes through a queryset delete.
    PriceReport.objects.filter(price=Decimal("1800.00")).delete()
    assert stored(figure) == (Decimal("200.00"), 1)

    PriceReport.objects.filter(figure=figure).delete()  # the last report
    assert stored(figure) == (None, 0)
