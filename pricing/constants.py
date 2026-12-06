"""BR18: every business-rule threshold in one place. `collection` imports these too."""

from datetime import timedelta
from decimal import Decimal

# BR6: a report is marked up at >= 25% over typical, once the figure has >= 3 reports in total.
MARKUP_THRESHOLD = Decimal("0.25")
MIN_REPORTS_FOR_FLAG = 3

# BR3: the typical price is the median of the 10 most recent reports by date seen.
TYPICAL_PRICE_WINDOW = 10

# BR12–BR13: a purchase is over estimate when actual > estimate × 1.10, and a store is flagged when
# >= 3 of its last 10 purchases with an actual cost are over estimate.
FEE_WARNING_THRESHOLD = Decimal("0.10")
FEE_WARNING_MIN_COUNT = 3
FEE_WARNING_WINDOW = 10

# BR15: a saved exchange rate older than this is refreshed when needed.
EXCHANGE_RATE_MAX_AGE = timedelta(hours=24)
