# Prototype: typical price (mean vs. median)

Checks `docs/decisions.md` §2 (typical price = median of the 10 most recent US reports) and §6 (markup flag at ≥ 25% over typical, only once a figure has ≥ 3 reports) before building them in Django.

```
uv run python prototypes/typical_price.py
```

Plain Python, no Django. The functions `mean`, `median`, `most_recent` and `is_marked_up` are written the way they'd go into `pricing/services.py`, and they use `Decimal` like the real app will.

## Data

Prices come from `docs/research.md` Appendix B:

| Set | Prices | Notes |
|---|---|---|
| A. Frieren 1/7, real | $180 (Sideshow, verified) ×3, $224.99 (Crunchyroll, unverified) ×2 | Baseline |
| B. A + extra-zero typo | A + **$1,800** | Fabricated |
| C. A + dropped-zero typo | A + **$18** | Fabricated |
| D. POP UP PARADE price change | ¥3,900 ×8, then ¥4,800 ×7 | Verified line prices |

Appendix B only has one or two real prices per figure, so I made up **how many times each price was reported and the dates**. Set D is in yen because Appendix B has no US price for POP UP PARADE. The flag is a ratio, so yen works the same as dollars here.

## What it showed

### 1. Mean vs. median

| Set | N | Mean | Median |
|---|---|---|---|
| A. real prices | 5 | $198.00 | $180.00 |
| B. + $1,800 typo | 6 | **$465.00** | $202.50 |
| C. + $18 typo | 6 | $168.00 | $180.00 |
| D. price change (last 10) | 15 | ¥4,530 | ¥4,800 |

- **One extra-zero typo more than doubles the mean** ($198 → $465). The median only moves from $180 to $202.50. A collector who sees "Typical price: $465" would get the wrong idea, and sorting by price would put this figure in the wrong place.
- The median stays on a price someone actually paid ($180, ¥4,800). The mean lands on prices nobody paid ($198, ¥4,530).

### 2. Markup flags at 25%

| Set | Flagged vs. mean | Flagged vs. median |
|---|---|---|
| A | none | none |
| B | $1,800 | $1,800 |
| C | **both $224.99 reports (false alarm)** | none |
| D | none | none |

- **The dropped-zero typo breaks the mean.** $18 pulls the mean down to $168, so the honest $224.99 Crunchyroll reports show up as +33.93% and get flagged. The median isn't affected, so nothing is flagged.
- Both methods catch the $1,800 typo. The flag only looks for prices that are too *high*, though, so **the $18 typo is never flagged by either one**. It stays in the data without anyone noticing. With the median it does no harm, but nothing catches it.
- **The 25% line is very close to a real price gap.** Crunchyroll's $224.99 is +24.99% over Sideshow's $180, one cent under the line ($225.00). If Crunchyroll were at $225, every one of its reports would be flagged. This is the one real US price pair we have, so 25% looks about right, but it's close.

### 3. Only 2 reports

| Reports | Mean = Median | Flagged (real rule) | Flagged if the 3-report rule were off |
|---|---|---|---|
| $180 + $224.99 | $202.50 | none | none |
| $180 + $1,800 | $990.00 | none | $1,800 |
| $180 + $18 | $99.00 | none | **$180 (the honest report)** |
| …then a 3rd $180 | median $180 (mean $720) | $1,800 | $1,800 |

- **With 2 reports the median is the same as the mean** (the average of the two middle values is the average of both values). The median doesn't protect against outliers until there are 3 reports.
- **The ≥ 3 rule is needed.** Without it, $180 + $18 would flag the *honest* $180 report as a markup.
- The rule stops wrong flags, but **the typical price is still shown** from the first report (§2). With a typo as one of two reports, the figure page would say "Typical price: $990 based on 2 reports," and the figure would sort with $990 items.
- When a third normal report comes in, the median goes back to $180 and the typo gets flagged right away.

### 4. Price change: all reports vs. last 10

As the ¥4,800 reports come in after the increase:

| After report # | New reports so far | Median, all | Median, last 10 |
|---|---|---|---|
| 9–12 | 1–4 | ¥3,900 | ¥3,900 |
| 13 | 5 | ¥3,900 | ¥4,350 (split evenly, so it averages) |
| 14–15 | 6–7 | ¥3,900 | **¥4,800** |

- **With all reports, the median is still at the old price after 7 new-price reports.** It would need 8 new reports to reach the midpoint and 9 to move all the way. Older figures with long histories would keep showing old prices longer and longer.
- **With the last 10, the median catches up after 6 new reports.** That's the main reason to use the window.
- For a figure with a long history, a ¥4,800 report checked against the all-reports median (¥3,900) is **+23.08%**, which just misses the flag. A price increase over 25% (not unusual with the 2025–2026 cost increases in research.md 2d) would **flag every honest report at the new price** until the window catches up. Using the last 10 limits how long that lasts.

## What this means for decisions.md

- **Median over mean:** the data supports it. The mean failed in sets B and C, and the median didn't fail in any set.
- **Last 10 window:** the data supports it. All-reports was clearly slower in set D.
- **25% threshold:** it works on this data, but the one real price gap (24.99%) sits right under it. Worth deciding on purpose.
- **Open questions the prototype raised (not decided here):**
  - Should the typical price be shown (and used for sorting) with only 1–2 reports, when the median can't resist a typo yet?
  - Should a price far *below* typical (like $18) be flagged too, or is that out of scope?
  - The price change case comes down to a window of 10 vs. a threshold of 25%. Is 6 reports to catch up fast enough?

## Decision

**Typical price method:** Median. The mean failed in sets B and C. One $1,800 typo pushed it from $198 to $465, and the $18 typo made it flag both honest Crunchyroll reports. The median handled both typos without flagging any real prices.

**Window (last 10 or other):** Last 10 reports. Using all reports was still stuck on ¥3,900 after 7 new reports at ¥4,800, but the last 10 caught up after 6. Six reports is fast enough for a small hobby app, and I can make the window smaller later if it feels slow.

**Markup threshold (25% or other):** Keeping 25% and the 3 report minimum. Crunchyroll at 24.99% over Sideshow shows the line is close, but $225 vs $180 is a normal difference between US stores, so not flagging it is the right call. The 2 report test also showed the 3 report minimum is needed, or the honest $180 report would get flagged next to an $18 typo.

**Showing typical price with fewer than 3 reports:** I'll still show it, but always with "based on N reports" so people know it's not reliable yet. The admin can delete a bad report like the $1,800 one, and once a third normal report comes in, the median fixes itself and the typo gets flagged.

**Below-typical outliers:** I won't flag prices far below typical. My flag is about markups, and a low price is either a typo the admin can delete or a good deal. With the median, a low typo like $18 doesn't affect the typical price anyway.

**Reason:** ShelfCheck depends on collectors typing prices in by hand, so typos will happen. The median of the last 10 reports holds up against typos in both directions and still keeps up when real prices change. It's also what I planned in my grill session, and this prototype backs it up with data.
