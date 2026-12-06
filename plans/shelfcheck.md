# Plan: ShelfCheck

> Source PRD: `prd/shelfcheck.md`

## Architectural decisions

Durable decisions that apply across all phases:

- **Apps** (from the PRD): `accounts`, `catalog`, `pricing`, `collection`. All four are created in Phase 1, so `pricing` and `collection` have no models until their phases. Imports go one way only: `pricing` → `catalog`, and `collection` → `catalog` + `pricing`. `catalog` never imports from the others.
- **URLs** (namespaced per app, integer pks, no slugs):

  | Path | Name | Phase |
  |---|---|---|
  | `/` | home page in Phase 1, then `catalog:figure_list` from Phase 2 on | 1 → 2 |
  | `/accounts/signup/`, `/accounts/login/`, `/accounts/logout/` | `accounts:signup`, `login`, `logout` | 1 |
  | `/admin/` | Django admin (staff only) | 1 |
  | `/figures/<pk>/` | `catalog:figure_detail` | 2 |
  | `/figures/<pk>/reports/new/` | `pricing:report_create` | 3 |
  | `/reports/<pk>/edit/`, `/reports/<pk>/delete/` | `pricing:report_update`, `pricing:report_delete` | 3 |
  | `/figures/<pk>/compare/` | `pricing:compare` | 4 |
  | `/purchases/`, `/purchases/new/`, `/purchases/<pk>/`, `/purchases/<pk>/edit/`, `/purchases/<pk>/delete/` | `collection:purchase_*` | 5 |
  | `/purchases/<pk>/status/`, `/purchases/<pk>/cancel/` (POST only) | `collection:purchase_advance`, `collection:purchase_cancel` | 5 |
  | `/collection/`, `/collection/new/`, `/collection/<pk>/`, `/collection/<pk>/edit/`, `/collection/<pk>/delete/` | `collection:item_*` | 6 |
  | `/suggestions/`, `/suggestions/new/` | `catalog:suggestion_list`, `catalog:suggestion_create` | 6b |
  | `/media/…` | uploaded photos, served only when `DEBUG` is on | 1 |

- **Models** (from the PRD's data model tables):
  - `catalog`: Series, Manufacturer, Character, Figure, Store, ImportRate. Figure has an FK to Series, an FK to Manufacturer, an M2M to Character, and a nullable `typical_price`.
  - `pricing`: PriceReport (FK to Figure, Store and User), ExchangeRate (`max_digits=12, decimal_places=8`, source api/manual).
  - `collection`: Purchase (FK to User, Figure and Store; locked rate fields), CollectionItem (FK to User and Figure; optional one-to-one to Purchase).
  - FKs from collector records to catalog entries use `PROTECT` (BR14). Every catalog model has an `archived` flag.
- **Money**: `Decimal` everywhere and never float, including when parsing the API JSON. Every BR18 constant lives in one constants module in the `pricing` app, which `collection` imports.
- **Dates**: `TIME_ZONE = "America/Chicago"`. "Today" means `timezone.localdate()`, so the future-date and effective-date checks follow local time.
- **Auth**: Django's built-in auth with the default User. Collector pages require login and redirect to the login page with `?next=`. Collector-owned objects are always looked up through a queryset filtered to `request.user`, so another collector's record returns a **404**. Logout is a POST form in the navbar. Only staff can use the admin.
- **Logic placement** (from the PRD): calculations are plain service functions that can be tested without the database. State rules are model methods that raise `ValidationError`. Shared ModelForms and model `clean()` enforce BR19 in both the admin and the collector forms.
- **Archived entries**: archived entries are hidden from the catalog list, search, filter dropdowns, and the choices on new forms. A figure detail URL still works for an archived figure and shows an "Archived" badge. That way, purchases and collection items that link to it never break.
- **Navbar rule**: a link or button is added only in the phase that builds its page. Catalog arrives in Phase 2, report actions in 3, Compare costs in 4, My Purchases in 5, and My Collection plus "Log purchase from this estimate" in 6.
- **Seed command**: `python manage.py seed_demo` lives in the `collection` app, because that is the only app allowed to import from all the others. It is **idempotent**: every row is looked up by a natural key (for example, store name, figure name + series, import-rate effective date, or report figure + store + reporter + date seen) using `get_or_create` / `update_or_create`. Running it twice leaves the same row counts. Each phase extends it. Research data is labeled as real or fabricated.
- **Testing**: pytest + pytest-django, with pytest-socket set to block all network access. Each phase writes the business-rule tests (TDD) and the **access-rule tests for the pages it adds**. Every phase ends with these passing: the test suite, `ruff check`, and `ruff format --check`.
- **UI**: Tailwind + DaisyUI through django-tailwind-cli, with the `night` theme (changed from `cupcake` after the Phase 1 browser check; see the PRD Scope Changes). Everything is served locally, including htmx (from django-htmx). No CDN.

---

## Phase 1: Foundation: accounts, layout, and catalog admin

**User stories**: 22, 43, 44, 45, 46, 47, 48, 50, 51

### What to build

Install the missing tooling (django-tailwind-cli with DaisyUI, and pytest-socket), configure media and static files, and create all four apps. Build a base layout with the cupcake theme. Its navbar has the logo plus Log in / Register when logged out, and the username plus a Log out button when logged in. It also shows Django messages as alerts. The logo links to a simple home page at `/`.

Add sign-up using Django's built-in login and logout. Add the catalog models with validation (BR2, BR19): Japan stores must have fees, no field can be negative, and photos must be valid images. Customize the admin for every catalog model with list columns, filters, and search; an "Archive selected" action; a Figure admin with photo upload and a character picker; and a Store admin that shows the fee fields as Japan-only. Block deleting any catalog entry that a collector's record uses. In this phase nothing references the catalog yet, so the `PROTECT` behavior is tested in later phases as those FKs appear.

Start `seed_demo` with the research defaults: the Doorzo (¥300 flat, 0%), Suruga-ya and AmiAmi (0 fee) Japan stores, each with ¥6,000 default shipping; US stores (GameStop, Barnes & Noble, FYE, Crunchyroll, Sideshow); the 12.5% import rate effective 2026-07-24; and a few series, manufacturers, characters and figures, including Frieren 1/7 and a POP UP PARADE.

### Acceptance criteria

- [ ] The cupcake theme loads from local static files with no CDN request.
- [ ] A visitor can register, gets logged in, and sees their username and a Log out button. Logging out works through POST.
- [ ] The navbar has no links to pages that don't exist yet.
- [ ] Saving a Japan store with missing fees fails validation, both in the admin and in a model `full_clean()` test. A US store saves without fees.
- [ ] Negative fees or rates are rejected, and uploading a non-image file as a photo is rejected.
- [ ] "Archive selected" sets the archived flag on the chosen entries.
- [ ] Access tests: visitors can reach the login and register pages. A logged-in non-staff user who opens `/admin/` is sent to the admin login.
- [ ] `seed_demo` run twice gives the same row counts (test).
- [ ] Tests, `ruff check` and `ruff format --check` all pass.

**Browser checks**
- Open `/` and confirm the cupcake styling, navbar, and logo.
- Register, log out, and log back in.
- Run `seed_demo` twice. In `/admin/`, confirm there are no duplicate stores or figures.
- Edit a Japan store and clear its shipping value. Confirm saving fails with an error.
- Upload a figure photo and open it from the admin.
- Archive a series with the action.

---

## Phase 2: Public catalog

**User stories**: 1, 2, 3, 4, 5, 6, 7, 8, 10

### What to build

Make `/` the catalog list. It shows a responsive grid of DaisyUI cards, each with a photo (or a placeholder), name, series, and the typical price ("No reports yet" in this phase). A compact bar holds the name search, the series/type/manufacturer selects, and the sort select (name, release date, or typical price; ascending or descending). Pagination sits below the grid, and the filters and sort carry over between pages. Typical price sorts with empty values last in both directions. Archived figures are hidden, and archived series and manufacturers are left out of the filter choices.

The figure detail page shows the photo on the left and, on the right, the type, manufacturer, characters, release date, and typical price, plus an empty price report section ("No reports yet"). Add the "Catalog" navbar link.

### Acceptance criteria

- [ ] Search, each filter, and each sort direction return the right figures (tests).
- [ ] Figures with no typical price sort last for both ascending and descending order (test with a few typical prices set directly).
- [ ] Moving to the next page keeps the search, filters, and sort in the URL.
- [ ] Archived figures don't appear in the list or search. An archived figure's detail URL still loads and shows an "Archived" badge.
- [ ] Access tests: a visitor gets a 200 for the list and the detail page.
- [ ] `seed_demo` adds enough figures to fill more than one page and stays idempotent.
- [ ] Tests, `ruff check` and `ruff format --check` all pass.

**Browser checks**
- Search "Frieren", filter by type, and sort by release date both ways.
- Page forward and confirm the filters stay applied.
- Open a card. Check the detail layout and the placeholder for a figure with no photo.
- Archive a figure in the admin, then confirm it disappears from the grid.

---

## Phase 3: Price reports, typical price, and markup flag

**User stories**: 9, 23, 24, 25, 26, 27, 52

### What to build

Add the PriceReport model with `PROTECT` FKs to Figure and Store. The detail page gets a "Report a price" button. For visitors it leads to the login page and then back to the form. The form offers only non-archived US stores, rejects prices of $0 or less, and rejects dates in the future.

The typical price is the median of the 10 most recent reports by date seen (BR3). It is stored on the figure and recalculated by save/delete signals, so edits, deletes, and the admin's bulk delete all update it (BR4). The detail page shows "based on N reports" and lists the reports, with a "Marked up" badge when a price is at least 25% above typical and the figure has 3 or more reports (BR6). Catalog cards show the same typical price text.

Collectors see Edit and Delete only on their own reports. The admin can search, filter, and delete any report. Put all BR18 constants in their one module.

Extend `seed_demo` with a demo collector account and the research reports: Frieren 1/7 at $180 and $224.99 (real), and $1,800 and $18 (labeled as fabricated).

### Acceptance criteria

- [ ] Median service tests: odd count, even count (average of the two middle values), the window of the last 10 by date seen, and fewer than 10 reports.
- [ ] Prototype regression test: the $1,800 typo moves the median to $202.50, not the mean's $465.
- [ ] Markup tests: no flag under 3 reports, a flag at exactly 25% over, no flag at 24.99% (the Crunchyroll case), and no flag for prices far below typical.
- [ ] Adding, editing, deleting, and admin bulk-deleting reports all update the stored typical price. Deleting the last report clears it.
- [ ] Sorting the catalog by typical price now works on real data.
- [ ] Deleting a store or figure that has reports is blocked (BR14).
- [ ] Access tests: a visitor who opens the report form is redirected to login with `?next=`. A collector who edits or deletes another collector's report gets a 404. A collector can edit and delete their own reports.
- [ ] `seed_demo` run twice doesn't duplicate reports.
- [ ] Tests, `ruff check` and `ruff format --check` all pass.

**Browser checks**
- As a visitor, click "Report a price". Log in and confirm you land back on the form.
- Confirm that only US stores are offered. Try $0 and tomorrow's date and see the inline errors.
- Submit a report and watch the typical price and "based on N reports" update.
- Find the $1,800 report and confirm it shows "Marked up". Delete it in the admin and confirm the typical price changes.

---

## Phase 4: Exchange rate and live compare page

**User stories**: 11, 12, 13, 14, 15, 16, 17, 18, 19, 49, 53

### What to build

Add the ExchangeRate model and its admin, where manual rates are allowed. Write a single fetch function for Frankfurter (`GET https://api.frankfurter.dev/v1/latest?base=JPY&symbols=USD`, about a 5-second timeout, JSON parsed as `Decimal`). Wrap it in a current-rate service that uses a saved rate if it is less than 24 hours old, fetches a new one otherwise, and falls back to the last saved rate with a "stale" flag when the fetch fails (BR15). Add a management command that fetches the rate on demand.

Add the landed cost service (BR1). It returns every line item, with the import fee charged on the figure's USD price only, and uses the current import rate (BR16).

The compare page at `/figures/<pk>/compare/` is a GET form with a yen price, a Japan store (non-archived only), and an optional shipping override. Choosing a store fills in its fees and shipping. The page shows two cards, US price and Japan total. The cheaper card gets a success border and a "Cheaper by $X" badge. When there are no US reports there is no verdict. The rate and its date are always shown. There is a warning alert for a stale rate, and a clear message on the Japan side when no rate exists.

HTMX (`hx-get`, `hx-trigger="input changed delay:300ms, change"`) swaps only the breakdown partial (a Django 6 template partial). The form still works as a normal GET without JavaScript. Add the "Compare costs" button to the detail page.

Extend `seed_demo` to add a manual rate (0.0062093, dated 2026-12-04) only if no rate exists, so the compare page works offline.

### Acceptance criteria

- [ ] Landed cost tests: a Doorzo example (flat fee only), an AmiAmi example (no fees), a percent-fee example, a shipping override, and import fee on the figure price only. The results are `Decimal` and every line item is present.
- [ ] Current-rate tests with the fetch mocked: a fresh saved rate (no fetch), a stale rate with a successful fetch (new row saved), a failed fetch with a saved rate (stale flag), and a failed fetch with no rate (none). No test touches the network.
- [ ] The current import rate is the latest effective date on or before today, so a future-dated row is ignored.
- [ ] A normal request returns the full page and an HTMX request returns only the partial (test with the `HX-Request` header).
- [ ] The compare page saves nothing: row counts stay the same after requests (BR17).
- [ ] Access tests: a visitor gets a 200 for the compare page. A non-staff user can't add a manual rate through the admin.
- [ ] `seed_demo` run twice adds at most one manual rate.
- [ ] Tests, `ruff check` and `ruff format --check` all pass.

**Browser checks**
- From a figure's detail page, click "Compare costs".
- Type a yen price and watch the breakdown update without a page reload. Switch between Doorzo and AmiAmi and see the fees change. Override the shipping.
- Confirm the rate line reads like "1 ¥ = $0.0062093 as of Dec 4, 2026".
- Run the fetch command, then confirm the date updates. With Wi-Fi off and the saved rate older than 24 hours (edit the fetched-at value in the admin), confirm the stale warning appears.
- Delete every rate in the admin. Confirm the Japan card shows the no-rate message and the rest of the site still works.
- Turn off JavaScript and confirm submitting the form still works.

---

## Phase 5: Purchases and order status

**User stories**: 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38

### What to build

Add the Purchase model and the CollectionItem model (the item is needed because delivery creates it). Collectors can create, list, view, edit, and delete their own purchases. The "My Purchases" navbar link appears for logged-in users.

The purchase form offers non-archived stores and figures. Yen price is required for Japan stores and isn't used for US stores. Estimated cost is in USD, and the actual cost can be added later. When a purchase from a Japan store is created, the current exchange rate and import rate are copied into its locked fields. US-store purchases leave both empty (BR11). If no exchange rate is available, a Japan-store purchase can't be saved and the form shows a clear error.

Status changes happen only through model methods (BR7–BR10). Advance follows the allowed-moves table, with In customs optional. Cancel works only from Ordered. Preorders can't ship before the figure's release date. Reaching Delivered creates a CollectionItem linked to the purchase. The status isn't an editable form field. The detail page shows buttons only for the allowed next statuses, which POST to the advance and cancel URLs, and invalid moves show an error message.

The list and detail pages show colored status badges and an "Over estimate" badge when actual is more than estimate × 1.10 (BR12). CollectionItems are managed in the admin for now. The collector pages come in Phase 6.

Extend `seed_demo` with purchases for the demo collector covering every status, including one delivered and one over estimate. Seeded status changes go through the model methods, so the delivered order gets its collection item.

### Acceptance criteria

- [ ] Status tests: every allowed move in the BR7 table succeeds, including Shipped → Delivered. Every move outside the table fails, including backward moves, Ordered → Delivered, and anything out of Delivered or Cancelled.
- [ ] Cancel tests: allowed from Ordered, rejected from Shipped and later.
- [ ] Preorder test: shipping before the release date fails, and shipping on or after it succeeds.
- [ ] Delivery creates exactly one CollectionItem for the right user, figure, and purchase.
- [ ] Locked rate tests: a Japan purchase copies both rates, and a later rate change doesn't alter it. A US purchase leaves both fields empty.
- [ ] Over-estimate tests: exactly 10% over → no badge, just above 10% → badge, and no actual cost → no badge.
- [ ] Deleting a figure or store used by a purchase is blocked (BR14).
- [ ] Access tests: visitors are redirected to login for every purchase URL. Collector B gets a 404 for collector A's purchase on detail, edit, delete, advance, and cancel. The list shows only the collector's own purchases. Advance and cancel reject GET.
- [ ] `seed_demo` run twice doesn't duplicate purchases or collection items.
- [ ] Tests, `ruff check` and `ruff format --check` all pass.

**Browser checks**
- Log a US-store order and move it Ordered → Shipped → Delivered (skipping customs). Confirm a collection item appears in the admin.
- Log a Japan-store order and confirm the locked rates show on its detail page. Change the import rate in the admin and confirm the order doesn't change.
- Try cancelling a shipped order and shipping a preorder before its release date. Confirm both show errors.
- Enter an actual cost more than 10% over the estimate and see the "Over estimate" badge.
- In a second browser, log in as another user and open the first user's purchase URL. Confirm you get a 404.

---

## Phase 6: Collection, store fee warning, and log from estimate

**User stories**: 20, 21, 39, 40, 41, 42

### What to build

Collectors can create, list, view, edit, and delete their own collection items. The list is a card grid showing the item's own photo, falling back to the figure's photo and then the placeholder. Collectors can add figures they already own directly, with no purchase. An item linked to a purchase shows that link. Add the "My Collection" navbar link.

Add the store fee warning service (BR13). It looks at the store's last 10 purchases with an actual cost, ordered by order date across all collectors, and flags the store when 3 or more are over estimate. The compare page shows this flag as an alert for the selected store. Only the flag is shown, never the purchases behind it.

Add a "Log purchase from this estimate" button to the compare breakdown. It links to the purchase form prefilled with the figure, store, yen price, and estimated cost. The button is hidden for visitors and when no exchange rate is available.

Extend `seed_demo` with a store that has enough over-estimate purchases to trigger the warning, plus a directly added collection item.

### Acceptance criteria

- [ ] Fee warning tests: 2 over estimate → no flag, 3 → flag. Purchases without an actual cost are ignored. Only the 10 most recent count. Purchases from every collector count.
- [ ] Adding a figure directly creates an item with no purchase. Uploading a non-image file is rejected.
- [ ] The log-from-estimate link carries the right query values, and the purchase form opens with them filled in (test).
- [ ] Access tests: visitors are redirected to login for every collection URL. Collector B gets a 404 for collector A's item on detail, edit, and delete. The collection list shows only the collector's own items. The log-from-estimate button is missing for visitors and when there is no rate.
- [ ] Deleting a figure used by a collection item is blocked (BR14).
- [ ] `seed_demo` run twice stays idempotent.
- [ ] Tests, `ruff check` and `ruff format --check` all pass.

**Browser checks**
- Open My Collection. Check the seeded delivered item and add a figure you already own with your own photo.
- Edit and remove an item.
- On the compare page, pick the seeded "bad" store and see the fee warning alert. Pick a different store and confirm it disappears.
- Click "Log purchase from this estimate" and confirm the form is prefilled. Log out and confirm the button is gone.

---

## Phase 6b: Suggest a figure

**User stories**: none in the original PRD. Added after the Phase 6 browser check (see the PRD Scope Changes table).

### What to build

Logged-in collectors can suggest a figure that isn't in the catalog: name, series, manufacturer, characters (comma-separated), type, release date, and an optional photo. Series and manufacturer are dropdowns of the existing non-archived names with an "Other (type a new one)" option at the bottom. Picking it shows a text box for the new name (hidden again for an existing name). Without JavaScript the text box is always shown with a note to leave it blank when picking from the list. A suggestion is a separate `FigureSuggestion` model in `catalog`, not a `Figure`, so a pending one can't appear in the catalog, search, compare, price reports, purchases, or the collection.

The admin reviews suggestions in the Django admin with a status filter (Pending / Approved / Rejected). They can fix typos while one is pending, then use "Approve selected" or "Reject selected". `approve()` creates the catalog figure, reusing existing series, manufacturers, and characters by name (ignoring case) and creating missing ones, and carries the photo over. Both model methods work only on pending suggestions, and approving a figure that's already in the catalog fails with an error. Reviewed suggestions are read-only, and the admin adds figures directly under Figures, not as suggestions.

Collectors see their own suggestions and their status at "My suggestions". Approved ones link to the new figure. Submitting catches a figure that's already in the catalog, or one the same collector already suggested and is still waiting on. "Suggest a figure" links are on the catalog page (for logged-in users), in an empty search's empty state (with the name prefilled), and under the figure picker on the purchase and collection forms.

Extend `seed_demo` with one pending and one rejected suggestion for the demo collector.

### Acceptance criteria

- [ ] Approving creates the figure, reuses existing entries by name ignoring case, creates missing ones, and carries the photo over (TDD).
- [ ] Only pending suggestions can be approved or rejected, and approving never creates a duplicate figure (TDD).
- [ ] A pending or rejected suggestion appears nowhere in the catalog, search, or the purchase and collection figure choices. An approved one appears in all of them and can be compared.
- [ ] The admin can filter by pending. The approve and reject actions report each suggestion they skip.
- [ ] Access tests: visitors are redirected to login for both suggestion pages. Another collector never sees my suggestions. Non-staff users can't run the admin actions.
- [ ] A file that isn't an image is rejected.
- [ ] `seed_demo` run twice stays idempotent.
- [ ] Tests, `ruff check` and `ruff format --check` all pass.

**Browser checks**
- Search the catalog for a figure that isn't there and use the "Suggest" link. Confirm the name is filled in.
- Pick "Other (type a new one)" for the series and confirm a text box appears under it, and disappears when you pick an existing series. With JavaScript off, confirm the box is always shown with its note.
- Submit a suggestion with a photo. Confirm it shows as Pending under My suggestions and doesn't appear in the catalog or the collection form.
- In the admin, filter to Pending, fix a typo, and approve it. Confirm it joins the catalog and can be compared, and My suggestions shows Approved with a link.
- Reject another suggestion and confirm it shows as Rejected.
- Log in as another user and confirm My suggestions doesn't show the first user's suggestions.

---

## Phase 7: README, final access check, and polish

**User stories**: none new; this phase verifies all of them

### What to build

Write a README covering what ShelfCheck is, setup (`uv sync`, migrate, Tailwind build, `createsuperuser`, `seed_demo`, the rate fetch command, runserver), how to run the tests and Ruff, the demo accounts, and a short demo walkthrough of the five main workflows. Review the full access-rule table from the PRD against the tests and fill any gaps.

Polish the UI: friendly 404 and 403 pages in the base layout, empty states on every list, success and error messages on every create, update, and delete, consistent badges, placeholder images, and a laptop-width layout check. Confirm `night` keeps good contrast everywhere. Log any scope changes in the PRD's Scope Changes table.

### Acceptance criteria

- [ ] Every row of the PRD Access Rules table has at least one test.
- [ ] A fresh clone set up by following only the README reaches a working, seeded app.
- [ ] Every list has an empty state, and every write action shows a message.
- [ ] A click through every navbar link and button finds no broken links.
- [ ] Tests, `ruff check` and `ruff format --check` all pass.

**Browser checks**
- Follow the README from scratch in a new folder.
- Run the five PRD workflows end to end as admin, visitor, and collector.
- Open a made-up URL to see the 404 page, and check the empty states with a new account.
