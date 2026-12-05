# ShelfCheck

A local Django web app for US anime figure collectors to check fair US prices, compare the true cost of buying from Japan, and track purchases and their collection.

## Stack

- Python, managed with **uv** (package manager and runner)
- Django with a SQLite database
- Tailwind CSS + DaisyUI via `django-tailwind-cli` (served locally, no CDN)
- HTMX via `django-htmx` (served locally, no CDN)
- Pillow for photo uploads; Requests for the Frankfurter exchange rate API
- pytest + pytest-django, with pytest-socket blocking network access
- Ruff for linting and formatting

## Architecture decisions (from the PRD and plan)

- Apps are `accounts`, `catalog`, `pricing`, and `collection`. Imports go one way: `pricing` → `catalog`, and `collection` → `catalog` + `pricing`. `catalog` never imports from the others.
- Pure calculations are plain functions in each app's services module, testable without the database. State rules are model methods that raise `ValidationError`. If it changes or protects a model's state, it's a model method; if it's a calculation, it's a service function.
- Validation lives in model `clean()` or shared ModelForms, so the admin and collector forms enforce the same rules.
- Collector-owned objects are always looked up through a queryset filtered to `request.user`, so another collector's record returns a 404.
- All money and rates use `Decimal`, never float, including when parsing API JSON.
- No test touches the network. The exchange rate fetch is a single function so tests can mock it.

## References

- PRD: `prd/shelfcheck.md`
- Implementation plan: `plans/shelfcheck.md`
- Design decisions: `docs/decisions.md`
- Research (API, prices, fees): `docs/research.md`
- Typical price prototype and its Decision section: `prototypes/README.md`
