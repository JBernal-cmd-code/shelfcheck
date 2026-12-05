from datetime import date
from decimal import Decimal

import pytest

from catalog.models import Character, Figure, Manufacturer, Series


@pytest.fixture
def make_figure(db):
    """Create a figure with sensible defaults. Series, manufacturer and characters are given by
    name and created on first use."""

    def make(name, *, series="Frieren", manufacturer="Claynel", characters=(), **fields):
        fields.setdefault("figure_type", Figure.FigureType.SCALE)
        fields.setdefault("release_date", date(2025, 1, 1))
        if fields.get("typical_price") is not None:
            fields["typical_price"] = Decimal(fields["typical_price"])
        figure = Figure.objects.create(
            name=name,
            series=Series.objects.get_or_create(name=series)[0],
            manufacturer=Manufacturer.objects.get_or_create(name=manufacturer)[0],
            **fields,
        )
        figure.characters.set([Character.objects.get_or_create(name=c)[0] for c in characters])
        return figure

    return make
