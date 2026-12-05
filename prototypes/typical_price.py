"""Mean vs. median prototype for ShelfCheck's typical price.

Checks docs/decisions.md section 2 (typical price = median of the 10 most recent US
reports) and section 6 (markup flag at >= 25% over typical, only with >= 3 reports).

No Django. Run from the repo root:

    uv run python prototypes/typical_price.py

Prices come from docs/research.md Appendix B. Appendix B only has one or two real
prices per figure, so the *number of reports* and the *dates seen* are made up to
build realistic sets (several collectors reporting the same store price). The $1,800
and $18 prices are FABRICATED typos, as research.md says.
"""

from dataclasses import dataclass
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

# Same names and values as decisions.md section 6.
MARKUP_THRESHOLD = Decimal("0.25")
MIN_REPORTS_FOR_FLAG = 3
WINDOW = 10  # decisions.md section 2: the 10 most recent reports

SIDESHOW = "Sideshow (verified)"
CRUNCHY = "Crunchyroll (unverified)"
TYPO_HIGH = "FAKE typo, extra 0"
TYPO_LOW = "FAKE typo, dropped 0"
PUP_OLD = "GSC line price, Reimu"
PUP_NEW = "GSC line price, King Kazma"


@dataclass(frozen=True)
class Report:
    seen: date
    price: Decimal
    source: str


@dataclass(frozen=True)
class PriceSet:
    name: str
    unit: str  # "USD" or "JPY"
    note: str
    reports: list[Report]


# --- The logic being prototyped (would become pricing/services.py) -------------------


def mean(prices: list[Decimal]) -> Decimal:
    return sum(prices, Decimal(0)) / len(prices)


def median(prices: list[Decimal]) -> Decimal:
    s = sorted(prices)
    mid = len(s) // 2
    if len(s) % 2:
        return s[mid]
    return (s[mid - 1] + s[mid]) / 2


def most_recent(reports: list[Report], window: int | None = WINDOW) -> list[Report]:
    """Newest `window` reports by date seen. window=None means all reports."""
    ordered = sorted(reports, key=lambda r: r.seen)
    return ordered if window is None else ordered[-window:]


def is_marked_up(price: Decimal, typical: Decimal, report_count: int) -> bool:
    """decisions.md section 6. report_count is ALL reports, not just the window."""
    if report_count < MIN_REPORTS_FOR_FLAG:
        return False
    return price >= typical * (1 + MARKUP_THRESHOLD)


def pct_over(price: Decimal, typical: Decimal) -> Decimal:
    return (price / typical - 1) * 100


# --- Data (docs/research.md Appendix B) ---------------------------------------------


def usd(s: str) -> Decimal:
    return Decimal(s)


FRIEREN_BASE = [
    Report(date(2026, 9, 10), usd("180.00"), SIDESHOW),
    Report(date(2026, 9, 18), usd("224.99"), CRUNCHY),
    Report(date(2026, 10, 2), usd("180.00"), SIDESHOW),
    Report(date(2026, 10, 20), usd("224.99"), CRUNCHY),
    Report(date(2026, 11, 5), usd("180.00"), SIDESHOW),
]

SETS = [
    PriceSet(
        "A. Frieren 1/7, real prices only",
        "USD",
        "Sideshow $180 and Crunchyroll $224.99, each reported more than once.",
        FRIEREN_BASE,
    ),
    PriceSet(
        "B. Frieren 1/7 + $1,800 typo (extra 0)",
        "USD",
        "Set A plus one fabricated report with an extra zero.",
        FRIEREN_BASE + [Report(date(2026, 11, 20), usd("1800.00"), TYPO_HIGH)],
    ),
    PriceSet(
        "C. Frieren 1/7 + $18 typo (dropped 0)",
        "USD",
        "Set A plus one fabricated report with a dropped zero.",
        FRIEREN_BASE + [Report(date(2026, 11, 20), usd("18.00"), TYPO_LOW)],
    ),
]

# POP UP PARADE: Appendix B only has the Japanese line price (yen), no US price.
# The math is ratio-based, so yen works the same as dollars for this test.
# 8 reports at the old price, then 7 after the increase (preorders opened 2022-07-26).
PUP_REPORTS = [
    Report(date(2022, m, d), Decimal(3900), PUP_OLD)
    for m, d in [(2, 1), (2, 20), (3, 10), (4, 2), (4, 25), (5, 15), (6, 5), (6, 28)]
] + [
    Report(date(2022, m, d), Decimal(4800), PUP_NEW)
    for m, d in [(8, 1), (8, 20), (9, 9), (10, 1), (10, 22), (11, 10), (11, 30)]
]

PRICE_CHANGE = PriceSet(
    "D. POP UP PARADE price change (JPY 3,900 -> 4,800)",
    "JPY",
    "8 reports at the old line price, then 7 at the new one. Yen, since Appendix B "
    "has no US price.",
    PUP_REPORTS,
)


# --- Output helpers ------------------------------------------------------------------


def money(value: Decimal, unit: str) -> str:
    if unit == "JPY":
        return f"JPY {value.quantize(Decimal(1), ROUND_HALF_UP):,}"
    return f"${value.quantize(Decimal('0.01'), ROUND_HALF_UP):,}"


def pct(value: Decimal) -> str:
    # Two decimals so $224.99 vs $180 shows +24.99%, not a misleading +25.0%.
    return f"{value.quantize(Decimal('0.01'), ROUND_HALF_UP):+}%"


def table(headers: list[str], rows: list[list[str]], right: set[int] = frozenset()) -> None:
    widths = [max(len(str(x)) for x in col) for col in zip(headers, *rows)]

    def line(cells: list[str]) -> str:
        out = []
        for i, (cell, w) in enumerate(zip(cells, widths)):
            out.append(str(cell).rjust(w) if i in right else str(cell).ljust(w))
        return "  " + " | ".join(out)

    print(line(headers))
    print("  " + "-+-".join("-" * w for w in widths))
    for row in rows:
        print(line(row))


def heading(text: str) -> None:
    print()
    print("=" * 88)
    print(text)
    print("=" * 88)


def flag_cell(price: Decimal, typical: Decimal, count: int) -> str:
    return "FLAGGED" if is_marked_up(price, typical, count) else "-"


# --- Sections ------------------------------------------------------------------------


def show_set(ps: PriceSet) -> tuple[Decimal, Decimal, int, int]:
    """Parts 1 and 2: mean, median, and which reports are flagged against each."""
    print(f"\n{ps.name}")
    print(f"  {ps.note}")
    total = len(ps.reports)
    window = most_recent(ps.reports)
    prices = [r.price for r in window]
    m, med = mean(prices), median(prices)
    rows = []
    for i, r in enumerate(most_recent(ps.reports, None), 1):
        rows.append(
            [
                str(i),
                r.seen.isoformat(),
                money(r.price, ps.unit),
                r.source,
                pct(pct_over(r.price, m)),
                flag_cell(r.price, m, total),
                pct(pct_over(r.price, med)),
                flag_cell(r.price, med, total),
            ]
        )
    table(
        ["#", "Seen", "Price", "Source", "vs mean", "Flag(mean)", "vs median", "Flag(median)"],
        rows,
        right={0, 2, 4, 6},
    )
    line = (
        f"  Mean {money(m, ps.unit)} (flag at >= {money(m * 125 / 100, ps.unit)})   "
        f"Median {money(med, ps.unit)} (flag at >= {money(med * 125 / 100, ps.unit)})"
    )
    print(line)
    print(f"  Based on {len(window)} of {total} reports (window = last {WINDOW}).")
    n_mean = sum(is_marked_up(r.price, m, total) for r in ps.reports)
    n_med = sum(is_marked_up(r.price, med, total) for r in ps.reports)
    return m, med, n_mean, n_med


def show_two_reports() -> None:
    """Part 3: what the >= 3 report rule does with only 2 reports."""
    heading("3. ONLY 2 REPORTS (flag needs >= 3)")
    cases = [
        ("Sideshow + Crunchyroll", [usd("180.00"), usd("224.99")]),
        ("Sideshow + $1,800 typo", [usd("180.00"), usd("1800.00")]),
        ("Sideshow + $18 typo", [usd("180.00"), usd("18.00")]),
        ("...then a 3rd: + $180", [usd("180.00"), usd("1800.00"), usd("180.00")]),
    ]
    rows = []
    for label, prices in cases:
        m, med = mean(prices), median(prices)
        n = len(prices)
        flagged = [money(p, "USD") for p in prices if is_marked_up(p, med, n)]
        # Same check with the count rule switched off, to see what the rule hides.
        no_rule = [money(p, "USD") for p in prices if p >= med * (1 + MARKUP_THRESHOLD)]
        rows.append(
            [
                label,
                str(n),
                money(m, "USD"),
                money(med, "USD"),
                ", ".join(flagged) or "none",
                ", ".join(no_rule) or "none",
            ]
        )
    table(
        ["Reports", "N", "Mean", "Median", "Flagged (real rule)", "Flagged if no 3-min rule"],
        rows,
        right={1, 2, 3},
    )
    print("  With 2 reports the median is the average of both, so median == mean.")


def show_price_change(ps: PriceSet) -> None:
    """Part 4: median over all reports vs. only the last 10, as new reports arrive."""
    heading("4. PRICE CHANGE: all reports vs. last 10")
    ordered = most_recent(ps.reports, None)
    rows = []
    for k in range(MIN_REPORTS_FOR_FLAG, len(ordered) + 1):
        so_far = ordered[:k]
        all_p = [r.price for r in so_far]
        last_p = [r.price for r in most_recent(so_far)]
        rows.append(
            [
                str(k),
                so_far[-1].seen.isoformat(),
                money(so_far[-1].price, ps.unit),
                money(median(all_p), ps.unit),
                money(median(last_p), ps.unit),
                money(mean(all_p), ps.unit),
                money(mean(last_p), ps.unit),
            ]
        )
    table(
        ["After #", "Seen", "New report", "Median all", "Median last10", "Mean all", "Mean last10"],
        rows,
        right={0, 2, 3, 4, 5, 6},
    )
    all_med = median([r.price for r in ordered])
    last_med = median([r.price for r in most_recent(ordered)])
    new_price = Decimal(4800)
    print()
    print(f"  A new {money(new_price, ps.unit)} report checked against each typical price:")
    table(
        ["Typical price from", "Typical", "New price is", "Flagged at 25%?"],
        [
            [
                "All 15 reports",
                money(all_med, ps.unit),
                pct(pct_over(new_price, all_med)),
                "yes" if is_marked_up(new_price, all_med, len(ordered)) else "no",
            ],
            [
                "Last 10 reports",
                money(last_med, ps.unit),
                pct(pct_over(new_price, last_med)),
                "yes" if is_marked_up(new_price, last_med, len(ordered)) else "no",
            ],
        ],
        right={1, 2},
    )


def main() -> None:
    heading("1 + 2. MEAN vs. MEDIAN, AND WHICH REPORTS GET FLAGGED (>= 25% over)")
    summary = []
    for ps in SETS + [PRICE_CHANGE]:
        m, med, n_mean, n_med = show_set(ps)
        summary.append(
            [
                ps.name,
                str(len(ps.reports)),
                money(m, ps.unit),
                money(med, ps.unit),
                str(n_mean),
                str(n_med),
            ]
        )

    show_two_reports()
    show_price_change(PRICE_CHANGE)

    heading("SUMMARY")
    table(
        ["Set", "N", "Mean", "Median", "Flags(mean)", "Flags(median)"],
        summary,
        right={1, 2, 3, 4, 5},
    )
    print()


if __name__ == "__main__":
    main()
