from decimal import Decimal
from importlib import import_module

import pytest

to_percent = import_module("catalog.migrations.0002_percent_fields").to_percent


@pytest.mark.parametrize(
    ("saved", "expected"),
    [
        (Decimal("0.125"), Decimal("12.5")),  # a real fraction becomes a percent
        (Decimal(0), Decimal(0)),
        (Decimal(1), Decimal(100)),  # exactly 100% under the old meaning
        (Decimal("12.5"), Decimal("12.5")),  # the bug: a percent typed into the old field
    ],
)
def test_migration_converts_saved_fractions_to_percents(saved, expected):
    assert to_percent(saved) == expected
