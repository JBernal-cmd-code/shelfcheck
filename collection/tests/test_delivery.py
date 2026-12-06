"""BR10: a delivered order lands in the collection automatically."""

import pytest

from collection.models import CollectionItem, Purchase

S = Purchase.Status


@pytest.mark.django_db
@pytest.mark.parametrize("start", [S.SHIPPED, S.IN_CUSTOMS])
def test_delivery_creates_exactly_one_collection_item_for_the_purchase(
    make_purchase, collector, figure, start
):
    purchase = make_purchase(status=start)
    assert not CollectionItem.objects.exists()  # not delivered → not in the collection

    purchase.advance_to(S.DELIVERED)

    assert CollectionItem.objects.count() == 1
    item = CollectionItem.objects.get()
    assert (item.user, item.figure, item.purchase) == (collector, figure, purchase)


@pytest.mark.django_db
@pytest.mark.parametrize("status", [S.ORDERED, S.SHIPPED, S.IN_CUSTOMS, S.CANCELLED])
def test_orders_that_arent_delivered_are_never_in_the_collection(make_purchase, status):
    make_purchase(status=status)
    assert not CollectionItem.objects.exists()


@pytest.mark.django_db
def test_deleting_a_delivered_purchase_keeps_the_figure_in_the_collection(make_purchase):
    purchase = make_purchase(status=S.SHIPPED)
    purchase.advance_to(S.DELIVERED)

    purchase.delete()

    item = CollectionItem.objects.get()
    assert item.purchase is None
