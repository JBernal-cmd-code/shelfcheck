# PROMPTS.md — AI Usage Log

This file is the record of AI use on this codebase. At the end of every
agent session, direct the agent to write the session log with this prompt:

> Append a session log to PROMPTS.md at the repo root, under today's date,
> newest entry at the top. Record every prompt I gave you this session, in
> order, including any corrections. End the entry with a short summary:
> the outcome, any places where I deviated from a recommended answer or
> asked follow-up questions, and anything that went sideways.

Two rules:

- Entries are added only by that prompt, never unprompted.
- New entries go at the top. Never rewrite or delete an old entry — the
  log is part of your work, and an honest log of a session that went
  sideways is worth more than a tidy one.

Each entry has this shape:

    ## YYYY-MM-DD — <one-line summary>

    ### Prompts
    1. ...

    ### Summary
    - **Outcome:** what was built and what was kept
    - **Deviations:** recommendations overridden, follow-up questions asked
    - **Sideways:** failures, wrong turns, and how they were caught

## 2026-12-05 — Verified README setup from a fresh clone

### Prompts
1. I tested the README from a fresh clone in a separate folder. I followed every setup step exactly as written: uv sync, copying .env.example and adding a new secret key, migrate, the Tailwind build, createsuperuser, seed_demo, fetch_rate, and runserver. The site loaded with the dark theme and the test photos, the demo login worked, and the compare page showed a breakdown. All 443 tests passed in the fresh clone too. Record this in the Phase 7 section of docs/verification.md, write the PROMPTS.md log, and after it's saved, commit and push with the message "Verified README setup from a fresh clone".

### Summary
- **Outcome:** The fresh-clone check of the README passed. In the Phase 7 table of `docs/verification.md`, check 4 changed from "Next" to "Pass", with what I did and saw. This covers the Phase 7 acceptance criterion that a fresh clone set up by following only the README reaches a working, seeded app.
- **Deviations:** None.
- **Sideways:** Nothing. No code changed.

## 2026-12-05 — Phase 7: README, final access check, and polish

### Prompts
1. `/implement @prd/shelfcheck.md @plans/shelfcheck.md implement phase 7. Show me the TDD candidates to approve first, then go through RED and GREEN without stopping unless something unexpected happens.`
2. Approved. Also, the README is graded, so make sure it has:
   1. What ShelfCheck is in a few sentences, and the main features.
   2. Setup steps for Windows PowerShell from a fresh clone: uv sync, copying .env.example to .env, migrate, the Tailwind build, createsuperuser, seed_demo, fetch_rate, and runserver. Create .env.example if it doesn't exist, with placeholder values and no real secrets.
   3. How to run the tests and the ruff checks.
   4. The demo accounts: demo / shelfcheck-demo for a collector, and how to make an admin with createsuperuser.
   5. A short demo walkthrough of the main workflows, including suggest a figure.
   6. A table showing where every graded artifact lives: the proposal, research, prototype, PRD, plan, CLAUDE.md, PROMPTS.md, docs/verification.md, and REFLECTION.md, which I'll add tomorrow.
   7. Notes that the seed photos are generated test images, and the known limitations from docs/verification.md.

   After that, check every row of the PRD access table has a test and fill any gaps.
3. Verified in the browser. With DEBUG off, a made up URL shows the friendly 404 page with the navbar and the Back to the catalog button. I read through the README and it covers setup, the demo account, the walkthrough, the artifact table, and the known limitations. One fix: the clone step still says <repo-url>, so change it to my real repo, https://github.com/JBernal-cmd-code/shelfcheck.git. Add the Phase 7 section to docs/verification.md, write the PROMPTS.md log, and after it's saved, commit and push with the message "Phase 7: README, final access check, and polish". I'm going to test the README from a fresh clone next.

### Summary
- **Outcome:** Finished Phase 7.
  - **TDD:** Claude proposed one candidate, the friendly 404 page, and I approved it. The test went RED (Django's bare "Not Found" page) and then GREEN with `templates/404.html` in the base layout. A matching `403.html` got a normal test.
  - **README:** written from scratch with what ShelfCheck is, its features, PowerShell setup from a fresh clone, tests and Ruff, demo accounts, an 8-step walkthrough including suggest a figure, the graded artifact table (REFLECTION.md marked as added separately), the generated seed photo note, and known limitations.
  - **.env:** settings now read the secret key, debug, and allowed hosts from `.env` through python-dotenv (already a dependency but unused), with defaults so tests and a fresh clone work without one. Added `.env.example` with placeholders. The old hard-coded key was removed from settings but is still in git history.
  - **Access rules:** 44 new tests in `collection/tests/test_access_rules.py` fill the gaps, mostly the collector and admin columns and the admin-only management rows. They were gaps in the tests only. No access rule was broken. `docs/verification.md` maps every row to its tests.
  - Messages on every write action and empty states on every list already existed, so nothing changed there.
  - 443 tests pass, Ruff is clean, and there are no missing migrations.
- **Deviations:**
  - I added the README requirements and the `.env` setup step on top of the plan.
  - Claude proposed only one TDD candidate instead of three, since the rest of the phase was docs, styling, or tests that follow existing patterns.
  - The known limitations go beyond `docs/verification.md`: Claude added four from the PRD (unverified store fees, the weekend exchange-rate lag, one import percentage, and local only).
- **Sideways:**
  - The first draft of the access test file ended with a placeholder test that asserted nothing useful. Claude removed it before running the tests.
  - `python` wasn't on the PATH in the shell, so the settings edit was rerun with `uv run python`.
  - The README clone step said `<repo-url>`. By the time Claude went to fix it, the file on disk already had the real repo URL.
  - The fresh-clone test of the README is still to come.

## 2026-12-05 — Phase 6b: Suggest a figure

### Prompts
The feature request ("Add a 'Suggest a figure' feature…") and my approval of option B are prompts 3 and 4 of this session, recorded in the Phase 6 entry below. The prompts after the Phase 6 commit:

1. While testing the suggest form I found a UI problem. The Series and Manufacturer boxes use the browser's built in suggestion list. It floats off to the left instead of lining up under the box and uses a plain gray style that doesn't match the rest of the app.

   Change both to regular dropdowns like the Type field, listing the existing series and manufacturers that aren't archived. Add an "Other (type a new one)" option at the bottom. When someone picks it, show a text box under the dropdown for the new name, and hide it again if they pick an existing one. It should still work without JavaScript, so if JavaScript is off, show the text box all the time with a note to leave it blank when picking from the list. Keep the approve logic the same so existing names are reused and new ones are created on approval. Update the tests for this.
2. Verified in the browser. Series and Manufacturer are now regular dropdowns that match Type, picking Other shows the new name box and picking an existing name hides it, and Other with nothing typed shows the error. I suggested Momo Popup Parade with a new Dandadan series and it showed as Pending with the success message. It stayed out of the catalog search and the collection and purchase figure lists, and both forms have the Suggest a figure link. Suggesting Frieren 1/7 Scale Figure in its series said it's already in the catalog, and sending Momo again said already suggested. In the admin I fixed the name and approved it, and it showed up in the catalog under the new Dandadan series with a working Compare costs page, and My suggestions showed Approved with the catalog link. Rejecting Himmel and a typo suggestion showed them as Rejected with read only fields. Approving them again gave an error for each and no duplicate. With JavaScript off, both new name boxes show with the note, and picking a series and typing a name gives the leave this blank error. Another user sees no suggestions.

   One limitation I found: the duplicate check only catches exact names, so "Frieren 1/7 Scale Figur" with a missing e got through as a new suggestion. The admin review catches it, so I'm leaving it, but add it as a known limitation in docs/verification.md. Also note that I unarchived the Frieren and Summer Wars series I had archived while testing earlier phases.

   Add the Phase 6b section to docs/verification.md, write the PROMPTS.md log, and after it's saved, commit and push with the message "Phase 6b: Suggest a figure".

### Summary
- **Outcome:** Built "Suggest a figure", added to the plan as Phase 6b between Phases 6 and 7.
  - **FigureSuggestion model** (`catalog`, migration `0004`): collector, name, series and manufacturer names, comma-separated characters, type, release date, optional photo, status (Pending / Approved / Rejected, not editable), and a link to the figure created on approval. A suggestion isn't a `Figure`, so a pending or rejected one can't appear in the catalog, search, compare, price reports, purchases, or the collection.
  - **State rules:** `approve()` creates the catalog figure, reusing existing series, manufacturers, and characters by name (ignoring case and extra spaces, archived ones included since names are unique), creating missing ones, and carrying the photo over. It fails if the figure is already in the catalog. `approve()` and `reject()` both work only on pending suggestions.
  - **Submitting:** `model.clean()` catches a figure already in the catalog and the same collector's own pending duplicate. Another collector can suggest the same figure, and the admin sorts it out.
  - **Collector pages:** Suggest a figure (`/suggestions/new/`) and My suggestions (`/suggestions/`), which shows each suggestion's status, with a catalog link once approved. Only the collector's own suggestions are ever listed.
  - **Form (from the browser check):** Series and Manufacturer are dropdowns of existing non-archived names plus "Other (type a new one)", which shows a new-name box. Without JavaScript the box is always shown with a note. The form turns each pair back into the suggestion's name fields, so the approve logic didn't change.
  - **Admin:** a status filter, "Approve selected" and "Reject selected" actions that report each suggestion they skip, editable fields while pending, read-only after review, and no Add button (the admin adds figures directly under Figures).
  - **Links:** "Suggest a figure" and "My suggestions" on the catalog page for logged-in users, a "Suggest" link with the name filled in on an empty search, and a link under the figure picker on the purchase and collection forms.
  - **Seed:** one pending and one rejected suggestion for the demo collector.
  - **Docs:** a PRD Scope Changes row, a Phase 6b section in the plan (with its URLs in the URL table), and a Phase 6b section in `docs/verification.md` with the known near-duplicate limitation.
  - **TDD:** two behaviors went RED then GREEN: `approve()` creates the catalog figure with name matching, and only pending suggestions can be approved or rejected.
  - **Tests:** 397 tests pass, Ruff is clean, and there are no missing migrations.
- **Deviations:**
  - Claude asked whether to use a pending flag on `Figure` (option A) or a separate suggestion model (option B) and recommended B. I chose B because a pending suggestion can't leak into any page if it isn't a real figure yet, and the admin can fix typos before approving.
  - Claude added a few things I didn't ask for: the duplicate checks on submit, read-only reviewed suggestions, no Add button for suggestions in the admin, a "Suggest" link on the purchase form as well as the collection form, and seeded suggestions.
  - Claude dropped its own idea of opening the admin list on Pending by default, because it would have made the filter's "All" link unreachable. The status filter covers filtering by pending.
  - After my browser check I asked to replace the browser's suggestion list with dropdowns plus an "Other" box that also works without JavaScript. Claude made picking a name and also typing one an error, instead of guessing which one was meant.
  - I chose to leave near-duplicate names (like a missing letter) to the admin review and logged it as a known limitation.
- **Sideways:**
  - The first `approve()` RED failed with `DoesNotExist` from `.get()` instead of an assertion. Claude added an existence assert so it failed on an assertion. What the test checks didn't change.
  - During cycle 1's GREEN, Claude also wrote the "only pending" check that belonged to cycle 2. It noticed and took the check back out so cycle 2's RED was real.
  - The empty-search link first used `?{% querystring %}`, which would have made `??name=` because the tag adds its own `?`. It was switched to `urlencode` before any test ran.
  - The test that compares an approved figure tried to fetch a live exchange rate, and pytest-socket blocked it. `catalog` tests can't import `pricing` to save a rate, so that test moved to `collection/tests/test_suggested_figures.py`.
  - A no-JavaScript test counted `data-nojs-note` three times because the script's own selector matched. It now counts the attribute on the element. What the test checks didn't change.
  - In my browser check, the browser's suggestion list floated off to the left and didn't match the app's style. That's fixed with the dropdowns, and I confirmed it in the browser.

## 2026-12-05 — Phase 6: Collection, store fee warning, and log from estimate

### Prompts
1. `/implement @prd/shelfcheck.md @plans/shelfcheck.md implement phase 6. Show me the TDD candidates to approve first, then go through RED and GREEN without stopping unless something unexpected happens.`
2. Approved, both candidates and the template tag approach. It keeps my one way import rule in the Python code and keeps the fee warning logic in collection where the PRD puts it.

   Also make sure the normal tests cover:
   1. The Log purchase from this estimate button is hidden for visitors and when there's no exchange rate.
   2. If someone changes the prefill URL by hand, like a store that doesn't exist or a US store, the form handles it without crashing.
   3. Collection items: I can add a figure directly with no purchase, a file that isn't an image is rejected, and another collector gets a 404 on my item for detail, edit, and delete.
   4. Deleting a figure used by a collection item is blocked.
   5. The compare page shows only the store's warning, never any details from other collectors' purchases.
   6. seed_demo run twice stays the same.
3. While testing I noticed a gap: if a collector's figure isn't in the catalog, they can't compare it, report a price, or add it to their collection, because only the admin can add figures.

   Add a "Suggest a figure" feature:
   1. Logged in collectors can submit a figure with the name, series, type, manufacturer, release date, characters, and an optional photo.
   2. Suggested figures are saved as pending and stay hidden from the catalog, search, compare, price reports, purchases, and the collection form until the admin approves them.
   3. The admin can approve or reject suggestions with an admin action, and can filter by pending.
   4. Collectors can see their own pending suggestions and their status.
   5. Add a "Suggest a figure" link where it makes sense, like the catalog page when a search finds nothing and the add to collection form.
   6. Write tests for the pending rule, the approval, and that other collectors can't see someone else's pending suggestions.
   7. Add a row to the PRD's Scope Changes table explaining why.

   Also add it to plans/shelfcheck.md as a small extra phase between 6 and 7 so the plan matches what I built. Read CLAUDE.md, prd/shelfcheck.md, and plans/shelfcheck.md first. Show me the TDD candidates to approve first, then go through RED and GREEN without stopping unless something unexpected happens.
4. Yes, approve B, both candidates, and committing Phase 6 first. B is better because a pending suggestion can't leak into any page if it isn't a real figure yet, and the admin can fix typos before approving.

   Phase 6 passed in the browser. My Collection shows the delivered items with the From an order badge and Frieren Glasscape added directly. An item from an order links to its purchase and its figure picker is greyed out on edit. Adding a figure I own with my own photo shows the photo on the card, and a fake image file shows an error. Editing notes and removing an item both show success messages. On the compare page, picking Suruga-ya shows the fee warning without a reload, and switching to Doorzo hides it. Log purchase from this estimate opens the form with the figure, store, yen price, and estimated cost filled in. Changing store to 999999 in the URL loads the form with no store selected and no error. Logged out, the breakdown shows but the button is gone. With no exchange rate, the no-rate message shows and the button is hidden. Another user gets a 404 on my collection item URL.

   Add the Phase 6 section to docs/verification.md, write the PROMPTS.md log for Phase 6, and commit and push it with the message "Phase 6: Collection, store fee warning, and log from estimate". Then start the suggest a figure feature.

### Summary
- **Outcome:** Built Phase 6.
  - **Store fee warning (BR13):** `has_fee_warning()` in `collection/services.py` is a pure function over (order date, estimated, actual) triples. It skips purchases with no actual cost, keeps the 10 newest by order date, and flags at 3 or more over estimate (BR12). `store_has_fee_warning(store)` feeds it every collector's purchases for that store and returns only the flag.
  - **Compare page:** the fee warning reaches it through a `collection_tags` template tag (`{% store_fee_warning store as fee_warning %}`), so no `pricing` Python file imports `collection`. The warning shows as an alert in the HTMX partial and still shows when there's no exchange rate. The compare view now passes the chosen store on even without a rate.
  - **Log purchase from this estimate:** a button under the Japan breakdown, shown only to logged-in users and only when there's a breakdown (so it's hidden with no rate). It links to the purchase form with the figure, store, yen price, and estimated cost.
  - **Prefill:** `PurchaseForm.prefill()` checks each query value with its form field and the model's validators, and drops anything invalid (a missing or archived store, junk or zero prices). It also drops the yen price for a US store. The form stays unbound, so no errors show.
  - **Collection pages:** list (card grid), add, view, edit, and remove at `/collection/…`, all looked up through the collector's own items so anyone else gets a 404. The photo falls back from the collector's own photo to the figure's photo to the placeholder. An item from a delivered order links to its purchase and can't change its figure. Archived figures aren't offered. "My Collection" is in the navbar, and a delivered purchase links to its item.
  - **Seed:** three delivered Suruga-ya orders that came in more than 10% over the estimate, so Suruga-ya is the one flagged store, and Frieren Glasscape added directly to the collection.
  - **TDD:** two behaviors went RED then GREEN: the fee warning rule, and the purchase form prefilled from the estimate.
  - **Tests:** 362 tests pass, Ruff is clean, and there are no missing migrations. New tests cover the BR13 edge cases, prefill with hand-edited URLs, the collection pages and their access rules, the compare page button and warning, and a `test_import_rule.py` that fails if `catalog` or `pricing` code imports a downstream app.
- **Deviations:**
  - The plan said the compare page shows the fee warning, but the compare page is in `pricing`, which can't import `collection`. Claude raised this before starting and recommended a template tag over moving the logic into `pricing`. I approved it.
  - I approved both TDD candidates and added six normal test areas to cover.
  - Claude added the import-rule test without being asked.
  - Prompt 3 asked for a new "Suggest a figure" feature after my browser testing. It isn't part of Phase 6. Claude proposed storing suggestions as a separate `FigureSuggestion` model instead of a pending flag on `Figure`, and I chose that. The feature gets its own log entry when it's done.
- **Sideways:**
  - A prefill test caught a real gap: the form field's `clean()` doesn't run the model's validators, so a hand-typed `yen_price=0` was prefilled. `prefill()` now runs the model validators too.
  - Two checks in the "only the flag" test matched things they shouldn't: the footer's "figure collectors" text and the navbar's "My Purchases" link. They were narrowed to the username in tags and links to a specific purchase. What the test checks didn't change.
  - One shell edit dropped the backslash in a regex (`d+` instead of `\d+`), which made that check too weak. Claude caught it in the output and fixed it with a direct edit.
  - A Python edit script failed at first because `python` isn't on PATH. It was rerun with `uv run python`.

## 2026-12-05 — Phase 5: Purchases and order status

### Prompts
1. `/implement @prd/shelfcheck.md @plans/shelfcheck.md implement phase 5. Show me the TDD candidates to approve first, then go through RED and GREEN without stopping unless something unexpected happens.`
2. Approved, all three. Also make sure the normal tests cover:
   1. A preorder can't move to Shipped before the figure's release date, but can on or after it.
   2. Cancel only works from Ordered, and Delivered and Cancelled can't change at all.
   3. Over estimate: exactly 10% over shows no badge, just above 10% shows the badge, and no actual cost shows no badge.
   4. Editing a Japan purchase later doesn't re-lock the rates with the new exchange rate.
   5. The status can't be changed through the edit form, even if someone sends a status value in the POST.
   6. A Japan purchase needs a yen price, and can't be saved when there's no exchange rate.
   7. Another collector gets a 404 on my purchase for detail, edit, delete, advance, and cancel, and advance and cancel reject GET.
   8. Deleting a figure or store used by a purchase is blocked.
   9. seed_demo run twice doesn't duplicate purchases or collection items.
3. Verified in the browser. My Purchases shows in the navbar with colored status badges, the Preorder badge on Maomao, and the Over estimate badge on the Reimu order. A GameStop order went from Ordered to Shipped to Delivered without customs, showed the added to your collection message, and the item showed up in the admin. A Doorzo order without a yen price showed an error, and with ¥19,800 it locked 1 ¥ = $0.0062093 and 12.5%. I added a 20% import rate in the admin and the order still showed 12.5%, then I deleted the 20% rate. The shipped Natsuki order has no Cancel button, and shipping a preorder before its release date showed the preorder error. An actual cost of $110.00 on a $100 estimate shows no badge and $110.01 shows Over estimate. Another user gets a 404 on my purchase URL, and deleting Sideshow in the admin is blocked.

   Two fixes:
   1. In the purchase list, the placeholder for figures with no photo doesn't fit the small thumbnail. The ring is too big and the type and "No photo yet" text spill out below it, like on the Ichiban Kuji Jinshi Prize B and Maomao rows. Make a small version for thumbnails that fits the box like the photos do, just the icon in the type's color without the text.
   2. When I log a Japan purchase directly, I have to type the estimated USD cost myself even though I already entered the yen price. If the estimated cost is left blank on a Japan purchase, calculate it from the yen price, the store's fees and default shipping, and the locked rates using the same landed cost formula. US purchases still need the estimate typed in.

   Add the Phase 5 section to docs/verification.md, write the PROMPTS.md log, and after it's saved, commit and push with the message "Phase 5: Purchases and order status".
4. I checked both fixes in the browser. The Jinshi and Maomao rows in My Purchases now show the small icon that fits the box, a Doorzo order at ¥19,800 with no estimate came out to $177.43, which matches the compare page, and a GameStop order with no estimate shows the error asking for the US dollar cost. Keep the Scope Changes row. Add these checks to the Phase 5 section in docs/verification.md, update the PROMPTS.md log, and commit and push with the message "Phase 5: Browser checks for thumbnail and estimate fixes".

### Summary
- **Outcome:** Built Phase 5.
  - **Purchase model** (`collection`): collector, figure, store, order date, preorder flag, status, yen price (Japan only), estimated and actual cost in USD, and locked exchange and import rates. Figure and store use `PROTECT`.
  - **CollectionItem model:** collector, figure (`PROTECT`), an optional one-to-one link to a purchase, date added, an optional photo, and notes. Deleting a delivered purchase keeps the item and just clears its purchase link. Collector pages for items come in Phase 6; for now they're in the admin.
  - **Status rules (BR7–BR10):** `advance_to()` follows an `ADVANCE_MOVES` table (Ordered → Shipped, Shipped → In customs or Delivered, In customs → Delivered). `cancel()` works only from Ordered. A preorder can't ship before the figure's release date. Reaching Delivered creates exactly one collection item in the same transaction. Status isn't a form field and is read-only in the admin.
  - **Locked rates (BR11):** `Purchase.clean()` copies the current exchange rate and import rate onto a Japan purchase only while those fields are empty, so later edits never re-lock them. US purchases clear the yen price and both rates. With no exchange rate or no import rate, a Japan purchase can't be saved and the form says why.
  - **Calculated estimate (from the browser check):** a Japan purchase with a blank estimate gets the BR1 landed cost total, worked out from the yen price, the store's fees and default shipping, and its locked rates. US purchases still need the estimate typed in. Migration `collection/0002`.
  - **Over estimate (BR12):** `is_over_estimate()` service. Actual must be more than estimate × 1.10.
  - **Collector pages:** purchase list, detail, create, edit, and delete, plus POST-only advance and cancel. All of them look purchases up through the logged-in collector's own purchases, so anyone else gets a 404. The detail page shows buttons only for allowed next statuses. Rule errors show as messages and change nothing. "My Purchases" is in the navbar for logged-in users.
  - **UI:** colored status badges, Preorder and Over estimate badges, locked rates on the detail page, and a compact icon-only placeholder for list thumbnails (from the browser check).
  - **Shared form styling:** the DaisyUI inline error styling moved from `PriceReportForm` into a `DaisyErrorsMixin` used by both forms.
  - **Admin:** Purchases (search, filters, Over estimate column, status and locked rates read-only) and Collection items.
  - **Seed:** six demo purchases for the demo collector, one in every status: a US order delivered without customs, a delivered Japan order that's over estimate, In customs, Shipped, an Ordered preorder, and a Cancelled order. Status changes go through the model methods, so delivered orders get their collection items. Reruns skip existing purchases.
  - **TDD:** three behaviors went RED then GREEN: only the BR7 table's moves are allowed (tested over every possible move), delivery creates exactly one collection item, and Japan purchases lock the rates once while US purchases leave them empty.
  - **Tests:** 322 tests pass, Ruff is clean, and there are no missing migrations. `docs/verification.md` has the Phase 5 checks, and the PRD has a new Scope Changes row for the calculated estimate.
- **Deviations:**
  - I approved all three TDD candidates as proposed and added a list of 9 normal tests to cover.
  - Claude made a few choices the plan didn't spell out: a visitor who opens advance or cancel is sent to login first (a logged-in GET gets 405), deleting a delivered purchase keeps the collection item, and the error styling became a shared mixin.
  - After the browser check I asked for two changes: a compact thumbnail placeholder, and calculating the estimate for Japan purchases when it's left blank. The second one is a scope change. Claude added the PRD Scope Changes row without being asked, and I chose to keep it.
- **Sideways:**
  - The delivery test's first RED failed with `DoesNotExist` from `.get()` instead of an assertion. Claude added a count assert so it failed on an assertion. What the test checks didn't change.
  - A shell command started with a stray `cat >` that waited on input, so it hung and was moved to the background. Nothing had been applied. Claude stopped it and reran the seed changes from a script file.
  - One access test sent a POST to the purchase detail page, which only allows GET, so it got 405 instead of 404. The test was wrong, not the code: it now uses GET for the detail page and POST for the others.
  - In my browser check, the full-size placeholder didn't fit the purchase list thumbnails. That's fixed with the compact version, and I confirmed both fixes in the browser afterward (checks 13–15 in `docs/verification.md`).

## 2026-12-05 — Phase 4: Exchange rate and live compare page

### Prompts
1. `/implement @prd/shelfcheck.md @plans/shelfcheck.md implement phase 4. Show me the TDD candidates to approve first, then go through RED and GREEN without stopping unless something unexpected happens.`
2. Approved, all three. For the landed cost tests, also add one using the worked example from research.md Appendix B: ¥19,800 at a rate of 0.0062093, no proxy fee, ¥5,990 shipping, and a 12.5% import rate should come out to about $175.50.

   Also make sure the normal tests cover:
   1. The current import rate ignores rows with an effective date in the future.
   2. The compare page saves nothing to the database.
   3. A yen price of 0, a negative number, or letters shows an error instead of crashing.
   4. Only Japan stores that aren't archived show up in the store list.
   5. The cheaper verdict works both ways, US cheaper and Japan cheaper, and there's no verdict when the figure has no US reports.
   6. The stale rate warning shows when the fetch fails, and the no rate message shows when there's no rate at all.
   7. The fetch uses a timeout and parses the rate as a Decimal.
   8. seed_demo run twice adds at most one manual rate.
3. Verified in the browser. From a figure page, Compare costs opens the compare page, and the breakdown updates as I type without reloading. Switching to Doorzo shows the ¥300 + 0% proxy fee, and a shipping override shows as "your quote". With AmiAmi and ¥19,800, the Japan total is $175.57, which adds up line by line, and it's cheaper than the $190.00 US price, so the Japan card has the green border and "Cheaper by $14.43". The rate line reads 1 ¥ = $0.0062093 as of Dec 4, 2026. 0, -5, and abc all show errors, and a figure with no reports has no verdict.

   fetch_rate saved a new rate, but the date stayed Dec 4 because the ECB doesn't publish on weekends. With Wi-Fi off, it showed a clear error instead of crashing. With Wi-Fi off and the newest rate set to two days old, the page showed the stale rate warning. With Wi-Fi on, deleting every rate made the page fetch a new one automatically. With Wi-Fi off, deleting every rate showed the no-rate message on the Japan card and the catalog still worked. With JavaScript off, clicking Compare reloads the full page with the breakdown.

   Add the Phase 4 section to docs/verification.md, write the PROMPTS.md log, and after it's saved, commit and push with the message "Phase 4: Exchange rate and live compare page".

### Summary
- **Outcome:** Built Phase 4.
  - **ExchangeRate model** (`pricing`): rate (`max_digits=12, decimal_places=8`, must be above 0), rate date, fetched at, and source (API or manual). One row per fetch, and the newest fetched row is current.
  - **Fetch:** `fetch_frankfurter_rate()` is the single network call. It calls `https://api.frankfurter.dev/v1/latest?base=JPY&symbols=USD` with a 5-second timeout and parses the JSON with `Decimal`. A bad reply (HTTP error, not JSON, a missing or zero rate, a bad date) raises an error that the caller catches.
  - **Current rate (BR15):** `get_current_rate()` uses the newest saved rate if it's under 24 hours old. Otherwise it fetches and saves a new row. If the fetch fails, it falls back to the last saved rate marked stale, or to no rate when nothing is saved.
  - **Import rate (BR16):** `ImportRate.current()` returns the newest rate dated on or before today, so a future-dated row waits for its day.
  - **Landed cost (BR1):** `landed_cost()` returns every line item. The import fee is on the figure price only. Each line is rounded to cents, and the total is the sum of the rounded lines, so the breakdown always adds up on screen. The Appendix B example comes out to exactly $175.50.
  - **Compare page** at `/figures/<pk>/compare/`: a GET form with a yen price, a non-archived Japan store, and an optional shipping override. It shows US price and Japan total cards. The cheaper card gets a green border and a "Cheaper by $X" badge, and the other is faded. Equal prices show "Same price". With no US reports there is no verdict. The page always shows the rate line ("1 ¥ = $0.0062093 as of Dec 4, 2026"), plus a stale-rate warning, a no-rate message, or a no-import-rate message when they apply. Bad input shows errors in the breakdown. The page saves nothing.
  - **HTMX:** the form uses `hx-get` with `input changed delay:300ms, change`. HTMX requests get only the `breakdown` partial (a Django 6 template partial), and `hx-push-url` keeps the inputs in the address bar. Without JavaScript the form works as a normal GET.
  - **Admin and command:** an Exchange rates admin for adding manual rates (staff only), and `manage.py fetch_rate` to fetch and save a rate on demand.
  - **Seed:** `seed_demo` adds the manual rate 0.0062093 dated 2026-12-04, but only when no rate is saved.
  - **Formatting:** new `yen` (`¥19,800`) and `percent` (`12.5%`) template filters. The percent filter avoids `Decimal("10.00").normalize()` showing as `1E+1`.
  - **Detail page:** a "Compare costs" button next to the typical price.
  - **TDD:** three behaviors went RED then GREEN: the itemized landed cost with the import fee on the figure price only, the failed-fetch fallback to the last saved rate marked stale, and the HTMX request getting only the breakdown partial.
  - **Tests:** 228 tests pass, Ruff is clean, and there are no missing migrations. `docs/verification.md` has the Phase 4 checks.
- **Deviations:**
  - I approved all three TDD candidates as proposed, and added the Appendix B worked example plus a list of normal tests to cover.
  - The research says "about $175.50". Claude chose to round each line to cents and add up the rounded lines, which makes it exactly $175.50 and keeps the on-screen breakdown adding up. Without that, the total would round to $175.51.
  - Claude added a few things the plan didn't list: a message when no import rate is in effect, a "Same price" state, `hx-push-url`, and the `yen` and `percent` filters.
- **Sideways:**
  - `python` isn't on PATH in this shell, so a first edit script didn't run. The landed-cost GREEN step was redone with the Edit tool, and later commands used `uv run python`.
  - Claude's first draft of the `fetch_rate` command had a leftover `if False` branch. It was rewritten cleanly before any test ran.
  - One compare test failed because it looked for "can't" in the HTML, where the apostrophe is escaped. The test was changed to match "be negative". Only the matched text changed, not what the test checks.
  - A shell smoke check failed on a regex inside a bash string and was rerun from a script file.
  - In my browser check, Frieren's Japan total was $175.57, not $175.50. That's expected: AmiAmi's seeded shipping is ¥6,000, while Appendix B uses ¥5,990. The US price was $190.00 because of my own Phase 3 reports.
  - `fetch_rate` kept the Dec 4 date because the ECB doesn't publish on weekends. That's expected, not a bug.

## 2026-12-05 — Phase 3: Price reports, typical price, and markup flag

### Prompts
1. `/implement @prd/shelfcheck.md @plans/shelfcheck.md implement phase 3. Show me the TDD candidates to approve first, then go through RED and GREEN without stopping unless something unexpected happens.`
2. Approved, all three. Also make sure the normal tests cover:
   1. A visitor who opens the report form gets sent to login and comes back to the form after.
   2. Another collector gets a 404 when they try to edit or delete my report, and I can edit and delete my own.
   3. The report form only lists US stores that aren't archived, and rejects $0, negative prices, and dates in the future.
   4. Deleting a store or figure that has reports is blocked.
   5. The figure page and catalog cards show "based on N reports".
   6. When two reports have the same date seen, the window still picks the right 10 every time.
   7. seed_demo run twice doesn't duplicate reports.
3. Verified in the browser. A visitor clicking Report a price goes to login and comes back to the form, the store list only has US stores, $0 and -5 show errors, and future dates are greyed out in the date picker so the browser blocks them. I predicted the typical price before each change and they all matched: adding a $190 report made it $185.00 based on 8 reports, editing it to $200 made it $190.00, and deleting the $18 report made it $200.00 based on 7. The $1,800 report has the Marked up badge and the $224.99 reports don't. A second account sees no Edit or Delete buttons and gets a 404 on another user's edit URL. In the admin, the $1,800 report shows a green check under Marked up, not a red X like your checklist said, which is correct. Deleting it made the typical price $190.00 based on 6 reports. Deleting Sideshow and the Frieren figure is blocked, and sorting by typical price keeps unpriced figures last both ways.

   One small fix: prices over $999 show without a comma, like $1800.00. Show them as $1,800.00 everywhere prices appear.

   Add the Phase 3 section to docs/verification.md, write the PROMPTS.md log, and after it's saved, commit and push with the message "Phase 3: Price reports, typical price, and markup flag".

### Summary
- **Outcome:** Built Phase 3.
  - **PriceReport model** (`pricing`): figure, US store, reporter, price in USD, date seen, and created at. The figure and store use `PROTECT`, so neither can be deleted while reports use it. Validation rejects a Japan store, a price of $0 or less, and a date seen after today.
  - **Typical price:** the median of the 10 most recent reports by date seen, rounded half-up to cents. It's stored on `Figure.typical_price` along with a new `Figure.report_count`, and recalculated by save/delete signals, so edits, deletes, and the admin's bulk delete all update it. Ties on the same date seen go to the report entered later.
  - **Markup flag:** a live `PriceReport.is_marked_up` property. A report is flagged at 25% or more over the typical price once the figure has 3 or more reports.
  - **Constants:** every BR18 constant is in `pricing/constants.py`.
  - **Collector pages:** report create, edit, and delete pages. Edit and delete look reports up through the logged-in collector's own reports, so anyone else gets a 404. The form only offers US stores that aren't archived, and an archived figure takes no new reports.
  - **Detail page:** a "Report a price" button and the list of reports, newest first, with a "Marked up" badge. Your own reports show a "Your report" badge with Edit and Delete. Cards and the detail page show "based on N reports".
  - **Admin:** a Price reports admin with search, filters, and a "Marked up" column. Its store choices are limited to US stores.
  - **Seed:** `seed_demo` adds the demo collector (`demo` / `shelfcheck-demo`) and the research reports for Frieren 1/7: Sideshow $180 and Crunchyroll $224.99 (real), and the $1,800 and $18 typos (labeled fabricated). It also adds 4 demo reports on other figures so the price sort has something to order.
  - **Price format:** a `usd` filter shows every price as `$1,800.00`, on the site and in the admin.
  - **TDD:** three behaviors went RED then GREEN: the typical price is the median of the 10 most recent reports by date seen, the markup flag's 25% and 3-report boundaries, and the stored typical price following every add, edit, delete, and bulk delete.
  - **Tests:** 150 tests pass, and Ruff is clean. `docs/verification.md` has the Phase 3 checks.
- **Deviations:**
  - I approved all three TDD candidates as proposed, and added a list of normal tests to cover.
  - `Figure.report_count` wasn't in the plan. Claude stored it so the catalog cards can show "based on N reports" without `catalog` importing from `pricing`.
  - Claude decided the report list shows no usernames, only "Your report" on your own reports, and that editing a report keeps its store as a choice even if that store was archived later.
  - The thousands-comma fix was my addition after the browser check.
- **Sideways:**
  - Claude ran `migrate` before regenerating the migrations in dependency order, so my local database recorded an outdated pricing migration. Claude dropped the new table, which was empty, removed that migration record, and migrated again.
  - Django 6.1 warned that `from_db()` must accept a `fetch_mode` argument. Fixed by passing through `**kwargs`.
  - Tailwind didn't pick up `select-error` because the class name was built from parts in Python. It now uses full class names.
  - Claude's browser checklist said the $1,800 report would show a red ✗ under "Marked up" in the admin. It actually shows a green check, which is correct. I caught it.
  - During the comma fix, the new test first failed because the test was wrong: `client` and `admin_client` were the same client, so the admin was logged out. The admin got its own client. The test then caught a real miss, `PriceReport.__str__` (used in the admin's labels), which still showed `$1800.00`. That was fixed too.

## 2026-12-05 — Phase 2: Public catalog

### Prompts
1. `/implement @prd/shelfcheck.md @plans/shelfcheck.md implement phase 2. Show me the TDD candidates to approve first, then go through RED and GREEN without stopping unless something unexpected happens.`
2. Approved, all three. Also make sure the normal tests cover each filter on its own and combined with search, an unknown sort value or bad page number falling back to the default instead of crashing, the detail page showing all the figure's characters from the many to many, and a figure with no photo showing the placeholder.
3. Verified in the browser. The catalog grid, search and filters, sorting by release date both ways, pagination keeping my filters, bad page and sort values, the detail page with characters and the photo placeholder, archived figures and series being hidden, and login and logout landing on the catalog all work.

   Two changes:
   1. The empty "No photo yet" panels are really bright on the dark theme since most figures don't have photos. Replace them with a nicer placeholder that's dark and subtle, shows the figure's initials, and uses a different accent color for scale, prize, and Ichiban Kuji figures. Only use the light panel behind real photos.
   2. Add a few test photos so I can see how real photos look in the grid and on the detail page. Make about 5 simple original images with Pillow, like a colored background with a simple figure silhouette and the figure's name, and save them in a seed_photos folder in the repo. Make seed_demo attach them to matching figures and skip any that are missing. Label them as generated test images so it's clear they aren't real product photos.
4. Verified in the browser. The dark placeholders look good and nothing is bright anymore, the five generated test photos show on the light panel with the label, and the detail pages show both the photo and the larger placeholder. I removed the photo I uploaded in Phase 1 so the demo only uses the generated images.

   One change: the initials in the placeholder are a little confusing for figures since the name is already right under it. Replace the initials with a simple figure silhouette icon and the figure type, like "Scale figure", "Prize figure", or "Ichiban Kuji". Keep the different color for each type and keep "No photo yet" under it.
5. Verified in the browser. The silhouette placeholders show the right type and color for scale, prize, and Ichiban Kuji figures, the icon is clear at card size, the detail page shows the bigger version, and the five test photos still show on the light panel. Add the Phase 2 section to docs/verification.md, write the PROMPTS.md log, and after it's saved, commit and push with the message "Phase 2: Public catalog".

### Summary
- **Outcome:** Built Phase 2.
  - **Catalog list at `/`:** a grid of DaisyUI cards (photo or placeholder, name, series, typical price), 12 per page, with a bar for name search, series/type/manufacturer filters, and six sorts (name, release date, or typical price, each both ways). A `CatalogFilterForm` reads the query string, so an unknown sort, filter, or page value falls back instead of failing. Page links use Django's `{% querystring %}` tag, so filters survive paging. Archived figures are hidden, and archived series and manufacturers are left out of the dropdowns.
  - **Detail page at `/figures/<pk>/`:** the photo on the left; on the right, the type, manufacturer, every character, the release date, the typical price, and an empty "Price reports" section. Archived figures still load, with an "Archived" badge.
  - **Navbar and home:** the Phase 1 home page is gone. The logo, login, logout, and sign-up now go to the catalog, and a "Catalog" link is highlighted on the list and detail pages.
  - **Seed:** `seed_demo` adds 10 more figures and SEGA (15 figures, so the catalog has 2 pages), plus 5 generated test photos from `seed_photos/`. The photos are original Pillow drawings labeled "GENERATED TEST IMAGE", and `seed_photos/README.md` says they aren't product photos.
  - **Placeholder:** a dark, subtle panel with a figure silhouette and the type ("Scale figure", "Prize figure", "Ichiban Kuji") in blue, pink, or amber, with "No photo yet" below. The white panel is now only behind real photos.
  - **TDD:** three behaviors went RED then GREEN: unpriced figures sort last in both directions, page links keep the search, filters, and sort, and archived figures are hidden from browsing while their detail page still loads with a badge.
  - **Tests:** 91 tests pass, and Ruff is clean. `docs/verification.md` has the Phase 2 checks.
- **Deviations:**
  - I approved all three TDD candidates as proposed, and added a list of normal tests to cover.
  - Claude's first placeholder was the white panel with a photo icon. I asked for a dark one with initials and a color for each type, then replaced the initials with a silhouette and the type label because the name is already under the panel.
  - The generated test photos were my addition; the plan didn't have them.
  - Claude chose `primary`/`secondary`/`warning` for the type colors to keep `accent` for prices, and I kept that.
  - A page number past the end (`?page=999`), `0`, or a negative number shows the last page, following Django's paginator. Text like `abc` shows page 1. I didn't change it.
  - I didn't ask any follow-up questions.
- **Sideways:**
  - TDD cycle 2 only partly started RED: the page links already carried every parameter, so only the "page 2 is still filtered" half failed. Claude said so at the time.
  - The Phase 1 test that checked the feature points on the home page lost its home case, since the catalog replaced that page. So the count went from 40 to 39 before Phase 2's tests were added.
  - A character test failed because the default test series is also named "Frieren". That was a bug in the test, not the code; Claude changed the test to a different character name.
  - Claude's first smoke check script crashed, because `response.context` is only filled in under the test runner. Claude checked the HTML instead.
  - A grep for the new opacity classes showed 0 matches because of the shell escaping. A fixed-string search showed they were in the built CSS.
  - The `seed_demo` photo step copies files into `media/`, so Claude made every test use a temporary media folder before adding the photo tests.
  - The initials version had a rule that skipped "POP UP PARADE" and "Ichiban Kuji", but two figures still both showed "F". It was removed in the next round anyway.

## 2026-12-05 — Phase 1: Foundation, accounts, layout, and catalog admin

### Prompts
1. `/implement @prd/shelfcheck.md @plans/shelfcheck.md implement phase 1. Show me the TDD candidates to approve first, then go through RED and GREEN without stopping unless something unexpected happens.`
2. Approved, all three. Also make sure the normal tests cover that negative fees and rates are rejected, uploading a file that isn't an image is rejected, signing up creates the user and logs them in, logout only works with POST, and a logged in user who isn't staff gets sent to the admin login when they open /admin/.
3. (Sent too early by mistake.) I tested Phase 1 in the browser. Styling loads with no CDN, register, log out, and log in work, seed_demo doesn't duplicate anything with 8 stores and 5 figures, Doorzo won't save without shipping and a US store saves without fees, photo upload works and rejects a fake image, archive selected works, and a non staff user gets blocked from the admin. I found a real bug with the percent fields. The Import rate and the store's Proxy percent take decimals, so 0.125 means 12.5%. But the field is called
4. Ignore my last message, I press sent too early while typing.

   I tested Phase 1 in the browser. Styling loads with no CDN, register, log out, and log in work, seed_demo doesn't duplicate anything with 8 stores and 5 figures, Doorzo won't save without shipping and a US store saves without fees, photo upload works and rejects a fake image, archive selected works, and a non staff user gets blocked from the admin.

   I found a real bug with the percent fields. The Import rate and the store's Proxy percent take decimals, so 0.125 means 12.5%. But the field is called "percent" and the list page shows 12.50%, so I typed 12.5 thinking it meant 12.5%. It saved with no error and the rate became 1250.00%. That would make every Japan estimate way too high and nobody would notice.

   Fix it so:
   1. The admin types percents as normal numbers like 12.5 for both the import rate and the proxy percent. Convert them for the math however makes sense.
   2. Reject anything over 100% so a typo like this can't save.
   3. Make the edit box and the list show the value the same way so they don't look different.
   4. Add tests that 12.5 entered in the admin means 12.5%, and that 150 is rejected.
   5. Update seed_demo so the import rate and fees still come out right.

   Also, the cupcake colors feel too bright overall. The username text in the welcome card is too light to read, and the red error alert on the login page is hard to read. Switch the theme to night and make sure all text has good contrast. Since most figure photos have white backgrounds, show photos on a light rounded panel inside the cards so they look clean on the dark theme.

   The collector side also feels too plain compared to the admin, which I like. Make it feel more like a real collector app:
   1. Navbar: add a small icon next to the ShelfCheck logo text and make the active page stand out.
   2. Login and sign up: put the form card next to a short panel that explains what ShelfCheck does, with three quick points like "Spot marked up prices", "See the real cost from Japan", and "Track your orders and collection". Keep the error alerts readable.
   3. Add a simple footer with the app name.
   4. Don't spend much on the home page since the catalog replaces it in Phase 2, but give it the same three points as small feature cards under the heading so it doesn't look empty.

   Keep using DaisyUI components and don't add any new libraries or CDN links.

   Update the PRD's theme choice and add the percent change to the Scope Changes table. Create docs/verification.md and log this phase's browser checks there, including the percent bug, what I saw, and what we changed.
5. Verified in the browser. The import rate shows 12.50 in the box and 12.50% in the list, 150 is rejected for both the import rate and the proxy fee, and the night theme looks good with readable text, alerts, and the bold username. The side panel on login and sign up, the navbar icon, the footer, and the home cards all look good. Fill in the re-check table, write the PROMPTS.md log, and after it's saved, commit and push with the message "Phase 1: Foundation, accounts, layout, and catalog admin".

### Summary
- **Outcome:** Built Phase 1.
  - **Tooling:** added django-tailwind-cli (DaisyUI plugin mode, own `css/source.css`) and pytest-socket (`--disable-socket`). Configured media and static files, the `America/Chicago` time zone, and the four apps.
  - **Catalog:** models with BR2/BR19 validation, plus a customized admin with list columns, filters, search, an "Archive selected" action, a Figure photo preview and character picker, and a Japan-only fee fieldset for stores.
  - **Accounts and layout:** sign-up that logs the user in, built-in login and POST logout, a base layout and home page.
  - **Seed:** an idempotent `seed_demo` with the research stores, import rate, and five figures.
  - **TDD:** three behaviors went RED then GREEN: a Japan store needs fees but a US store doesn't, "Archive selected" archives only the chosen rows, and `seed_demo` run twice keeps the same row counts.
  - **Tests:** 40 tests pass, and Ruff is clean.
  - **After the first browser check:**
    - Percents are now typed and stored as normal percents (0–100, two decimals), with a migration that converts existing rows.
    - The theme is now `night`, with a `photo-panel` style, a navbar icon and active-page highlight, a footer, a login/sign-up feature panel, and home feature cards.
    - The PRD (BR1, BR19, data models, UI, and two Scope Changes rows) and the plan's theme lines are updated, and `docs/verification.md` is new.
- **Deviations:**
  - I approved all three TDD candidates as proposed, and added a list of normal tests to cover.
  - Claude's design stored percents as fractions (0.125). My browser check showed that was a real usability bug, and I asked for normal percents capped at 100.
  - I rejected the PRD's `cupcake` theme (and its `winter` fallback) for `night`, and asked for more collector-app polish.
  - Claude also updated the plan's two `cupcake` mentions without being asked, and said so.
  - I didn't ask any follow-up questions.
- **Sideways:**
  - I sent a message too early, cut off mid-sentence. Claude asked me to finish it and guessed the percent bug correctly, but made no changes until I resent it.
  - Ruff's default rules flagged RUF012 on every Django admin and `Meta` list. Claude ignored that rule in `pyproject.toml`.
  - `ruff format` also reformatted the Python code blocks inside `docs/research.md`. Claude caught it in `git status`, reverted the file, and excluded `*.md` from Ruff.
  - Claude's `.gitignore` append was glued onto the last line (no trailing newline), which broke the `.claude/settings.local.json` rule. Caught in `git status` and fixed.
  - The first percent migration multiplied every row by 100, so my `1250%` typo row became 1250.00. That doesn't fit the new 0–100 field, and reading the row crashed. Claude rolled the migration back and changed the rule: values over 1 were already typed as percents, so they're kept. My row became 12.50%. There's a test for that rule.
  - The `photo-panel` style can't be seen yet: Tailwind only outputs it once a template uses it, which happens in Phase 2.
  - The re-check didn't separately confirm the proxy fee's display or the active-page highlight in the browser. Both are covered by automated tests, and `docs/verification.md` says so.

## 2026-12-05 — Initial CLAUDE.md

### Prompts
1. Create the initial CLAUDE.md for this project. Use the same structure as ../project-two-building-with-apis/CLAUDE.md.

   Keep it to about 20 to 30 lines. Include only:
   1. A one line project description.
   2. The approved tech stack and package manager.
   3. Project wide architecture decisions already in prd/shelfcheck.md and plans/shelfcheck.md, like one way imports between apps, calculations in services and state rules in model methods, owner scoped queries that return 404, Decimal for all money, and no test touching the network.
   4. Short pointers to the PRD, the plan, docs/decisions.md, docs/research.md, and the prototype instead of repeating their details.

   Don't add commands yet because the tooling isn't installed or verified.
   Don't predict project structure, paths, template conventions, or URLs that don't exist yet.
   Don't copy business rules, user stories, or phases into CLAUDE.md.
   Don't invent new conventions.
2. Keep the validation bullet, it's a real rule from my PRD. Append a session log to PROMPTS.md at the repo root, under today's date, newest entry at the top. Record every prompt I gave you this session, in order, including any corrections. End the entry with a short summary: the outcome, any places where I deviated from a recommended answer or asked follow-up questions, and anything that went sideways. After it's saved, commit and push with the message "Initial CLAUDE.md".

### Summary
- **Outcome:** Wrote `CLAUDE.md` (31 lines), using the project-two layout without a Commands section. It has a one-line description, the stack from `docs/proposal.md` and the PRD (uv, Django + SQLite, Tailwind + DaisyUI via django-tailwind-cli, django-htmx, Pillow, Requests, pytest + pytest-django + pytest-socket, Ruff), six architecture decisions, and pointers to the PRD, the plan, `docs/decisions.md`, `docs/research.md`, and `prototypes/README.md`.
- **Deviations:** I added a bullet that wasn't in the requested list: validation goes in model `clean()` or shared ModelForms so the admin and collector forms follow the same rules. I flagged it so it could be removed. The user kept it because it is a real rule from the PRD.
- **Sideways:** Nothing went wrong. The file came out one line over the 20 to 30 line target.

## 2026-12-05 — Phased implementation plan

### Prompts
1. `/prd-to-plan @prd/shelfcheck.md`

   I want around 6 phases. Here's roughly how I'm thinking about it, but tell me if the order should change:

   1. Project setup, accounts, base layout with the cupcake theme, and the catalog models with the Django admin and photo uploads.
   2. The public catalog list with search, filters, sorting, and pagination, plus the figure detail page.
   3. Price reports, the typical price, and the markup flag.
   4. The Frankfurter exchange rate, the landed cost formula, and the HTMX compare page.
   5. Purchases, order status rules, locked rates, the collection, and the store fee warning.
   6. Sample data, README, and final polish.

   Every phase should end with tests passing and a list of things I can check in the browser. Make sure no phase has links or buttons to pages that don't exist yet, so nothing breaks when I test it.
2. 7 phases is fine but there some things I want to change.

   1. Number the phases 1 through 7 instead of 5a and 5b, so my implement commands and commit messages stay simple.
   2. Each phase should write the access rule tests for the pages it adds, like the 404 for another collector's purchase in the purchases phase. Phase 7 can do a final check, but I don't want access tests saved for the end.
   3. Make the seed command safe to run more than once so it doesn't create duplicates, since I'll rerun it after each phase.

   Go ahead and write plans/shelfcheck.md with these changes.
3. Append a session log to PROMPTS.md at the repo root, under today's date, newest entry at the top. Record every prompt I gave you this session, in order, including any corrections. End the entry with a short summary: the outcome, any places where I deviated from a recommended answer or asked follow-up questions, and anything that went sideways. After it's saved, commit and push with the message "Phased plan".

### Summary
- **Outcome:** Wrote `plans/shelfcheck.md` with 7 phases:
  1. Foundation: accounts, layout, and catalog admin
  2. Public catalog
  3. Price reports, typical price, and markup flag
  4. Exchange rate and live compare page
  5. Purchases and order status
  6. Collection, store fee warning, and log from estimate
  7. README, final access check, and polish

  The header lists the durable decisions:
  - an app-namespaced URL table with integer pks and the phase each page arrives in
  - models and `PROTECT` FKs
  - the one-way import rule, and the BR18 constants in one module in `pricing`
  - `America/Chicago` as the time zone
  - auth with a 404 for other collectors' records
  - a navbar rule that adds each link only in the phase that builds its page
  - an idempotent `seed_demo` command in the `collection` app, extended every phase

  Every phase ends with tests, `ruff check`, and `ruff format --check` passing, plus browser checks.
- **Deviations:**
  - Claude recommended three changes to my order, and I accepted all of them: start the seed data in Phase 1 instead of saving it for the end, split my Phase 5 into purchases and collection, and add a simple home page to Phase 1.
  - I accepted 7 phases, but asked to number them 1–7 instead of Claude's 5a/5b.
  - Claude's draft saved a "full access-rule test sweep" for the last phase. I changed that so each phase writes the access tests for its own pages, and Phase 7 only checks for gaps.
  - I added that the seed command must be safe to rerun; Claude's draft didn't say so.
  - I didn't ask any follow-up questions.
- **Sideways:**
  - Nothing broke.
  - Claude made several choices while writing the plan without asking first, then listed them afterward for me to review:
    - moving the automatic collection-on-delivery (story 38) into Phase 5
    - keeping detail pages for archived figures working, with a badge
    - setting the time zone to America/Chicago
    - blocking Japan-store purchases when no exchange rate exists
    - creating all four apps in Phase 1 so the seed command can live in `collection`
  - The plan also names the `seed_demo` command and the URL names, even though the skill says to avoid implementation names the PRD doesn't set. They were kept because I'll be typing them every phase.

## 2026-12-05 — PRD for ShelfCheck

### Prompts
1. `/to-prd` Write the PRD for ShelfCheck in prd/shelfcheck.md. Use docs/proposal.md, docs/decisions.md, docs/research.md, and the Decision section in prototypes/README.md. My professor already approved the proposal, so don't change the main idea.

   Make sure the PRD has:
   1. The problem, the users, and the main workflows from my proposal.
   2. Every business rule numbered like BR1, BR2, with the exact formula and numbers from decisions.md. That includes the landed cost formula, the median of the last 10 reports, the 25% markup flag after 3 reports, order status only moving forward, the preorder rule, adding to the collection on delivery, locked rates, the store fee warning, and the archive rule.
   3. The access rules for visitors, collectors, and the admin.
   4. The data models with their relationships, including the one to many and many to many ones.
   5. My three extra features: the Frankfurter exchange rate, photo uploads, and HTMX on the compare page.
   6. What's out of scope.
   7. An empty Scope Changes section at the bottom so I can log changes as I build.
   8. A short UI section. I want it to look clean and modern with DaisyUI. Show figures as cards with their photo, name, series, and typical price. On the compare page, put the US price and the Japan total side by side and make it obvious which one is cheaper. Use a theme that feels like a collector app, not a plain admin page. Keep the layout simple so it works on a laptop screen.
2. This looks good but I have a few answers for the details you filled in:

   1. US purchases don't need locked rates since they're already in USD and don't have an import fee. Leave the exchange rate and import rate empty for purchases from US stores, and only lock them for Japan stores.
   2. Editing reports, using the typical price as the US price on the compare page, cancelling only while Ordered, and the 404 for other collectors' records are all fine. Keep those.
   3. Keep the cupcake theme. Most figure photos have white backgrounds from store pages, so a light theme will look cleaner than a dark one. I might switch to winter later once I see it in the browser.
   4. For the rubric question, the Django admin is fine for the catalog because my collector pages already have full create, view, update, and delete with my own forms for price reports, purchases, and the collection. Mark that one as settled.

   Update the PRD with these. Then append a session log to PROMPTS.md at the repo root, under today's date, newest entry at the top. Record every prompt I gave you this session, in order, including any corrections. End the entry with a short summary: the outcome, any places where I deviated from a recommended answer or asked follow-up questions, and anything that went sideways. After it's saved, commit and push with the message "PRD".

### Summary
- **Outcome:** Wrote `prd/shelfcheck.md` from the proposal, decisions, research, and the prototype Decision section, without changing the approved idea. It has:
  - the problem, a users table, and the five workflows
  - 53 user stories
  - business rules BR1–BR19 with the exact formulas and thresholds, plus a constants table
  - an access rules table
  - data models per app with a relationship summary (one to many, Figure ↔ Character many to many, optional Purchase → CollectionItem one to one)
  - the three extra features (Frankfurter v1 ECB rate, photo uploads, HTMX compare with Django 6 partials)
  - a UI section using the DaisyUI `cupcake` theme, figure cards, and side-by-side US vs. Japan cards with a "Cheaper by $X" badge
  - testing, out of scope, further notes, and an empty Scope Changes table

  After my answers, the PRD now says locked rates apply only to Japan-store purchases (US purchases leave both rate fields empty), keeps `cupcake` with `winter` as a possible switch, and marks the rubric question as settled.
- **Deviations:** Claude listed six details it filled in on its own. I changed one: Claude's draft locked the exchange and import rates on every purchase and said to decide on US purchases before building. I chose to leave them empty for US stores. I kept the rest (collectors editing their own reports, typical price as the US price on compare, cancel only while Ordered, 404 for other collectors' records, `cupcake`) and added `winter` as a possible later switch. I answered the open rubric question myself. No follow-up questions were asked.
- **Sideways:** Nothing broke. The skill said not to interview me, so Claude filled gaps in the docs with its own choices and listed them at the end for me to check instead of asking first. The first draft's BR11 said rates were copied on every purchase, while its notes said the US case was still open, so the PRD was a bit inconsistent until my answer fixed it.

## 2026-12-05 — Typical price prototype (mean vs. median)

### Prompts
1. `/prototype` I want to test how ShelfCheck should figure out a figure's typical price before I build it. Read docs/decisions.md and docs/research.md first.

   Make a small Python script in prototypes/typical_price.py that doesn't use Django. Use the price data from Appendix B in research.md, like the Frieren 1/7 at $180, the made up $1,800 and $18 typo prices, and the POP UP PARADE price change.

   For each set of prices, show me:
   1. The mean and the median.
   2. Which reports get flagged as marked up at 25% or more over each one.
   3. What happens when there are only 2 reports, since my flag needs at least 3.
   4. For the price change set, the median using all reports compared to only the last 10.

   Print the results in a clean table I can read in the terminal. Then write prototypes/README.md that explains what the prototype showed and leave a spot at the bottom for my decision.
2. Append a session log to PROMPTS.md at the repo root, under today's date, newest entry at the top. Record every prompt I gave you this session, in order, including any corrections. End the entry with a short summary: the outcome, any places where I deviated from a recommended answer or asked follow-up questions, and anything that went sideways. After it's saved, commit and push with the message "Prototype: typical price mean vs median".

### Summary
- **Outcome:** Built `prototypes/typical_price.py` (plain Python with `Decimal`, no Django; run with `uv run python prototypes/typical_price.py`) and `prototypes/README.md`. It tests four price sets: the real Frieren prices, Frieren with the $1,800 typo, Frieren with the $18 typo, and POP UP PARADE going from ¥3,900 to ¥4,800. Main findings:
  - The $1,800 typo pushed the mean from $198 to $465. The median only moved to $202.50.
  - The $18 typo pulled the mean down to $168, which wrongly flagged both real $224.99 reports. The median flagged nothing.
  - Crunchyroll's $224.99 is 24.99% over Sideshow's $180, one cent under the 25% line.
  - With 2 reports the median equals the mean, so the 3-report minimum is needed. Without it, $180 + $18 would flag the real $180 report.
  - After the price change, the median of all reports was still ¥3,900 after 7 reports at the new price. The median of the last 10 caught up after 6.

  I filled in the README's Decision section myself: keep the median, the last-10 window, the 25% threshold, and the 3-report minimum. I'll keep showing the typical price with "based on N reports" and won't flag prices far below typical. So `docs/decisions.md` §2 and §6 stay as written.
- **Deviations:** None. Claude's README recommended the median and the last-10 window, and left three open questions for me: whether to show the typical price with only 1–2 reports, whether to flag prices far below typical, and whether catching up after 6 reports is fast enough. I answered them in the Decision section. I didn't ask any follow-up questions.
- **Sideways:**
  - `/prototype` isn't an installed skill, so Claude treated it as a normal request.
  - Appendix B has only one or two real prices per figure, so Claude made up the number of reports and the dates in each set. POP UP PARADE is in yen because Appendix B has no US price for it. The $224.99 Crunchyroll price is still unverified.
  - The first run rounded $224.99 vs. $180 to "+25.0%" but didn't flag it, which looked like a contradiction. Claude switched the percentages to two decimals (+24.99%).
  - `ruff format` and `ruff check` flagged formatting and four `Decimal("...")` style issues. Claude fixed them with `ruff format` and `ruff check --fix`.
  - Claude's first edit to this log failed because the text it searched for didn't match, and Claude ran the commit and push in the same step without checking first. So commit `4a56f52` ("Prototype: typical price mean vs median") pushed only the prototype files. This log went up in a second commit.

## 2026-12-05 — Pre-build research (Frankfurter, prices, fees, duty, HTMX, Tailwind, mocking)

### Prompts
1. `/research` I need to research a few things before I build ShelfCheck. Read docs/proposal.md and docs/decisions.md first so you know what I decided in my grill session. Put everything in docs/research.md as a table with these columns: Question, Sources, Findings, and Decision. Use official sources for every claim so I can check them myself. Leave the Decision column empty because I want to fill that in on my own. Here's what I need to know:
   1. Frankfurter API. What's the exact request to get yen to USD, and should I use v1 or v2? Call it with curl so I can see the real JSON that comes back. Also tell me how often the rates update and if there are any rate limits.
   2. Real prices for 3 or 4 actual figures so I have realistic data for my prototype. I want one scale figure, one prize figure, and one Ichiban Kuji. Get US retail prices and Japan prices. Also include one price that looks like a typo and one figure where the price changed over time.
   3. What Doorzo, Suruga-ya, and AmiAmi usually charge for proxy or service fees and shipping from Japan to the US. I want realistic default numbers for my stores.
   4. What the current US import duty is on figures and toys from Japan, so I can set a default import rate.
   5. How HTMX works with Django when I want an input to send an hx-get request and get back part of a template. Do I need django-htmx for this or not?
   6. Whether I should use django-tailwind-cli like I did in my last project, or just use Tailwind and DaisyUI from a CDN since this app only runs locally.
   7. How to mock requests in pytest so none of my tests actually call the internet.
2. Append a session log to PROMPTS.md at the repo root, under today's date, newest entry at the top. Record every prompt I gave you this session, in order, including any corrections. End the entry with a short summary: the outcome, any places where I deviated from a recommended answer or asked follow-up questions, and anything that went sideways. After it's saved, commit and push with the message "Research findings".

### Summary
- **Outcome:** A background research agent wrote `docs/research.md`: one table (Question / Sources / Findings / Decision, with Decision left empty) plus appendices with the raw Frankfurter JSON, price data, and HTMX and pytest code examples. Main findings:
  - **Frankfurter:** use v1 `https://api.frankfurter.dev/v1/latest?base=JPY&symbols=USD`. The live call returned 0.0062093 USD per yen for 2026-12-04, so the example rate in `decisions.md` (0.00667) is out of date. Rates update around 16:00 CET on working days, with no API key and no daily cap.
  - **Import duty:** suggested default of 12.5% (heading 9503 is Free, plus the Section 301 top-up on Japanese goods). The $800 duty-free exemption is suspended.
  - **Shipping:** EMS default of about ¥6,000.
  - **HTMX:** django-htmx isn't needed; use Django 6 `{% partialdef %}` partials.
  - **Tailwind:** the CDN is for development only, and django-tailwind-cli needs `TAILWIND_CLI_DAISY_UI_SOURCE="plugin"` for DaisyUI.
  - **Mocking:** use the `responses` library (or `monkeypatch`) plus `pytest-socket`.
- **Deviations:** None. No recommendations were offered for me to accept or override, since I'll fill in the Decision column myself. No follow-up questions were asked.
- **Sideways:**
  - AmiAmi, Suruga-ya, BigBadToyStore, and Crunchyroll blocked automated requests (403), and Doorzo returned an empty page. Their fees and prices are missing or come only from search-result snippets, so I need to check them by hand in a browser.
  - Prize figures have no official Japanese price, and there's no official US price for an Ichiban Kuji prize.
  - Good Smile's own POP UP PARADE price-increase notice wasn't found; only the before and after product pages were checked.
  - The "typo" prices ($1,800 and $18) are made up and labelled that way.
  - The research doesn't confirm which Tailwind setup my last project used.

## 2026-12-05 — Grill-me session on open design decisions

### Prompts
1. `/grill-me read project-idea.md`
2. A, just the figure price
3. Option C is good
4. Option A but these fee fields only apply to Japan stores. US retail stores don't use them, since their price is already in USD.
5. Option c is good
6. B, median, but I still want to build the mean vs median prototype after research so the decision is backed by real test data.
7. C, most recent 10 by date seen
8. A, US stores only in USD
9. C, carry it over to the purchase form
10. B, customized Django admin
11. B, and also add the manage.py fetch_rate command so I can load a rate during setup and demos.
12. A, ExchangeRate model with one row per fetch
13. C, with the rate date and stale-rate warning
14. A, keep 25% and 3 reports as constants
15. Option A but for sorting the catalog by typical price, it's fine to save a typical_price field on Figure that gets recalculated whenever a report is added or deleted. The markup flag itself stays live.
16. B, show it with "based on N reports"
17. B, last 10 purchases with actual cost
18. B, the four apps
19. Option C is good
20. Yes, save it to docs/decisions.md
21. Append a session log to PROMPTS.md at the repo root, under today's date, newest entry at the top. Record every prompt I gave you this session, in order, including any corrections. End the entry with a short summary: the outcome, any places where I deviated from a recommended answer or asked follow-up questions, and anything that went sideways. After it's saved, commit and push with the message "Grill-me session and design decisions".

### Summary
- **Outcome:** Worked through all 7 open decisions from `project-idea.md` one question at a time (18 questions, including follow-ups). Decided: import fee is charged on the figure price in USD only, proxy fees are flat + percent, Japan fees and shipping are in yen, each Japan store has a default shipping amount the collector can override, typical price is the median of the last 10 reports by date seen, price reports are US/USD only, the compare page saves nothing but can carry its estimate over to the purchase form, catalog management uses a customized Django admin, the exchange rate is fetched when needed after 24 hours and saved in an `ExchangeRate` model (with a fallback message and manual rates), markup is 25% / 3 reports, the store fee warning is 3 of the last 10 purchases more than 10% over, there are four apps (`accounts`, `catalog`, `pricing`, `collection`), and calculations go in services while state rules go in model methods. The full summary is saved in `docs/decisions.md`.
- **Deviations:**
  - Q1c: accepted yen fees, but added that the fee fields only apply to Japan stores, not US retail stores (this led to the Store `region` field).
  - Q2a: accepted median only as tentative; it must be confirmed with a mean vs. median prototype on researched data.
  - Q5a: added a `manage.py fetch_rate` command on top of the recommended fetch-when-needed approach.
  - Q6b: kept the live markup flag, but added a saved `Figure.typical_price` field (recalculated when reports change) for sorting. Claude added "edited" reports to the recalculation triggers and recommended signals so that bulk deletes in the admin are covered.
  - Every other answer matched the recommendation.
- **Sideways:** Nothing major. The decisions are still open on three points: the median prototype, Frankfurter API research, and confirming that admin-only CRUD meets the rubric. A `/export` attempt was cancelled before the log was written.