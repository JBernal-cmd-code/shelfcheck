"""Collection calculations (BR12, BR13). Plain functions, testable without the database, plus
the one query that feeds the store fee warning."""

from pricing.constants import FEE_WARNING_MIN_COUNT, FEE_WARNING_THRESHOLD, FEE_WARNING_WINDOW


def is_over_estimate(estimated, actual):
    """BR12: over when actual > estimate × 1.10. Exactly 10% over doesn't count, and a purchase
    with no actual cost yet is never over."""
    if actual is None:
        return False
    return actual > estimated * (1 + FEE_WARNING_THRESHOLD)


def has_fee_warning(purchases):
    """BR13: flag a store when >= 3 of its 10 most recent purchases that have an actual cost are
    over estimate (BR12).

    `purchases` is (order date, estimated, actual) triples in the order they were entered.
    Purchases without an actual cost are skipped before the window is taken. The sort is stable,
    so on a shared order date the one entered later counts as more recent.
    """
    costed = [purchase for purchase in purchases if purchase[2] is not None]
    newest = sorted(costed, key=lambda purchase: purchase[0])[-FEE_WARNING_WINDOW:]
    over = sum(is_over_estimate(estimated, actual) for _, estimated, actual in newest)
    return over >= FEE_WARNING_MIN_COUNT


def store_has_fee_warning(store):
    """BR13 for one store, across every collector's purchases. Only the flag leaves this
    function, never the purchases behind it."""
    if store is None:
        return False
    rows = store.purchases.order_by("pk").values_list("order_date", "estimated_cost", "actual_cost")
    return has_fee_warning(rows)
