# PRD: ShelfCheck

A price comparison and collection tracker for anime figure collectors in the US.

Sources: `docs/proposal.md` (approved, main idea unchanged), `docs/decisions.md`, `docs/research.md`, and the Decision section of `prototypes/README.md`.

## Problem Statement

I'm a US collector of anime figures (scale figures, prize figures, and Ichiban Kuji). When I want a figure, I can't easily tell whether a price is fair or marked up, or what it will really cost me.

- US retail (GameStop, Barnes & Noble, FYE, and similar) often looks much more expensive than what Japanese stores and proxies show.
- Buying from Japan (Suruga-ya, AmiAmi, Doorzo) comes with shipping, proxy fees, payment fees, and rising US import fees. Most of these don't show up until checkout.
- Because the real Japan total is hidden, I can't tell which route is cheaper, and sometimes US retail actually wins because figures vary so much in rarity and availability.
- I also have no single place to log orders, follow preorders through shipping and customs, and keep a record of the figures I own.

## Solution

ShelfCheck is a local Django web app with three jobs:

1. **Know the fair price.** Collectors report the US prices they see. ShelfCheck shows each figure's typical price (the median of recent reports) and flags listings that are marked up.
2. **Know the true Japan cost.** A compare page takes a yen price and a Japanese store, and shows an itemized breakdown (exchange rate, proxy fee, shipping, import fee) using a live yen-to-USD rate. The US price and the Japan total are shown side by side, and the cheaper one is obvious.
3. **Track purchases and the collection.** Collectors log orders and preorders, move them forward from ordered to delivered, compare estimated vs. actual cost, and get the figure added to their collection automatically on delivery. Stores that keep charging more than expected get a warning.

The admin keeps a shared catalog (series, manufacturers, characters, figures, stores, import rates) up to date through the Django admin.

### Users

| User | Who they are | What they can do |
|---|---|---|
| **Visitor** | Anyone without an account | Browse, search, filter, sort and page the catalog; view figure details, typical prices and price reports; use the compare page |
| **Collector** | A registered, logged-in user | Everything a visitor can do, plus report prices, log purchases, track orders, and manage their own collection |
| **Admin** | The site owner (Django staff/superuser) | Manage the whole catalog, store fees, import rates and exchange rates; archive entries; remove bad price reports |

### Main workflows

1. **Admin manages the catalog.** Adds or edits series, manufacturers, characters, figures (type, release date, photo), and stores; sets each Japan store's fees and default shipping; sets the current import rate with its effective date; archives outdated entries. *Result:* collectors work from an accurate shared catalog with reliable fee info.
2. **Collector browses the catalog.** Searches by name, filters by series, figure type, or manufacturer, sorts by name, release date, or typical price, and pages through results. *Result:* they find the exact figure and open its detail page with its typical price and price reports.
3. **Collector reports a price.** Picks a figure, picks the US store, enters the listed price and the date seen, and submits. *Result:* the typical price updates automatically and any listing far above it is flagged as marked up.
4. **Collector compares costs.** Opens a figure's compare page, enters a yen price, picks a Japanese store (which fills in its fee and shipping defaults), optionally overrides shipping, and sees the itemized Japan total next to the US price. *Result:* they see the true cost of each route and which is cheaper before buying.
5. **Collector logs a purchase.** Records an order or preorder from a store (optionally prefilled from a compare estimate), enters estimated and later actual cost, and moves the status forward from ordered → shipped → in customs (optional) → delivered. They can also add figures they already own straight to their collection. *Result:* delivered figures land in their collection automatically, and ShelfCheck shows whether the store charged more than expected.

## User Stories

### Browsing (visitor and collector)

1. As a visitor, I want to browse the figure catalog without an account, so that I can check prices before deciding to sign up.
2. As a visitor, I want to search figures by name, so that I can find a specific figure quickly.
3. As a visitor, I want to filter figures by series, figure type, or manufacturer, so that I can narrow a long list down to what I collect.
4. As a visitor, I want to sort figures by name, release date, or typical price, so that I can scan the catalog in the order that matters to me.
5. As a visitor, I want figures with no price reports to sort last no matter the sort direction, so that unpriced figures don't clutter the top of a price sort.
6. As a visitor, I want the catalog to be paginated, so that pages load quickly and stay readable.
7. As a visitor, I want each figure shown as a card with its photo, name, series, and typical price, so that I can tell similar figures and versions apart at a glance.
8. As a visitor, I want a figure's detail page to show its type, manufacturer, characters, release date, photo, typical price with "based on N reports", and its price reports, so that I know how reliable the typical price is.
9. As a visitor, I want marked-up reports to be clearly flagged on the detail page, so that I know which listings to avoid.
10. As a visitor, I want archived figures and stores hidden from browsing, so that I only see current catalog entries.

### Comparing costs (visitor and collector)

11. As a visitor, I want to enter a yen price and pick a Japanese store on a figure's compare page, so that I can see what buying from Japan would really cost.
12. As a visitor, I want picking a store to fill in that store's proxy fee and default shipping, so that I don't have to look up fees myself.
13. As a visitor, I want to override the shipping amount, so that I can use a real shipping quote when I have one.
14. As a visitor, I want the breakdown to update as I type or change the store, without reloading the page, so that I can compare stores quickly.
15. As a visitor, I want to see every line of the Japan cost (figure in USD, proxy fee, shipping, import fee, total), so that no fee surprises me at checkout.
16. As a visitor, I want to see the exchange rate and the date it is from, so that I know how current the estimate is.
17. As a visitor, I want a clear warning when the app is using an older saved rate because the live rate is unavailable, so that I know the estimate might be off.
18. As a visitor, I want a clear message on the Japan side when no exchange rate is available at all, so that I'm not shown a wrong number, while the rest of the app keeps working.
19. As a visitor, I want the US price and the Japan total side by side with the cheaper one highlighted and the difference shown, so that I can decide in one glance.
20. As a visitor, I want to see a store's fee warning on the compare page, so that I know to expect extra charges from that store.
21. As a collector, I want a "Log purchase from this estimate" button on the compare page, so that the purchase form is prefilled with the yen price, store, and estimated cost.

### Reporting prices (collector)

22. As a collector, I want to log in, log out, and register an account, so that my reports, purchases, and collection are tied to me.
23. As a collector, I want to report a price for a figure at a US store with the price and the date I saw it, so that the community's typical price stays current.
24. As a collector, I want the report form to only list US stores, so that I can't accidentally enter a yen price as a US report.
25. As a collector, I want the form to reject prices of $0 or less and dates in the future, so that obvious mistakes don't get saved.
26. As a collector, I want to edit or delete my own price reports, so that I can fix my own typos.
27. As a collector, I want the typical price to update immediately after I add, edit, or delete a report, so that what I see is always current.

### Purchases (collector)

28. As a collector, I want to log a purchase of a figure from a store with order date, estimated cost, and whether it's a preorder, so that I can track what I've bought.
29. As a collector, I want to enter the actual cost later, so that I can see whether the store charged more than estimated.
30. As a collector, I want each purchase to show whether it came in over the estimate, so that I learn which stores to trust.
31. As a collector, I want to move an order forward from ordered to shipped, then through in customs if it goes through customs, to delivered, so that I can follow it until it arrives.
32. As a collector, I want to mark a shipped order as delivered without going through in customs, and I want ShelfCheck to stop me from moving an order backward or into any other invalid status, so that US orders can be completed and my order history stays accurate.
33. As a collector, I want to cancel an order before it ships, and be blocked from cancelling after it ships, so that cancellations match reality.
34. As a collector, I want to be blocked from marking a preorder as shipped before the figure's release date, so that I don't record impossible events.
35. As a collector, I want the exchange rate and import rate saved on my Japan-store purchase when I record it, so that later rate changes never change my past orders.
36. As a collector, I want to see a list of my purchases with their status, so that I know what's still on the way.
37. As a collector, I want to edit and delete my own purchases, so that I can correct mistakes.

### Collection (collector)

38. As a collector, I want a delivered order to be added to my collection automatically, so that I don't have to enter it twice.
39. As a collector, I want to add figures I already own directly to my collection, so that my collection is complete even for things bought before ShelfCheck.
40. As a collector, I want to upload a photo of my own copy of a figure, so that I can tell my versions apart.
41. As a collector, I want to view, edit, and remove items in my collection, so that it stays accurate.
42. As a collector, I want my collection and purchases to be private, so that other collectors can't see what I own or paid.

### Admin

43. As the admin, I want to add and edit series, manufacturers, characters, figures, and stores in the Django admin with search, filters, and list columns, so that I can manage the catalog quickly.
44. As the admin, I want to upload a photo for each figure, so that collectors can tell similar figures apart.
45. As the admin, I want to link a figure to several characters, so that group figures and shared characters are represented correctly.
46. As the admin, I want to set a store's region, and for Japan stores its flat proxy fee (yen), proxy percent, and default shipping (yen), so that the compare page uses accurate fees.
47. As the admin, I want the fee fields to be required for Japan stores, so that a Japan store can't be saved with missing fees.
48. As the admin, I want to add a new import rate with its effective date, so that tariff changes apply going forward without changing history.
49. As the admin, I want to add a manual exchange rate, so that I can get the compare page working when the API is down and nothing is saved.
50. As the admin, I want an "Archive selected" action, so that outdated entries disappear from browsing.
51. As the admin, I want deletion blocked for catalog entries that are used in collectors' records, so that existing records never break.
52. As the admin, I want to delete bad price reports (like a $1,800 typo), so that the typical price stays trustworthy.
53. As the admin, I want a command to fetch the current exchange rate, so that I can set up and demo the app easily.

## Business Rules

All thresholds live as named constants in one place (see BR18). All money and rates use `Decimal`, never float.

**BR1. Landed cost (Japan stores only).**

```
figure_usd = yen_price × rate
proxy_fee  = flat_fee_yen × rate + figure_usd × (proxy_percent ÷ 100)
shipping   = shipping_yen × rate          (store default or collector override)
import_fee = figure_usd × (import_rate_percent ÷ 100)
total      = figure_usd + proxy_fee + shipping + import_fee
```

- The import fee is charged on the **figure price in USD only**, not on the proxy fee or shipping.
- The proxy fee has a flat part plus a percent part. Either may be 0; both are 0 for direct stores like AmiAmi.
- The flat fee and shipping are entered in yen and converted with the same exchange rate as the figure.
- The breakdown returns every line item, not just the total.
- Percents (proxy percent and import rate) are entered and stored as normal percents, so 12.5 means 12.5%. The math divides by 100.

**BR2. Store region and fees.** Every store has a region, US or Japan. US prices are already in USD. The flat fee, proxy percent, and default shipping fields apply only to Japan stores and are required for them. Fees can't be negative.

**BR3. Typical price = median of the last 10.** A figure's typical price is the **median of its 10 most recent US price reports by date seen**. With fewer than 10 reports, all of them are used. With an even count, the median is the average of the two middle values. (Confirmed by the prototype: the mean jumped from $198 to $465 on one $1,800 typo, while the median only moved to $202.50; the last-10 window caught up to a real price change after 6 new reports while all-reports was still stuck after 7.)

**BR4. Typical price storage and display.**
- Stored on the figure so sorting stays fast. Recalculated whenever a price report is added, edited, or deleted (via save/delete signals, so the admin's bulk delete also triggers it).
- Shown from the first report, always with "based on N reports".
- A figure with no reports has no typical price and sorts last in both sort directions.

**BR5. Price reports are US-only.** Reports are in USD, and the report form only offers stores with region US.

**BR6. Markup flag.** A report is flagged as marked up when its price is **≥ 25% above the figure's typical price**, but **only once the figure has ≥ 3 US reports in total** (all reports, not just the last 10). It's calculated live against the current typical price (not stored), and the report being checked counts in the median. Prices far *below* typical are not flagged.

**BR7. Order status only moves forward.** Ordered → Shipped → In customs → Delivered, where **In customs is optional**: an order can go from Shipped straight to Delivered (for example, a figure from a US store never goes through US customs). The allowed moves are:

| From | Allowed next status |
|---|---|
| Ordered | Shipped, Cancelled (BR8) |
| Shipped | In customs, Delivered |
| In customs | Delivered |
| Delivered | none (final) |
| Cancelled | none (final) |

Any move backward, or any move not in this table (such as Ordered straight to Delivered), is rejected with a validation error.

**BR8. Cancellation.** An order can be cancelled only while it is still Ordered (before it ships). Cancelled is a final status.

**BR9. Preorder rule.** A purchase marked as a preorder can't move to Shipped before the figure's release date.

**BR10. Collection on delivery.** When an order reaches Delivered, a collection item is created for that collector and figure, linked to the purchase. Orders that aren't delivered are never in the collection. Collectors can also add figures they already own directly, with no purchase.

**BR11. Locked rates (Japan stores only).** When a purchase from a **Japan store** is recorded, the current exchange rate and import rate are **copied into the purchase's own fields** (not linked), so later rate changes never change past orders. Purchases from **US stores** leave both fields empty, since they are already in USD and have no import fee.

**BR12. Over-estimate check.** A purchase is over its estimate when `actual > estimate × 1.10` (strictly greater, so exactly 10% over does not count).

**BR13. Store fee warning.** Calculated live from the store's **last 10 purchases that have an actual cost**, ordered by order date, across all collectors. The store is flagged when **≥ 3** of those are over estimate (BR12). Only the store's flag is shown; collectors never see each other's purchases.

**BR14. Archive rule.** Catalog entries (series, manufacturers, characters, figures, stores) that are used in collectors' records can be archived but **not deleted**. Archived entries are hidden from browsing and from choices on new forms, but existing records that use them still display correctly.

**BR15. Exchange rate freshness and fallback.**
- The newest saved exchange rate is the current rate. If it's older than 24 hours, the app fetches a new one when needed, with a short (about 5 second) timeout.
- If the fetch fails, the app uses the last saved rate and shows "Using last saved rate. Live rate unavailable."
- If the fetch fails and no rate is saved, the Japan side of the compare page shows a clear message, the "Log purchase from this estimate" link is hidden, and the rest of the app keeps working. The admin can add a manual rate to recover.
- The breakdown always shows the rate and its date, e.g. "Rate: 1 ¥ = $0.0062093 as of Dec 4, 2026".

**BR16. Current import rate.** Import rates are stored with an effective date. The current rate is the one with the latest effective date on or before today. Default seed: **12.5%, effective 2026-07-24** (research §4).

**BR17. Compare page saves nothing.** The compare page only calculates, so logged-out visitors can use it. Saving happens only when a logged-in collector submits the purchase form.

**BR18. Constants.**

| Constant | Value |
|---|---|
| `MARKUP_THRESHOLD` | 0.25 |
| `MIN_REPORTS_FOR_FLAG` | 3 |
| `TYPICAL_PRICE_WINDOW` | 10 |
| `FEE_WARNING_THRESHOLD` | 0.10 |
| `FEE_WARNING_MIN_COUNT` | 3 |
| `FEE_WARNING_WINDOW` | 10 |
| Exchange rate max age | 24 hours |

**BR19. Validated data entry** (enforced in model validation or shared ModelForms, so the admin and collector forms follow the same rules):
- Required fields can't be blank.
- Prices must be greater than $0 (and yen prices greater than ¥0).
- Fees, shipping, and rates can't be negative.
- Percents (proxy percent and import rate) must be from 0 to 100, so a value typed as a fraction or a typo like 150 can't save.
- Price report dates can't be in the future.
- Uploaded photos must be valid image files.
- Japan stores must have their fee and shipping fields filled in.

## Access Rules

| Action | Visitor | Collector | Admin |
|---|---|---|---|
| Browse, search, filter, sort catalog | ✅ | ✅ | ✅ |
| View figure details and price reports | ✅ | ✅ | ✅ |
| Use the compare page | ✅ | ✅ | ✅ |
| Register, log in, log out | ✅ (register/log in) | ✅ | ✅ |
| Report a price | ❌ → redirected to log in | ✅ | ✅ |
| Edit / delete a price report | ❌ | Own reports only | Any report |
| "Log purchase from this estimate" | Hidden | ✅ | ✅ |
| Log, view, edit, delete purchases | ❌ | Own only | Via Django admin |
| Add, view, edit, remove collection items | ❌ | Own only | Via Django admin |
| Manage catalog, stores, fees, import rates, exchange rates | ❌ | ❌ | ✅ (Django admin) |
| Archive catalog entries | ❌ | ❌ | ✅ |

- Visitors who try a login-only page are redirected to the login page and returned afterward.
- A collector who requests another collector's purchase or collection item gets a 404 (no hint that it exists).
- The Django admin is limited to staff users.

## Implementation Decisions

### Apps

| App | Owns |
|---|---|
| `accounts` | Sign-up view and templates; Django's built-in login and logout |
| `catalog` | Series, Manufacturer, Character, Figure, Store, ImportRate; catalog list and detail pages |
| `pricing` | PriceReport, ExchangeRate; landed cost, typical price, markup logic; the compare page with HTMX |
| `collection` | Purchase, CollectionItem; status rules, over-estimate check, store fee warning |

Imports go one way: `pricing` → `catalog`, and `collection` → `catalog` + `pricing`. `catalog` never imports from the others.

### Where logic lives

- **Pure calculations** are plain functions in each app's services module so they can be tested without the database: landed cost (returns an itemized breakdown), median, markup check, typical price recalculation, current exchange rate (fetch, 24-hour check, fallback), store fee warning, over-estimate check.
- **State rules** are model methods that raise `ValidationError` when broken: advancing a purchase's status (forward-only with In customs optional per BR7, preorder rule, creates the collection item on delivery) and cancelling (only before shipping). The markup flag is a property on the price report that calls the service function.
- **Rule of thumb for new rules:** if it changes or protects a model's state, it's a model method; if it's a calculation, it's a service function.

### Data models

**Catalog**

| Model | Key fields | Relationships |
|---|---|---|
| Series | name, archived flag | One series → many figures |
| Manufacturer | name, archived flag | One manufacturer → many figures |
| Character | name, archived flag | Many-to-many with Figure |
| Figure | name, figure type (Scale / Prize / Ichiban Kuji), release date, photo, typical price (nullable decimal), archived flag | FK to Series; FK to Manufacturer; M2M to Character; one figure → many price reports, purchases, collection items |
| Store | name, region (US / Japan), flat fee (yen), proxy percent (0–100, e.g. 5 = 5%), default shipping (yen), archived flag | One store → many price reports and many purchases |
| ImportRate | rate percent (0–100, e.g. 12.5 = 12.5%), effective date, note | Standalone; newest effective date ≤ today is current |

**Pricing**

| Model | Key fields | Relationships |
|---|---|---|
| PriceReport | price (USD), date seen, created at | FK to Figure; FK to Store (US only); FK to User (reporter) |
| ExchangeRate | rate (JPY → USD, `max_digits=12, decimal_places=8`), rate date (from the API), fetched at, source (api / manual) | Standalone; one row per fetch; newest row is current |

**Collection**

| Model | Key fields | Relationships |
|---|---|---|
| Purchase | order date, is preorder, status (Ordered / Shipped / In customs / Delivered / Cancelled), yen price (Japan stores only), estimated cost, actual cost (nullable), locked exchange rate and locked import rate (both filled for Japan stores, empty for US stores) | FK to User (collector); FK to Figure; FK to Store |
| CollectionItem | date added, photo (optional), notes | FK to User (collector); FK to Figure; optional one-to-one to Purchase (empty for figures added directly) |

**Relationship summary**
- One-to-many: Series → Figure, Manufacturer → Figure, Figure → PriceReport, Store → PriceReport, Store → Purchase, Figure → Purchase, User → PriceReport, User → Purchase, User → CollectionItem, Figure → CollectionItem.
- Many-to-many: Figure ↔ Character (one figure can feature several characters; one character appears in many figures).
- One-to-one (optional): Purchase → CollectionItem.
- Catalog foreign keys from collector records use protect-on-delete, which backs up the archive rule (BR14).

### Catalog management

- All admin work happens in a **customized Django admin**: list columns, list filters, search fields, an "Archive selected" action, delete blocked for entries used in collectors' records, and store fee fields shown and required only for Japan stores.
- Custom Tailwind/DaisyUI pages are only for visitors and collectors.

### Catalog pages

- The list view uses query parameters for search (name contains), filters (series, type, manufacturer), sort (name, release date, typical price; ascending or descending), and page number. Filters and sort survive pagination.
- Typical price sorting puts empty values last in both directions.

### Pricing and compare page

- Compare is a GET form on each figure: yen price, Japanese store, optional shipping override. Choosing a store fills in its fee and shipping defaults.
- The US side uses the figure's typical price. If there are no US reports, it says so and no "cheaper" verdict is shown.
- "Log purchase from this estimate" links to the purchase form prefilled with figure, store, yen price, and estimated cost. It is hidden for visitors and when no exchange rate is available.

### Purchases and collection

- Collector pages for create, list, detail, update, and delete of purchases and collection items, all filtered to the logged-in collector.
- Status changes go through the model method, not by editing the status field freely.
- For US-store purchases the estimated cost is entered in USD, no yen price is needed, and the locked exchange and import rate fields stay empty (BR11).

## Additional Features

### 1. External API: Frankfurter exchange rate

- Pulls the live yen-to-USD rate for the cost breakdown.
- Request: `GET https://api.frankfurter.dev/v1/latest?base=JPY&symbols=USD`; the rate is at `rates.USD` and the date at `date`. v1 uses only European Central Bank rates and the docs say it stays available. Don't use the old `api.frankfurter.app` host (it redirects).
- Parse the JSON with `Decimal` so the rate never passes through a float.
- ECB updates once per working day around 16:00 CET, so on weekends the rate date can be a few days behind; the breakdown shows the rate date, not the fetch time.
- No API key needed. Saved for 24 hours (the docs encourage caching), with the fallback in BR15.
- A management command fetches the rate on demand for setup and demos.
- The fetch is a single function so tests can mock it; no test touches the network (pytest-socket blocks sockets).

### 2. File uploads: photos

- The admin uploads a photo for each figure; collectors can upload a photo of their own copy on a collection item.
- Handled with Django image fields and Pillow; non-image files are rejected.
- Photos help tell apart figures with similar names or different versions.
- Figures without a photo show a placeholder.

### 3. HTMX: live compare page

- The compare form uses `hx-get` with `hx-trigger="input changed delay:300ms, change"` and targets the breakdown area, so the breakdown and the US-vs-Japan verdict update as the collector types a yen price, changes the store, or overrides shipping, without reloading the page.
- One template with a Django 6 template partial for the breakdown; the same view returns the full page normally and only the partial for HTMX requests.
- django-htmx is added to installed apps and middleware for `request.htmx` and to serve htmx locally (no CDN).
- Without JavaScript the form still works as a normal GET submit.

## UI

- **Styling:** Tailwind CSS + DaisyUI via django-tailwind-cli with the DaisyUI plugin (works offline, no CDN).
- **Theme:** the DaisyUI `night` theme (dark, high-contrast, rounded corners) so it feels like a collector app rather than an admin panel, with an accent color for prices and badges. All text must keep good contrast on the dark background. Because most figure photos come from store pages with white backgrounds, photos sit on a light rounded panel inside each card. Avoid plain gray tables as the main way to show data.
- **Navbar and footer:** a small icon next to the ShelfCheck logo text, the current page highlighted in the navbar, and a simple footer with the app name.
- **Login and sign-up:** the form card sits next to a short panel with three points: "Spot marked-up prices", "See the real cost from Japan", and "Track your orders and collection".
- **Layout:** a top navbar (logo, Catalog, My Purchases, My Collection, log in/out). Compare is not in the navbar because each figure has its own compare page, reached from that figure's detail page. Content sits in a single centered column with a max width so it reads well on a laptop. No sidebars or drawers.
- **Figure cards:** the catalog and collection show figures as DaisyUI cards in a responsive grid (about 3–4 per row on a laptop). Each card shows the **photo, name, series, and typical price** ("based on N reports", or "No reports yet"). Clicking a card opens the detail page.
- **Search and filters:** a compact bar above the grid with the search box, series/type/manufacturer selects, and a sort select; pagination below the grid.
- **Detail page:** photo on the left, info and typical price on the right, with a prominent "Compare costs" button that opens the figure's compare page; price reports in a simple list with a "Marked up" badge on flagged ones.
- **Compare page:** the inputs on top, then **two cards side by side: "US price" and "Japan total"**. The cheaper card gets a success color border and a "Cheaper by $X" badge; the other is visually muted. The Japan card lists every line of the breakdown plus the rate and its date, and shows the fallback warning or the store fee warning as DaisyUI alerts when they apply.
- **Purchases:** status shown as colored badges (Ordered, Shipped, In customs, Delivered, Cancelled) and an "Over estimate" badge where BR12 applies.
- **Forms and messages:** DaisyUI form inputs with inline validation errors; success and error messages as toasts or alerts.

## Testing

- Business rules are built with TDD using pytest and pytest-django, each with its own tests (landed cost, median and window, markup flag with the 3-report minimum, forward-only status including Shipped → Delivered skipping In customs, cancel rule, preorder rule, collection on delivery, locked rates, over-estimate and store fee warning, archive/delete protection, exchange rate fallback).
- Automated tests for the main workflows and every access rule (visitor redirects, collectors can't reach each other's records, only staff reach the admin).
- Prototype data from research is reused in fixtures: Frieren 1/7 at $180 and $224.99 (real), $1,800 and $18 (fabricated typos, labeled as such), and the POP UP PARADE ¥3,900 → ¥4,800 change.
- Ruff for linting and formatting; manual browser checks after each phase.

## Out of Scope

- Buying figures through ShelfCheck. It is not a store or marketplace.
- Automatic price scraping from Suruga-ya, AmiAmi, Doorzo, or US retailers. All prices are entered by hand.
- A DRF / REST API.
- Online deployment. ShelfCheck runs locally.
- Real tariff codes or per-product customs rules. Import fees use one admin-set percentage with an effective date.
- Carrier brokerage, DDP processing (Zonos/SafePackage), or payment fees as separate line items.
- Flagging prices far below the typical price.
- Japan price reports or a stored Japan typical price. The compare page calculates only.
- Collectors seeing each other's purchases or collections, and any social features.
- Other collectible types (plushies, cards, manga) and non-US collectors or currencies other than JPY and USD.
- Custom admin pages outside the Django admin.

## Further Notes

- **Seed defaults from research:** import rate 12.5% effective 2026-07-24 (may rise in 2027, which the admin handles with a new row); Japan default shipping ¥6,000 (EMS for a ~1.25 kg boxed figure); Doorzo ¥300 flat fee and 0% proxy percent; AmiAmi 0 proxy fee (direct store).
- **Still to verify by hand:** Doorzo, Suruga-ya, and AmiAmi fee and shipping numbers were blocked or only seen in search excerpts; check them in a browser before seeding.
- **Prize figures and Ichiban Kuji** have no official Japan figure price; their yen price on the compare page is a reseller price (e.g. Suruga-ya), not the ¥800-per-draw Kuji price.
- **25% is close to a real gap:** Crunchyroll's $224.99 is 24.99% over Sideshow's $180. Keeping 25% was a deliberate choice (prototype Decision section).
- **Rubric check (settled):** the Django admin is fine for catalog management, because the collector pages already have full create, view, update, and delete through ShelfCheck's own forms for price reports, purchases, and the collection.
- The example rate in `docs/decisions.md` ($0.00667) is stale; the ECB rate on 2026-12-04 was $0.0062093.

## Scope Changes

Log changes to this PRD as the build goes. Include the date, what changed, and why.

| Date | Change | Reason |
|---|---|---|
| 2026-12-05 | BR7: In customs is now optional; an order can go from Shipped straight to Delivered. User stories 31–32 updated. | US-store orders never go through US customs, so under the old rule they could never reach Delivered. |
| 2026-12-05 | Removed Compare from the navbar; the detail page has a "Compare costs" button instead. | The compare page belongs to each figure, so there is no standalone compare page to link to. |
| 2026-12-05 | Proxy percent and import rate are now typed and stored as normal percents (12.5 = 12.5%) and limited to 0–100; the math divides by 100. A migration converts existing rows. BR1, BR19, and the data models updated. | Phase 1 browser check: the fields were labeled "percent" and the list showed 12.50%, but they took fractions, so typing 12.5 saved with no error as 1250%. That would have made every Japan estimate far too high without anyone noticing. |
| 2026-12-05 | Theme changed from `cupcake` to `night`, with photos on a light rounded panel inside cards. Added a navbar icon, active-page highlight, footer, and a feature panel on login and sign-up. | Phase 1 browser check: cupcake felt too bright, and the username on the home page and the red login error alert were hard to read. |
| 2026-12-05 | A Japan-store purchase with no estimated cost gets one calculated with the BR1 landed cost formula (yen price, the store's fees and default shipping, and the purchase's locked rates). US-store purchases still need the estimate typed in. | Phase 5 browser check: logging a Japan purchase directly meant typing a USD estimate even though the yen price and everything needed to work it out were already there. |
| 2026-12-05 | Added "Suggest a figure". Logged-in collectors can suggest a figure (name, series, type, manufacturer, release date, characters, optional photo). A suggestion is stored separately from the catalog as Pending and isn't a figure, so it can't appear in the catalog, search, compare, price reports, purchases, or the collection. The admin can fix it, then approve it (which creates the catalog figure, reusing existing series, manufacturers, and characters by name) or reject it, with a Pending filter. Only pending suggestions can be approved or rejected. Collectors see only their own suggestions and their status. "Suggest a figure" links are on the catalog (including an empty search) and on the purchase and collection forms. | Phase 6 browser check: a collector whose figure isn't in the catalog couldn't compare it, report a price, buy it, or add it to their collection, because only the admin could add figures. |
