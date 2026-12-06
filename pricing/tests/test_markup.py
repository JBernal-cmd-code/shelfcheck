from decimal import Decimal

import pytest

from pricing.services import is_marked_up

TYPICAL = Decimal("180.00")


@pytest.mark.parametrize(
    ("price", "typical", "report_count", "flagged"),
    [
        pytest.param("225.00", TYPICAL, 3, True, id="exactly 25% over with 3 reports"),
        pytest.param("1800.00", TYPICAL, 7, True, id="far over"),
        pytest.param("224.99", TYPICAL, 3, False, id="24.99% over (Crunchyroll) is not flagged"),
        pytest.param("1800.00", TYPICAL, 2, False, id="under 3 reports is never flagged"),
        pytest.param("18.00", TYPICAL, 7, False, id="far below is not flagged"),
        pytest.param("180.00", TYPICAL, 7, False, id="at typical"),
        pytest.param("50.00", None, 0, False, id="no typical price"),
    ],
)
def test_marked_up_at_25_percent_over_typical_once_there_are_3_reports(
    price, typical, report_count, flagged
):
    assert is_marked_up(Decimal(price), typical, report_count) is flagged
