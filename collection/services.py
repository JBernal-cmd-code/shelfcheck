"""Collection calculations (BR12). Plain functions, testable without the database."""

from pricing.constants import FEE_WARNING_THRESHOLD


def is_over_estimate(estimated, actual):
    """BR12: over when actual > estimate × 1.10. Exactly 10% over doesn't count, and a purchase
    with no actual cost yet is never over."""
    if actual is None:
        return False
    return actual > estimated * (1 + FEE_WARNING_THRESHOLD)
