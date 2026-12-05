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