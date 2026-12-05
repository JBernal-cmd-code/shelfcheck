# ShelfCheck Design Decisions

These decisions fill in the details that `docs/proposal.md` left open. They don't change the approved proposal.

## 1. Landed cost

Formula (Japan stores only):

```
figure_usd = yen_price × rate
proxy_fee  = flat_fee_yen × rate + figure_usd × proxy_percent
shipping   = shipping_yen × rate      (store default or collector override)
import_fee = figure_usd × import_rate
total      = figure_usd + proxy_fee + shipping + import_fee
```

- **Import fee** is a percentage of the **figure price in USD only**. Proxy fee and shipping are not included in what the rate is charged on.
- **Proxy fee** has a **flat part plus a percent part**. Either can be 0, and both are 0 for direct stores like AmiAmi.
- **The flat fee and shipping are entered in yen** and converted with the same exchange rate as the figure.
- **Store has a `region` field (US / Japan).** The fee and shipping fields only apply to Japan stores, and the form requires them for Japan stores. US retail prices are already in USD.
- **Each Japan store has a default shipping amount in yen.** The compare form fills it in and the collector can override it (HTMX recalculates).

## 2. Typical price

- **Median** of a figure's **10 most recent US reports by date seen**. A figure with fewer than 10 reports uses all of them. If there's an even number of reports, the median is the average of the two middle values.
  - *Tentative:* to be confirmed with a mean vs. median prototype on researched, realistic price data. Include at least one set with a typo-style outlier and one set where the price changes over time.
- **Saved as `Figure.typical_price`** so sorting stays fast. It's recalculated whenever a price report is added, edited, or deleted, using `post_save` / `post_delete` signals on PriceReport. Don't override `PriceReport.delete()`, because the admin's bulk delete skips it.
- **Shown from the first report** with "based on N reports."
- Figures with no reports have `typical_price = NULL` and **sort last** in both directions (`F("typical_price").asc(nulls_last=True)`).

## 3. Price reports

- **US stores only, in USD.** The report form only lists stores with `region = US`.
- **The compare page saves nothing.** It only calculates, so logged-out visitors can use it too.
- A logged-in collector can click **"Log purchase from this estimate"** to fill the purchase form with the yen price, store, and calculated estimated cost.
- On the compare page, "selecting a Japanese store" means choosing the store (which fills in its fee and shipping defaults), not choosing a saved yen price.

## 4. Managing the catalog

- **Customized Django admin** for all catalog management:
  - `list_display`, `list_filter`, and `search_fields`
  - an **"Archive selected"** action
  - delete blocked for records that are used in collectors' records
  - fee fields shown and required only for Japan stores
- **Validation lives in model `clean()` or shared ModelForms**, so the admin and collector forms enforce the same rules (prices > $0, no negative fees, Japan stores must have fees, and so on).
- Custom Tailwind/DaisyUI pages are only for collectors.
- Check the rubric to confirm that admin-only CRUD through the Django admin is acceptable. The collector pages already have their own create, view, update, and delete forms.

## 5. Exchange rate

- **Fetched when needed if the saved rate is older than 24 hours**, with a short timeout (about 5 seconds). The fetch lives in one function so tests can mock it.
- **`manage.py fetch_rate`** command for setup and demos.
- **`ExchangeRate` model, one row per fetch:** `rate`, `rate_date` (from the API), `fetched_at`, and `source` (`api` / `manual`). The newest row is the current rate.
- **Purchases copy** the exchange rate and import rate into their own fields (no ForeignKey), so past orders never change.
- **All money and rates use `DecimalField`**, never `FloatField`.
- **If the API is down and there's no saved rate:** the Japan side of the compare page shows a clear message, the "Log purchase from this estimate" link is hidden, and the rest of the app keeps working. The admin can add a manual `ExchangeRate` row to get things working again.
- **The breakdown always shows the rate and its date** (for example, "Rate: 1 ¥ = $0.00667 as of Dec 4, 2026"), plus a warning when the app falls back to an older rate ("Using last saved rate. Live rate unavailable.").
- *To check during research:* Frankfurter's JPY → USD request format and how often it updates (it's expected to be once per working day, from European Central Bank data).

## 6. Thresholds

### Markup flag
- Flagged when a report is **≥ 25% above the typical price**, only once the figure has **≥ 3 US reports in total** (all reports, not just the last 10).
- **Calculated live** against the current typical price (a property, not a stored field). The report being checked counts in the median.

### Store fee warning
- **Calculated live** from the store's **last 10 purchases that have an actual cost entered**, ordered by order date, across all collectors.
- Flagged when **≥ 3** of those have `actual > estimate × 1.10` (strictly greater, so exactly 10% over doesn't count).
- Only the store's flag is shown. Collectors never see each other's purchases.

### Constants (defined in one place)
- `MARKUP_THRESHOLD = Decimal("0.25")`
- `MIN_REPORTS_FOR_FLAG = 3`
- `FEE_WARNING_THRESHOLD = Decimal("0.10")`
- `FEE_WARNING_MIN_COUNT = 3`
- `FEE_WARNING_WINDOW = 10`

The 25% threshold will be checked with the prototype data. Any change will be written down along with the reason.

## 7. App layout

### Apps

| App | Contents |
|---|---|
| `accounts` | Sign-up view and templates (Django's built-in login and logout) |
| `catalog` | Series, Manufacturer, Character, Figure, Store (region + fees), ImportRate (rate + effective date) |
| `pricing` | PriceReport, ExchangeRate, landed cost, typical price and markup logic, compare page with HTMX |
| `collection` | Purchase (statuses, locked rates, estimated and actual cost), CollectionItem, store fee warning |

**Imports go one way:** `pricing` → `catalog`, and `collection` → `catalog` + `pricing`. `catalog` never imports from the others.

### Where the logic goes
- **Pure calculations go in each app's `services.py`** as plain functions, so they can be tested without the database:
  - `pricing/services.py`: `landed_cost(...)` (returns an itemized breakdown), `median_price(prices)`, `is_marked_up(price, typical, report_count)`, `recalculate_typical_price(figure)`, `get_current_rate()` (handles the fetch, the 24-hour check, and the fallback)
  - `collection/services.py`: `store_has_fee_warning(store)`, `is_over_estimate(actual, estimate)`
- **State rules go in model methods**, which raise `ValidationError` when a rule is broken:
  - `Purchase.advance_status(new_status)` enforces forward-only statuses and the preorder release date rule, and creates the CollectionItem when the order is delivered
  - `Purchase.cancel()` only works before the order ships
  - `PriceReport.is_marked_up` is a property that calls the service function
- **How to decide for a new rule:** if it changes or protects a model's state, it's a model method. If it's a calculation, it's a service function.

## Next steps

1. `/research` Frankfurter (JPY → USD request format, update schedule) and realistic figure prices.
2. Build the mean vs. median prototype and confirm Decision 2 and the 25% threshold.
3. `/to-prd`, then `/prd-to-plan` to break the work into phases.
