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