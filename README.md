# ShelfCheck

ShelfCheck is a local Django web app for US collectors of anime figures (scale figures, prize
figures, and Ichiban Kuji). US retail prices often look marked up next to Japanese stores, but
buying from Japan adds proxy fees, shipping, and import fees that only show up at checkout.
ShelfCheck helps a collector see what a fair US price is, what a figure really costs from Japan,
and which route is cheaper. It also tracks their orders and their collection.

## Main features

- **Catalog:** browse, search, filter (series, type, manufacturer), sort (name, release date,
  typical price), and page through figures shown as photo cards. No account needed.
- **Fair US price:** collectors report the US prices they see. Each figure's typical price is the
  median of its 10 most recent reports, shown with "based on N reports". Reports at least 25% above
  typical get a "Marked up" badge once a figure has 3 or more reports.
- **True Japan cost:** each figure has a compare page. Enter a yen price and pick a Japanese store
  to see an itemized landed cost (figure in USD, proxy fee, shipping, import fee) next to the US
  price, with the cheaper route highlighted. It updates live with HTMX and uses a live yen-to-USD
  rate from the [Frankfurter API](https://frankfurter.dev/), falling back to the last saved rate.
- **Purchases:** log orders and preorders, move them forward (Ordered → Shipped → In customs
  (optional) → Delivered, or Cancelled before shipping), and compare estimated and actual cost.
  Japan-store purchases lock in the exchange and import rates when they're logged. Stores that often
  charge more than estimated get a warning on the compare page.
- **Collection:** delivered orders are added automatically. Figures you already own can be added
  directly, with your own photo.
- **Suggest a figure:** collectors can suggest a figure that's missing from the catalog. The admin
  reviews it and approves it into the catalog or rejects it.
- **Admin:** a customized Django admin for the catalog, store fees, import rates, exchange rates,
  price reports, and suggestions, with an "Archive selected" action and delete protection for
  entries that collectors' records use.

Built with Django 6, SQLite, Tailwind CSS + DaisyUI (django-tailwind-cli), HTMX (django-htmx), and
Pillow. Everything is served locally, with no CDN.

## Setup (Windows PowerShell, fresh clone)

You need [uv](https://docs.astral.sh/uv/) and Git. uv installs the right Python version for you.

```powershell
git clone https://github.com/JBernal-cmd-code/shelfcheck.git
cd shelfcheck

# 1. Install dependencies (creates .venv)
uv sync

# 2. Local settings: copy the example, then put your own secret key in .env
Copy-Item .env.example .env
uv run python -c "from django.core.management.utils import get_random_secret_key as k; print(k())"
#    Paste the printed key into .env as DJANGO_SECRET_KEY=...

# 3. Create the database
uv run python manage.py migrate

# 4. Build the CSS (downloads the Tailwind CLI once, then works offline)
uv run python manage.py tailwind build

# 5. Create an admin account (you choose the username and password)
uv run python manage.py createsuperuser

# 6. Load demo data: stores, figures, price reports, purchases, and the demo collector
uv run python manage.py seed_demo

# 7. Fetch the live yen-to-USD exchange rate (needs internet; optional, see below)
uv run python manage.py fetch_rate

# 8. Start the app
uv run python manage.py runserver
```

Open <http://127.0.0.1:8000/>. The admin is at <http://127.0.0.1:8000/admin/>.

Notes:

- `seed_demo` is safe to run again. It never creates duplicates or overwrites photos you uploaded.
- `seed_demo` adds a manual exchange rate (¥1 = $0.0062093, Dec 4, 2026) only if no rate is saved,
  so the compare page works offline. `fetch_rate` saves a fresh rate from Frankfurter. If it fails,
  the app keeps using the last saved rate and shows a warning.
- While working on templates, `uv run python manage.py tailwind runserver` rebuilds the CSS on save
  and runs the server in one step.
- Keep `DJANGO_DEBUG=True` in `.env` for local use. Django's development server only serves the CSS
  and uploaded photos while debug is on.

## Running the tests and Ruff

```powershell
uv run pytest                 # whole test suite (network access is blocked by pytest-socket)
uv run ruff check .           # lint
uv run ruff format --check .  # formatting check (drop --check to apply formatting)
```

## Demo accounts

| Role | How to log in |
|---|---|
| Collector | Username `demo`, password `shelfcheck-demo` (created by `seed_demo`) |
| Admin | The account you made with `uv run python manage.py createsuperuser` |
| Visitor | No account. Just open the site. |

You can also register a new collector account from the **Register** link in the navbar.

## Demo walkthrough

1. **Browse the catalog (visitor).** Open `/`. Search "Frieren", filter by type or series, sort by
   typical price both ways (figures with no reports stay last), and page forward. The filters stay
   applied.
2. **Check a fair price (visitor).** Open **Frieren 1/7 Scale Figure**. The typical price shows
   "based on N reports", and the fabricated $1,800 report has a **Marked up** badge.
3. **Compare costs (visitor).** Click **Compare costs**. Type a yen price (for example 28000), and
   switch between Doorzo and AmiAmi. The breakdown updates without a reload, and the cheaper of
   "US price" and "Japan total" is highlighted. Pick **Suruga-ya** to see the store fee warning.
4. **Report a price (collector).** Click **Report a price**. You're sent to log in; use `demo` /
   `shelfcheck-demo` and you land back on the form. Only US stores are offered. Submit a price and
   watch the typical price update. Edit or delete your own report from the detail page.
5. **Log a purchase (collector).** On the compare page, click **Log purchase from this estimate**.
   The form is prefilled with the store, yen price, and estimate. Save it, then open
   **My Purchases** and move it forward: Shipped → (In customs) → Delivered. Try cancelling a shipped
   order to see the error. Enter an actual cost more than 10% over the estimate to see the
   **Over estimate** badge.
6. **Collection (collector).** Open **My Collection**. The delivered order is there. Click to add a
   figure you already own and upload your own photo.
7. **Suggest a figure (collector).** Search the catalog for a figure that isn't there and click
   **Suggest** in the empty result. The name is prefilled. Pick a series or choose "Other (type a new
   one)", submit, and see it as Pending under **My suggestions**. It doesn't show in the catalog.
8. **Admin.** Log in to `/admin/` with your superuser. Under Figure suggestions, filter to Pending,
   fix a typo, and use **Approve selected**. The figure joins the catalog and My suggestions shows
   it as Approved. You can also edit store fees, add an import rate with an effective date, add a
   manual exchange rate, delete a bad price report, and archive entries with **Archive selected**.

## Where the graded artifacts live

| Artifact | Location |
|---|---|
| Proposal | [`docs/proposal.md`](docs/proposal.md) |
| Research (API, prices, fees, import rates) | [`docs/research.md`](docs/research.md) |
| Design decisions | [`docs/decisions.md`](docs/decisions.md) |
| Prototype (typical price: mean vs. median) and its Decision section | [`prototypes/README.md`](prototypes/README.md), [`prototypes/typical_price.py`](prototypes/typical_price.py) |
| PRD | [`prd/shelfcheck.md`](prd/shelfcheck.md) |
| Implementation plan | [`plans/shelfcheck.md`](plans/shelfcheck.md) |
| Project instructions for Claude Code | [`CLAUDE.md`](CLAUDE.md) |
| AI usage log | [`PROMPTS.md`](PROMPTS.md) |
| Manual verification log | [`docs/verification.md`](docs/verification.md) |
| Reflection | [`REFLECTION.md`](REFLECTION.md) (added separately) |

## Notes

- **Seed photos are generated test images, not real product photos.** The images in `seed_photos/`
  are simple drawings made with Pillow and labeled "GENERATED TEST IMAGE". They only show what
  figures with photos look like. See [`seed_photos/README.md`](seed_photos/README.md).
- **Seed data is labeled by source.** Some prices come from research (for example, Frieren 1/7 at
  $180 and $224.99). The $1,800 and $18 reports are made-up typos for showing the markup flag and
  the median. Other values are demo data. The comments in `seed_demo.py` say which is which.

### Known limitations

- **Near-duplicate suggestions get through.** The suggestion duplicate check only catches the same
  name (ignoring case and extra spaces), so a typo like "Frieren 1/7 Scale Figur" is accepted as a
  new suggestion. The admin review catches it before anything reaches the catalog
  (`docs/verification.md`, Phase 6b).
- **Store fees aren't fully verified.** Doorzo, Suruga-ya, and AmiAmi blocked automated requests
  during research, so the seeded fees and the ¥6,000 default shipping come from search excerpts.
  Check them in a browser and update them in the admin.
- **The exchange rate can be a few days old.** Frankfurter uses European Central Bank rates, which
  update once per working day, so on weekends the rate date lags. The compare page always shows the
  rate's date.
- **The import fee is one percentage.** It doesn't use real tariff codes, carrier brokerage, or
  payment fees.
- **Local only.** ShelfCheck isn't set up for online deployment, and all prices are entered by hand.
