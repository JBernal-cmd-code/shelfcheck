"""BR7 + BR8: order status only moves forward through the allowed-moves table."""

from datetime import timedelta

import pytest
from django.core.exceptions import ValidationError
from django.utils import timezone

from collection.models import Purchase

S = Purchase.Status

# The PRD's BR7 table. Everything not listed here must be rejected.
ALLOWED = {
    (S.ORDERED, S.SHIPPED),
    (S.ORDERED, S.CANCELLED),
    (S.SHIPPED, S.IN_CUSTOMS),
    (S.SHIPPED, S.DELIVERED),  # In customs is optional
    (S.IN_CUSTOMS, S.DELIVERED),
}
EVERY_MOVE = [(start, end) for start in S for end in S]


def move(purchase, end):
    if end == S.CANCELLED:
        purchase.cancel()
    else:
        purchase.advance_to(end)


@pytest.mark.django_db
@pytest.mark.parametrize(("start", "end"), EVERY_MOVE, ids=lambda s: s.value)
def test_only_the_moves_in_the_br7_table_are_allowed(make_purchase, start, end):
    purchase = make_purchase(status=start)

    if (start, end) in ALLOWED:
        move(purchase, end)
        purchase.refresh_from_db()
        assert purchase.status == end
    else:
        with pytest.raises(ValidationError):
            move(purchase, end)
        purchase.refresh_from_db()
        assert purchase.status == start


# --- BR8: cancel only before shipping -------------------------------------------------------


@pytest.mark.django_db
@pytest.mark.parametrize("start", [S.SHIPPED, S.IN_CUSTOMS, S.DELIVERED, S.CANCELLED])
def test_cancel_is_rejected_once_the_order_has_left_ordered(make_purchase, start):
    purchase = make_purchase(status=start)

    with pytest.raises(ValidationError, match="only be cancelled before they ship"):
        purchase.cancel()

    purchase.refresh_from_db()
    assert purchase.status == start


@pytest.mark.django_db
@pytest.mark.parametrize("final", [S.DELIVERED, S.CANCELLED])
def test_final_statuses_offer_no_next_move(make_purchase, final):
    purchase = make_purchase(status=final)
    assert purchase.next_statuses == []
    assert not purchase.can_cancel


# --- BR9: preorders don't ship before the release date --------------------------------------


@pytest.fixture
def released_tomorrow(make_figure):
    return make_figure("Maomao 1/7", release_date=timezone.localdate() + timedelta(days=1))


@pytest.mark.django_db
def test_preorder_cant_ship_before_the_release_date(make_purchase, released_tomorrow):
    purchase = make_purchase(figure=released_tomorrow, is_preorder=True)

    with pytest.raises(ValidationError, match="preorder"):
        purchase.advance_to(S.SHIPPED)

    purchase.refresh_from_db()
    assert purchase.status == S.ORDERED


@pytest.mark.django_db
@pytest.mark.parametrize("days_after_release", [0, 1])
def test_preorder_ships_on_or_after_the_release_date(
    make_figure, make_purchase, days_after_release
):
    released = make_figure(
        "Maomao 1/7", release_date=timezone.localdate() - timedelta(days=days_after_release)
    )
    purchase = make_purchase(figure=released, is_preorder=True)

    purchase.advance_to(S.SHIPPED)

    assert purchase.status == S.SHIPPED


@pytest.mark.django_db
def test_a_normal_order_can_ship_before_the_release_date(make_purchase, released_tomorrow):
    purchase = make_purchase(figure=released_tomorrow, is_preorder=False)
    purchase.advance_to(S.SHIPPED)
    assert purchase.status == S.SHIPPED
