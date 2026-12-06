# Manual Verification Log

Browser checks run by hand at the end of each phase, what I saw, and what changed because of them.
The checks come from each phase's "Browser checks" list in `plans/shelfcheck.md`.

## Phase 1: Foundation: accounts, layout, and catalog admin (2026-12-05)

### Checks

| # | Check | Result | What I saw |
|---|---|---|---|
| 1 | Open `/`: styling, navbar, and logo load from local files with no CDN | Pass | Styling loaded, and no requests went to a CDN. |
| 2 | Register, log out, and log back in | Pass | All three work. Log out is a button (POST). |
| 3 | Run `seed_demo` twice, then check the admin for duplicates | Pass | 8 stores and 5 figures, with no duplicates. |
| 4 | Clear a Japan store's shipping and save | Pass | Doorzo won't save without shipping. A US store saves without fees. |
| 5 | Upload a figure photo and open it from the admin | Pass | The upload works, and a fake image (a non-image file) is rejected. |
| 6 | Archive a series with "Archive selected" | Pass | The action sets the archived flag. |
| 7 | Open `/admin/` as a logged-in user who isn't staff | Pass | The user is blocked and sent to the admin login. |
| 8 | Percent fields (found while testing the admin) | **Fail → fixed** | See "Bug: percent fields" below. |
| 9 | Look and readability of the collector pages | **Changed** | See "UI changes" below. |

### Bug: percent fields

**What I saw.** The import rate and the store's proxy percent took fractions, so 0.125 meant 12.5%.
But the field was called "percent" and the list page showed `12.50%`, so I typed `12.5` expecting
12.5%. It saved with no error, and the rate became `1250.00%`. That would make every Japan estimate
far too high, and nobody would notice.

**What we changed.**
- Both fields are now typed and stored as normal percents: `12.5` means 12.5%. They're labeled
  "import rate (%)" and "proxy fee (%)", with help text saying the same.
- Both are limited to 0–100, so `150` (or any typo over 100%) is rejected with "Enter a percent
  from 0 to 100."
- Both are stored with two decimals, so the edit box (`12.50`) and the list column (`12.50%`) show
  the same number.
- The cost math converts with `ImportRate.fraction` and `Store.proxy_fraction` (12.5 → 0.125),
  so Phase 4's BR1 formulas stay the same.
- Migration `catalog/0002_percent_fields` converts saved rows: a fraction like 0.125 becomes
  12.50. A saved value over 1 (over 100% under the old meaning) can only be this bug, so it's kept as
  typed. My `1250%` row became `12.50%`.
- `seed_demo` now seeds the import rate as `12.5` and runs `full_clean()` on it.
- Tests: 12.5 entered in the admin means 12.5% (for both fields, checking the list and the edit
  box), 150 is rejected (for both fields), the seeded rate is 12.5% (0.125 as a fraction), and the
  migration's conversion rule.
- PRD: BR1, BR19, the data models, and a new Scope Changes row.

### UI changes

**What I saw.** The cupcake colors felt too bright overall. The username in the welcome card was
too light to read, and the red error alert on the login page was hard to read. The collector side
also felt plain compared with the admin.

**What we changed.**
- The theme is now DaisyUI `night`. Body text is light on a dark background, error alerts are solid
  red with dark text, and the welcome username is bold in the primary color.
- Added a `photo-panel` style (white, rounded, padded) for figure photos on dark cards. It first
  shows up in Phase 2, when the figure cards are built.
- Navbar: a cube icon next to the ShelfCheck logo text, and the current page highlighted
  (`menu-active` and `aria-current="page"`).
- Login and sign-up: the form card sits next to a panel with three points: "Spot marked-up prices",
  "See the real cost from Japan", and "Track your orders and collection".
- A simple footer with the app name.
- Home page: the same three points as small feature cards under the heading.
- No new libraries or CDN links. The icons are inline SVG.
- PRD: the UI section and a new Scope Changes row.

### Re-check after the changes

| # | Check | Result | What I saw |
|---|---|---|---|
| 10 | Type `12.5` as an import rate and as a proxy percent; the edit box and list both show 12.50 | Pass | The import rate shows `12.50` in the edit box and `12.50%` in the list. (The proxy fee's display is covered by an automated test.) |
| 11 | Type `150` in either field; it's rejected | Pass | 150 is rejected for both the import rate and the proxy fee. |
| 12 | Night theme: all text readable, including the welcome username and a failed-login alert | Pass | The night theme looks good: text and alerts are readable, and the username is bold. |
| 13 | Navbar icon and active page; login/sign-up feature panel; footer; home feature cards | Pass | The side panel on login and sign-up, the navbar icon, the footer, and the home cards all look good. (The active-page highlight is covered by an automated test.) |

Phase 1 confirmed in the browser on 2026-12-05.

## Phase 2: Public catalog (2026-12-05)

### Checks

| # | Check | Result | What I saw |
|---|---|---|---|
| 1 | Open `/`: the catalog grid of cards, with "Catalog" highlighted in the navbar | Pass | The grid shows 12 cards on page 1. |
| 2 | Search "Frieren", then filter by type | Pass | Search and the filters return the right figures. |
| 3 | Sort by release date both ways | Pass | Both directions work. |
| 4 | Page forward with a search, filters, and sort applied | Pass | Page 2 keeps my filters and sort in the URL and in the bar. |
| 5 | Type a bad page number (`?page=abc`) and an unknown sort (`?sort=bogus`) in the URL | Pass | Both show a normal page instead of an error. |
| 6 | Open a card: detail layout, every character, and the placeholder for a figure with no photo | Pass | The detail page lists all the characters and shows the placeholder. |
| 7 | Archive a figure in the admin; it leaves the grid and search, and its detail URL still loads with an "Archived" badge | Pass | The archived figure is hidden, and its detail page still works. |
| 8 | Archive a series; it leaves the Series dropdown | Pass | The archived series is hidden from the filter. |
| 9 | Log in and log out; both land on the catalog | Pass | Both land on the catalog. |
| 10 | Look of the no-photo placeholder on the dark theme | **Changed** | See "Placeholder and test photos" below. |

### Placeholder and test photos

**What I saw.** The "No photo yet" placeholder used the same white panel as real photos. Since most
figures don't have a photo, the grid was full of bright white panels on the dark theme. There
were also no photos in the demo data, so I couldn't see how real photos look in the grid.

**What we changed (first round).**
- The placeholder became a dark, subtle panel (`bg-base-300/60` with a faint border) showing the
  figure's initials in a ring, colored by type: blue (primary) for scale, pink (secondary) for
  prize, and amber (warning) for Ichiban Kuji. The accent color was left out because prices use it.
- The white `photo-panel` is now used only behind real photos.
- `seed_photos/` holds 5 generated test images: original Pillow drawings of a figure silhouette on a
  pastel background, with the figure's name and "GENERATED TEST IMAGE" printed on them. They are
  not product photos, and `seed_photos/README.md` says so. `seed_photos/generate.py` rebuilds them.
- `seed_demo` attaches each image to its figure only when the figure has no photo yet. A rerun
  copies nothing new, an admin upload is never replaced, and a missing file is skipped with a
  warning.
- Tests use a temporary media folder, so they never write into the real `media/`.

**Re-check, and a second change.** The dark placeholders and the five test photos looked good. I
removed the photo I uploaded in Phase 1 so the demo uses only the generated images. But the
initials were confusing, since the figure's name is right under the panel.

**What we changed (second round).**
- The initials were replaced with a simple figure silhouette icon (drawn for this app, in
  `_icon.html`) and the figure type: "Scale figure", "Prize figure", or "Ichiban Kuji". The type
  colors and "No photo yet" stay. The detail page uses a bigger ring and icon.
- The `Figure.initials` property and its tests were removed.

### Re-check after the changes

| # | Check | Result | What I saw |
|---|---|---|---|
| 11 | Placeholders are dark and subtle; nothing in the grid is bright | Pass | Nothing is bright anymore. |
| 12 | The five generated photos show on the light panel with the "GENERATED TEST IMAGE" label | Pass | All five show on the light panel with the label. |
| 13 | Placeholder silhouette and type label, colored per type | Pass | Scale, prize, and Ichiban Kuji each show the right label and color, and the icon is clear at card size. |
| 14 | Detail page: a photo, and the bigger placeholder for a figure with no photo | Pass | Both look right. |

Phase 2 confirmed in the browser on 2026-12-05.

## Phase 3: Price reports, typical price, and markup flag (2026-12-05)

Run with the seeded data (`seed_demo`), logged in as the demo collector (`demo` / `shelfcheck-demo`)
where a check needs a collector. Before each change, I worked out what the typical price should be,
then checked that the page matched.

### Checks

| # | Check | Result | What I saw |
|---|---|---|---|
| 1 | As a visitor, click "Report a price", log in, and land back on the form | Pass | Login sent me straight back to the report form. |
| 2 | The store list only offers US stores | Pass | Only GameStop, Barnes & Noble, FYE, Crunchyroll, and Sideshow. No Japan stores. |
| 3 | $0 and -5 show inline errors | Pass | Both show "Enter a price greater than $0." under the field. |
| 4 | A future date seen is rejected | Pass | Future dates are greyed out in the date picker, so the browser blocks them. The server also rejects them (tested). |
| 5 | Add a report and watch the typical price and "based on N reports" update | Pass | Adding a $190 report made it $185.00 based on 8 reports, as I predicted. |
| 6 | Edit my own report | Pass | Editing the $190 report to $200 made it $190.00, as I predicted. |
| 7 | Delete my own report | Pass | Deleting the $18 typo report made it $200.00 based on 7 reports, as I predicted. |
| 8 | The $1,800 report shows "Marked up" | Pass | It has the badge. The $224.99 reports (24.99% over) don't. |
| 9 | A second account sees no Edit or Delete buttons and gets a 404 on another user's edit URL | Pass | No buttons, and the edit URL returns a 404. |
| 10 | In the admin, find the $1,800 report and delete it with "Delete selected" | Pass | Its "Marked up" column shows a green check, which is correct. Deleting it made the typical price $190.00 based on 6 reports. |
| 11 | Deleting the Sideshow store or the Frieren figure in the admin is blocked | Pass | Both show the "Cannot delete" page because reports use them. |
| 12 | Sort the catalog by typical price both ways | Pass | Figures with reports are ordered by price, and unpriced figures stay last both ways. |
| 13 | Price formatting | **Changed** | See "Thousands comma" below. |

**Checklist correction.** The checklist said the $1,800 report would show a red ✗ under "Marked up"
in the admin. That was wrong: the column shows whether the report *is* marked up, so a flagged report
shows a green check.

### Thousands comma

**What I saw.** Prices over $999 showed without a comma, like `$1800.00`.

**What we changed.**
- A new `usd` template filter (`catalog/templatetags/money.py`, built on `catalog.money.format_usd`)
  formats every price as `$1,800.00`: a dollar sign, thousands commas, and two decimals.
- It's used for the typical price on cards and the detail page, the price report list, and the
  delete confirmation page. The admin uses it too: the Price reports list, the Figure list and
  form's typical price, and each report's name (the admin's labels and delete confirmations).
- A test opens the detail page, the catalog, the delete page, and both admin lists with a $1,800
  report, and checks that each one shows `1,800.00` and never `1800.00`.

Phase 3 confirmed in the browser on 2026-12-05. The comma fix is covered by tests and still needs
a quick look in the browser.

## Phase 4: Exchange rate and live compare page (2026-12-05)

Run with the seeded data (`seed_demo`) on Frieren 1/7 Scale Figure. My dev database has a typical
US price of $190.00 for it, from reports I added during the Phase 3 check.

### Checks

| # | Check | Result | What I saw |
|---|---|---|---|
| 1 | "Compare costs" on the figure page opens the compare page | Pass | The button opens the figure's compare page. |
| 2 | The breakdown updates while typing, with no page reload | Pass | It updates as I type. |
| 3 | Switching stores changes the fees | Pass | Doorzo shows the "¥300 + 0%" proxy fee. |
| 4 | A shipping override replaces the store default | Pass | The shipping line shows "your quote". |
| 5 | The AmiAmi total at ¥19,800 adds up line by line | Pass | $175.57, which adds up line by line (with AmiAmi's seeded ¥6,000 shipping; the Appendix B example with ¥5,990 is $175.50 and is tested). |
| 6 | The cheaper card is highlighted, with the difference | Pass | Japan beats the $190.00 US price, so the Japan card has the green border and "Cheaper by $14.43". |
| 7 | The rate line shows the rate and its date | Pass | "1 ¥ = $0.0062093 as of Dec 4, 2026". |
| 8 | Bad yen prices show an error, not a crash | Pass | 0, -5, and abc all show errors. |
| 9 | A figure with no US reports has no verdict | Pass | No verdict is shown. |
| 10 | `fetch_rate` saves a new rate | Pass | A new rate was saved. The date stayed Dec 4 because the ECB doesn't publish on weekends. |
| 11 | `fetch_rate` with Wi-Fi off | Pass | A clear error, no crash. |
| 12 | Wi-Fi off and the newest rate two days old shows the stale warning | Pass | The stale rate warning shows. |
| 13 | Wi-Fi on, every rate deleted: a new rate is fetched | Pass | The page fetched a new rate automatically. |
| 14 | Wi-Fi off, every rate deleted: the no-rate message, and the rest of the site works | Pass | The Japan card shows the no-rate message, and the catalog still works. |
| 15 | JavaScript off, the form still works | Pass | Clicking Compare reloads the full page with the breakdown. |

Phase 4 confirmed in the browser on 2026-12-05.

## Phase 5: Purchases and order status (2026-12-05)

Run with the seeded data (`seed_demo`), logged in as the demo collector (`demo`).

### Checks

| # | Check | Result | What I saw |
|---|---|---|---|
| 1 | "My Purchases" in the navbar, with status badges on the list | Pass | The link shows and is highlighted. Colored status badges, a Preorder badge on Maomao, and an Over estimate badge on the Reimu order. |
| 2 | A US order goes Ordered → Shipped → Delivered without customs | Pass | A GameStop order skipped In customs, showed "added to your collection", and the item appeared in the admin. |
| 3 | A Japan order needs a yen price | Pass | A Doorzo order with no yen price showed an error. |
| 4 | A Japan order locks its rates | Pass | With ¥19,800 it locked 1 ¥ = $0.0062093 and 12.5%. |
| 5 | A later import rate change doesn't alter the order | Pass | I added a 20% import rate and the order still showed 12.5%. Then I deleted the 20% rate. |
| 6 | A shipped order can't be cancelled | Pass | The shipped Natsuki order has no Cancel button. |
| 7 | A preorder can't ship before its release date | Pass | The preorder error showed. |
| 8 | The over-estimate badge boundary | Pass | $110.00 on a $100 estimate shows no badge, and $110.01 shows Over estimate. |
| 9 | Another collector opens my purchase URL | Pass | 404. |
| 10 | Deleting a store used by a purchase in the admin | Pass | Deleting Sideshow is blocked. |
| 11 | Placeholder thumbnails in the purchase list | **Fail → fixed** | See "UI fix: thumbnail placeholder" below. |
| 12 | Logging a Japan purchase directly | **Changed** | See "Change: calculated estimate for Japan purchases" below. |
| 13 | Recheck: placeholder thumbnails in the purchase list | Pass | The Jinshi and Maomao rows show the small icon, and it fits the box. |
| 14 | Recheck: a Japan purchase with no estimate | Pass | A Doorzo order at ¥19,800 came out to $177.43, which matches the compare page. |
| 15 | Recheck: a US purchase with no estimate | Pass | A GameStop order with no estimate shows the error asking for the US dollar cost. |

### UI fix: thumbnail placeholder

**What I saw.** In the purchase list, figures with no photo (like Ichiban Kuji Jinshi Prize B and
Maomao 1/7) used the full-size placeholder in an 80px thumbnail. The ring was too big, and the
type and "No photo yet" text spilled out below the box.

**What we changed.**
- `catalog/_figure_photo.html` takes a `compact=True` option. The compact placeholder is just the
  figure icon in the type's color, sized to fit the box like a photo does, with no text.
- The purchase list thumbnails use it. The catalog cards and detail page keep the full placeholder.
- Test: the list's placeholder is the compact one and has no "No photo yet" or type text.

### Change: calculated estimate for Japan purchases

**What I saw.** Logging a Japan purchase directly meant typing the estimated USD cost by hand,
even though the yen price was already entered and the store's fees and the rates were known.

**What we changed.**
- If the estimated cost is left blank on a Japan-store purchase, it's calculated with the BR1
  landed cost formula: the yen price, the store's flat fee, proxy percent and default shipping, and
  the purchase's own locked exchange and import rates. A typed estimate is kept as typed.
- US-store purchases still need the estimate typed in ("Enter the estimated cost in US dollars for
  a US store.").
- Clearing the estimate when editing a Japan purchase recalculates it with the locked rates, not
  today's.
- Migration `collection/0002` lets the field be blank on forms. The database column still can't be
  empty, because the value is always filled in before saving.
- Tests: ¥19,800 at Doorzo comes out to $177.43 and matches `landed_cost()`, a typed estimate is
  kept, a US purchase with no estimate is rejected, and a recalculation on edit uses the locked rate.
- PRD: a new Scope Changes row.

Phase 5 confirmed in the browser on 2026-12-05, including the rechecks of both fixes (checks 13–15).

## Phase 6: Collection, store fee warning, and log from estimate (2026-12-05)

Run with the seeded data (`seed_demo`), logged in as the demo collector (`demo`).

### Checks

| # | Check | Result | What I saw |
|---|---|---|---|
| 1 | "My Collection" shows the seeded items | Pass | The delivered items show with the "From an order" badge, and Frieren Glasscape shows as added directly. |
| 2 | An item from an order | Pass | It links to its purchase, and its figure picker is greyed out on the edit page. |
| 3 | Add a figure I already own with my own photo | Pass | My photo shows on the card. |
| 4 | Upload a file that isn't an image | Pass | A fake image file shows an error. |
| 5 | Edit and remove an item | Pass | Editing the notes and removing an item both show success messages. |
| 6 | Fee warning on the compare page | Pass | Picking Suruga-ya shows the fee warning without a reload, and switching to Doorzo hides it. |
| 7 | "Log purchase from this estimate" | Pass | The purchase form opens with the figure, store, yen price, and estimated cost filled in. |
| 8 | A hand-edited prefill URL | Pass | Changing `store` to 999999 loads the form with no store selected and no error. |
| 9 | Logged out on the compare page | Pass | The breakdown shows, but the button is gone. |
| 10 | No exchange rate | Pass | The no-rate message shows and the button is hidden. |
| 11 | Another collector opens my collection item URL | Pass | 404. |

Phase 6 confirmed in the browser on 2026-12-05.

## Phase 6b: Suggest a figure (2026-12-05)

Run with the seeded data (`seed_demo`), logged in as the demo collector (`demo`), with the admin in
a second window.

### Checks

| # | Check | Result | What I saw |
|---|---|---|---|
| 1 | Series and Manufacturer fields on the suggest form | **Fail → fixed** | See "UI fix: series and manufacturer dropdowns" below. |
| 2 | Recheck: the dropdowns | Pass | Series and Manufacturer are regular dropdowns that match Type. Picking "Other" shows the new-name box, picking an existing name hides it, and "Other" with nothing typed shows the error. |
| 3 | Suggest a figure with a new series | Pass | I suggested Momo POP UP PARADE with a new Dandadan series. It showed as Pending with the success message. |
| 4 | A pending suggestion stays hidden | Pass | It stayed out of the catalog search and the collection and purchase figure lists. Both forms have the "Suggest a figure" link. |
| 5 | A figure already in the catalog | Pass | Suggesting Frieren 1/7 Scale Figure in its series said it's already in the catalog. |
| 6 | Suggesting the same figure twice | Pass | Sending Momo again said it was already suggested. |
| 7 | The admin fixes and approves a suggestion | Pass | I fixed the name and approved it. It showed up in the catalog under the new Dandadan series with a working Compare costs page, and My suggestions showed Approved with the catalog link. |
| 8 | Rejecting suggestions | Pass | Rejecting Himmel and a typo suggestion showed them as Rejected, with read-only fields in the admin. |
| 9 | Approving reviewed suggestions again | Pass | An error for each one and no duplicate figure. |
| 10 | JavaScript off | Pass | Both new-name boxes show with their note. Picking a series and also typing a name gives the "Leave this blank" error. |
| 11 | Another collector's view | Pass | Another user sees no suggestions. |

### UI fix: series and manufacturer dropdowns

**What I saw.** The Series and Manufacturer boxes used the browser's built-in suggestion list
(`<datalist>`). It floated off to the left instead of lining up under the box, and its plain gray
style didn't match the rest of the app.

**What we changed.**
- Each is now a regular dropdown like Type, listing the existing series or manufacturers that
  aren't archived, with "Other (type a new one)" at the bottom.
- Picking "Other" shows a text box for the new name under the dropdown. Picking an existing name
  hides it again and disables it, so a name typed before switching back isn't sent.
- Without JavaScript the text box is always shown, with a note to leave it blank when picking from
  the list. Picking a name and also typing one is an error, and a typed name with nothing picked is
  accepted.
- The form turns the pair back into the suggestion's series and manufacturer names, so the approve
  logic didn't change: existing names are reused (ignoring case) and new ones are created on
  approval.
- Tests: the dropdown options and order (archived names left out, "Other" last), the no-JavaScript
  markup, and every combination of picked and typed names.

### Known limitation: near-duplicate names

The duplicate check on submit only catches the same name, ignoring case and extra spaces. A typo
like "Frieren 1/7 Scale Figur" (missing the final "e") got through as a new suggestion. The admin
review catches it, since the admin sees every suggestion before it reaches the catalog, so I'm
leaving it as is.

### Test data note

While testing earlier phases I had archived the Frieren and Summer Wars series. I unarchived both in
the admin during this check, so the dev database matches the seeded data again.

Phase 6b confirmed in the browser on 2026-12-05.

## Phase 7: README, final access check, and polish (2026-12-05)

### Checks

| # | Check | Result | What I saw |
|---|---|---|---|
| 1 | Open a made-up URL with `DJANGO_DEBUG=False` | Pass | The friendly 404 page shows inside the normal layout, with the navbar and a "Back to the catalog" button. |
| 2 | Read the README | Pass | It covers what ShelfCheck is, PowerShell setup, tests and Ruff, the demo account, the walkthrough, the graded artifact table, the seed photo note, and the known limitations. |
| 3 | README clone step | **Fixed** | It said `<repo-url>`. Now it uses the real repo, `https://github.com/JBernal-cmd-code/shelfcheck.git`. |
| 4 | Follow the README from a fresh clone | Pass | In a separate folder I followed every step exactly as written: `uv sync`, copied `.env.example` to `.env` with a new secret key, `migrate`, the Tailwind build, `createsuperuser`, `seed_demo`, `fetch_rate`, and `runserver`. The site loaded with the dark theme and the test photos, the demo login worked, and the compare page showed a breakdown. All 443 tests passed in the fresh clone too. |

### Access rules table

Every row of the PRD Access Rules table now has at least one test. The gaps were in the tests
only, and no access rule was broken. The new tests are in `collection/tests/test_access_rules.py`:

| Row | Tests |
|---|---|
| Browse, search, filter, sort / view details / compare | Visitor, collector, and admin each get the page (`test_every_role_can_…`). Visitor tests also live in `catalog` and `pricing`. |
| Register, log in, log out | `accounts/tests/test_accounts.py`, plus `test_collector_can_log_out_and_log_back_in` |
| Report a price | Visitor redirect and collector in `pricing/tests/test_report_views.py`; admin in `test_admin_can_report_a_price_on_the_site` |
| Edit / delete a price report | Own only and 404 for others in `pricing/tests/test_report_views.py`; admin edits and deletes any report in the Django admin; collectors can't open the report admin |
| "Log purchase from this estimate" | Hidden for visitors and shown for collector and admin (`test_log_purchase_link_shows_only_for_logged_in_users`); hidden with no rate in `test_compare_page.py` |
| Purchases | Visitor redirects, own only, and 404s in `test_purchase_views.py`; admin sees every collector's purchases in the Django admin; collectors can't open it |
| Collection items | Same pattern in `test_collection_views.py`, plus the admin changelist tests |
| Manage catalog, stores, fees, import rates, exchange rates | Admin opens every list and add page; visitors and collectors are sent to the admin login for all of them |
| Archive catalog entries | Admin in `test_admin_archive.py`; visitors and collectors can't archive |
| Notes under the table | Login redirect with `?next=`, 404 for another collector's record, and staff-only admin were already tested |

### Other changes

- `templates/404.html` and `templates/403.html` use the base layout (the 404 page was built with TDD).
- Settings read the secret key, debug, and allowed hosts from `.env` (`.env.example` has
  placeholders), with built-in defaults so tests and a fresh clone still work. The old hard-coded
  key is still in git history, so it shouldn't be reused anywhere.
- Every write action already showed a message and every list already had an empty state.

Phase 7 confirmed in the browser on 2026-12-05.
