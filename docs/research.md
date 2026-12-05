# ShelfCheck Research

Researched on 2026-12-05 against primary sources (official docs, source repos, first-party APIs, government sites, and the stores' own pages). Each finding says whether I fetched the page myself or could not reach it. Fill in the **Decision** column.

Project context used: Django 6.1.4, django-htmx 1.29.0, requests 2.34.2, pytest 9.2.0 + pytest-django 4.14.0 (from `pyproject.toml` / `uv pip list`). Decisions referenced: `docs/decisions.md` §1 (landed cost), §2 (typical price), §5 (exchange rate).

| Question | Sources | Findings | Decision |
|---|---|---|---|
| **1a. Frankfurter: exact JPY → USD request, v1 vs v2** | [Frankfurter docs (v2)](https://frankfurter.dev/)<br>[Frankfurter v1 docs](https://frankfurter.dev/v1/)<br>[lineofflight/frankfurter (GitHub)](https://github.com/lineofflight/frankfurter)<br>Live API, see [Appendix A](#appendix-a-frankfurter-raw-responses) | **v2 is current. v1 is deprecated but still works.** v2 docs: *"The v1 API is deprecated in favor of v2, but remains available indefinitely."* The live v1 response also carries the headers `deprecation: @1779103800` (= 2026-05-18 11:30 UTC) and `link: <https://api.frankfurter.dev/v2/rates>; rel="successor-version"`.<br>**The old host redirects.** `api.frankfurter.app` now returns a 301 to `https://api.frankfurter.dev/v1/...`, so don't hard-code the `.app` host.<br>**v1 request:** `GET https://api.frankfurter.dev/v1/latest?base=JPY&symbols=USD`<br>→ `{"amount":1.0,"base":"JPY","date":"2026-12-04","rates":{"USD":0.0062093}}` (an object; the rate is at `rates.USD`). `?from=JPY&to=USD` gives the same result, but the v1 docs only document `base`/`symbols`.<br>**v2 single pair:** `GET https://api.frankfurter.dev/v2/rate/JPY/USD`<br>→ `{"date":"2026-12-06","base":"JPY","quote":"USD","rate":0.0062168}` (a flat object).<br>**v2 list:** `GET https://api.frankfurter.dev/v2/rates?base=JPY&quotes=USD&providers=ECB`<br>→ `[{"date":"2026-12-04","base":"JPY","quote":"USD","rate":0.0062093}]` (an **array** of rows).<br>**Shape difference:** v1 nests the rate as `rates.{CODE}`. v2 returns `rate` as a field, either in one object or in an array.<br>**Data source difference:** v1 *"serves European Central Bank data"*. v2 **blends** rates from 112 providers by default (*"By default, rates are blended across all providers"*). That's why the blended v2 rate (0.0062168, dated 2026-12-06) doesn't match ECB (0.0062093, dated 2026-12-04). The v2 docs advise filtering by one provider (`providers=ecb`) to get official reference rates.<br>**Numbers to store:** rates have 7 significant digits (0.0062093). A `DecimalField(max_digits=12, decimal_places=8)` is wide enough. Parse with `response.json(parse_float=Decimal)` so the value never goes through a float.<br>**Example in decisions.md is stale.** §5 shows "1 ¥ = $0.00667". Today's ECB rate is $0.0062093. | Use v1 latest with base=JPY and symbols=USD on the api.frankfurter.dev host. It only uses the ECB rate, the JSON is simple, and the docs say v1 stays up. I'll parse it with Decimal so the rate never turns into a float. |
| **1b. Frankfurter: update schedule and rate limits** | [Frankfurter v1 docs](https://frankfurter.dev/v1/)<br>[Frankfurter docs (v2)](https://frankfurter.dev/)<br>[v2 /providers](https://api.frankfurter.dev/v2/providers) | **v1 (ECB):** *"Fetch the latest working day's rates, updated daily around 16:00 CET."* On 2026-12-05 (a Saturday), `/v1/latest` returned `date: 2026-12-04` (Friday). Weekend and holiday requests return the last working day's rate, so `rate_date` can be up to about 3 days older than `fetched_at`.<br>**v2:** *"Rates update throughout the day… reference rates, published once or a few times a day by each source."*<br>**Rate limits:** *"Requests are rate-limited to prevent abuse, but there are no monthly or daily caps."* The docs don't publish a number. No API key is needed.<br>**Reliability:** the public API has no SLA, but the docs call it *"fine for production use if you cache responses"* and say *"Caching… is encouraged."* That fits the 24-hour saved-rate plan and the last-saved-rate fallback in decisions §5.<br>**Errors** come back as JSON, e.g. `{"status":422,"message":"invalid currency: ABC"}`.<br>**Response caching:** v1 sends `cache-control: public, max-age=86400`. | Keep my 24 hour saved rate since the ECB only updates once a working day and the docs say caching is encouraged. On weekends the rate date can be a few days old, so the breakdown will show the rate date and not just when it was fetched. |
| **2a. Realistic prices: scale figure** (Claynel *Frieren* 1/7, JAN 4571452943482, distributed by Good Smile) | [Good Smile product page](https://www.goodsmile.com/en/product/60897)<br>[Sideshow (US)](https://www.sideshow.com/collectibles/frieren-beyond-journeys-end-frieren-claynel-913355)<br>[Crunchyroll Store (US)](https://store.crunchyroll.com/products/frieren-beyond-journeys-end-frieren-17-scale-figure-4571452943482.html)<br>[BigBadToyStore](https://www.bigbadtoystore.com/Product/VariationDetails/275134) | **JP (verified, fetched):** Good Smile lists **¥19,800**, "[Available: 12/2024][Rerelease:09/2026]". Manufacturer: Claynel. The page warns the *"product price may be revised for future rerelease(s) due to fluctuations in raw material and logistics costs."*<br>**US (verified, fetched):** Sideshow lists **$180**, *Sold out*.<br>**US (NOT verified):** Crunchyroll Store, $224.99 per a search-engine excerpt. Direct fetches hit a TLS certificate error and then a bot wall.<br>**US (NOT verified):** BigBadToyStore returned 403.<br>**AmiAmi (NOT verified):** amiami.com and its item API returned Cloudflare 403. I couldn't confirm an AmiAmi item code or price.<br>Worked landed-cost example: [Appendix B](#appendix-b-price-data-for-the-prototype). | Use the Frieren 1/7 at ¥19,800 from Good Smile and $180 from Sideshow as my main prototype figure. Both prices were checked on the real pages. |
| **2b. Prize figure** (Banpresto *Frieren* Glasscape, JAN 4983164288964) | [Banpresto prize site](https://bsp-prize.jp/)<br>[Crunchyroll Store listing](https://store.crunchyroll.com/products/frieren-beyond-journeys-end-frieren-glasscape-prize-figure-4983164288964.html) | **JP: there's no official yen price.** Prize figures are arcade crane-game prizes. I fetched the official Banpresto prize site, and its listings show names and release dates but **no 価格 (price)**. Its own wording ties the line to game centers (*"ゲームセンターでしか手に入らない"*, about Banpre Kuji). A JPY price for a prize figure can only come from a reseller (AmiAmi, Suruga-ya), and both returned 403 to my fetches, so **no JP price was verified**.<br>**US (NOT verified):** Crunchyroll Store, $24.99 per a search excerpt. The page was blocked for me.<br>**Implication:** for prize figures, the "Japan price" in ShelfCheck will always be a reseller or second-hand price, not an MSRP. | Prize figures have no official Japan price, so the Japan price in ShelfCheck will always be a reseller price like Suruga-ya. I'll add a real prize figure price from Suruga-ya myself. |
| **2c. Ichiban Kuji prize** (『劇場版 薬屋のひとりごと 亡妃の秘宝』) | [1kuji.com product page](https://1kuji.com/products/kusuriya2) | **JP (verified, fetched):** *"1回800円(税10％込)"* (¥800 per draw including 10% tax). In stores from 2026-12-05; online from 2027-01-04 14:00. Prizes: A賞 猫猫 Dioramiquemaster (about 15 cm), B賞 壬氏 (about 16 cm), down to H賞, plus a ラストワン賞 (Last One prize) 猫猫 figure (about 18 cm).<br>**Price per draw vs. price per figure:** ¥800 buys one random draw, not a chosen figure. Getting a specific A prize from the secondary market costs far more. The proposal's "Japan price" for Kuji will be a reseller price unless you treat the per-draw price as the price.<br>**US (NOT found):** I found no official US retail page with a USD price for a Kuji prize. The only US prices I saw were eBay resale listings, which aren't a primary source. | ¥800 is the price of one random draw, not a specific figure. For Kuji I'll use the resale price of a specific prize since that's what a collector actually compares. |
| **2d. Typo-style outlier and price change over time** | [POP UP PARADE Reimu (2022/06)](https://www.goodsmile.info/en/product/12121/POP+UP+PARADE+Reimu+Hakurei.html)<br>[POP UP PARADE King Kazma (2022/11)](https://www.goodsmile.info/en/product/13004/)<br>[GSC notice 2025-11-07](https://www.goodsmile.com/en/news/6575)<br>[GSC notice 2026-03-06](https://www.goodsmile.com/en/news/6738)<br>[GSC notice 2026-06-23](https://www.goodsmile.com/en/news/6921) | **Typo outlier (FABRICATED, test data only):** take the verified Sideshow $180 and add or drop a digit: **$1,800.00** (extra 0) or **$18.00** (dropped 0). These aren't real listings; label them as fabricated in fixtures.<br>**Product price change (verified product pages; announcement not retrieved):** POP UP PARADE list price went from **¥3,900** (Reimu Hakurei, released 2022/06) to **¥4,800** (King Kazma, released 2022/11, preorders 2022-07-26 to 08-25). Good Smile's own increase notice (reportedly for items announced from 2022-04-19) was **not** found on goodsmile.info; only Toy-People (secondary) reports it.<br>**Fee change over time (verified official notices):** Good Smile Online Store US shipping went **$18 → $34** (from 2025-11-12, citing the US end of de minimis and Japan Post suspending US parcels), then **$34 → $52** (from 2026-03-18, *"rising costs of transportation"*), then **$52 → $46** (after 2026-06-24 maintenance). This is a clean real-world case for "Locked rates" and the store fee warning.<br>**Marketplace caveat:** marketplace and reseller prices change often. Note the date each price was seen. | Use the made up $1,800 and $18 as typo tests and label them as fake. Use the POP UP PARADE change from ¥3,900 to ¥4,800 for my price change test. The Good Smile shipping changes are a good real example of why I lock rates on purchases. |
| **3a. Doorzo fees and shipping** | [Doorzo Fee Structure](https://doorzo.com/introduction/371)<br>[Doorzo International Shipping](https://doorzo.com/introduction/438?lang=en)<br>[Doorzo destination guide](https://www.doorzo.com/en/article/detail/9062) | **NOT verified directly.** Doorzo's pages are a JavaScript app. WebFetch got 403, and curl got only the empty Nuxt shell. The numbers below come from **search-engine excerpts of Doorzo's own pages**, so recheck them in a browser:<br>• Two payments: (1) item + proxy fee + JP domestic shipping at checkout; (2) international shipping once the item reaches the Tokyo warehouse, based on actual weight.<br>• Proxy fee: **¥50–¥300 per item**.<br>• Carriers: Japan Post (EMS, ePacket Light, Air, Surface) at Japan Post's official rates, plus DHL / ECMS Air Parcel with handling fees **from ¥150**.<br>• Optional bubble wrap from ¥100 (under 2 kg).<br>• Packages declared over ¥200,000 can't ship.<br>• Duties are set by the destination's customs, not by Doorzo.<br>**Mapping to decisions §1:** `flat_fee_yen` ≈ ¥300 (high end, one item), `proxy_percent` = 0, shipping from the Japan Post table (3c). | Set Doorzo to a ¥300 flat fee with 0 percent for now. Those numbers came from search snippets, so I'll double check them in my browser. |
| **3b. Suruga-ya and AmiAmi fees and shipping** | [Suruga-ya English guide](https://www.suruga-ya.com/en/guide)<br>[AmiAmi English shipping](https://www.amiami.com/eng/s/shipping/) | **NOT verified.** Both official pages returned **HTTP 403 (Cloudflare)** to WebFetch and curl. The only English Suruga-ya shipping details I found (DHL/EMS/SAL, ¥900 handling) came from a third-party guide, which isn't a primary source, so I'm not using it.<br>**AmiAmi** is a direct store, so per decisions §1 its proxy fee is 0. Its shipping cost to the US still needs a manual check of the page above.<br>**Action:** open both pages in a normal browser and copy the numbers in by hand. | Both sites blocked the agent, so I'll get their fees and shipping from my browser myself. AmiAmi gets a proxy fee of 0 since it's a direct store. |
| **3c. Japan → US shipping baseline** (official carrier tables) | [Japan Post EMS Zone 4 (US) rates](https://www.post.japanpost.jp/send/oversea/charge/list-ems/zone4_en.html)<br>[Japan Post notice 2026-10-14 (JP)](https://www.post.japanpost.jp/service/send/oversea/information/2026/1014_01.html) | **EMS to the US (Zone 4 = "the U.S. (including Guam…)"), verified:** ≤500 g ¥3,900; ≤1.0 kg **¥5,300**; ≤1.25 kg **¥5,990**; ≤1.5 kg **¥6,600**; ≤1.75 kg ¥7,290; ≤2.0 kg ¥7,900; ≤3.0 kg ¥10,300. These include tentative surcharges.<br>**US mail acceptance (verified, 2026-10-14 notice):** from **2026-10-15**, nearly all Japanese post offices accept US-bound mail again. Items up to **US$2,500** need an advance electronic declaration and **prepaid duty (DDP)** through an approved provider (**Zonos** or **SafePackage**), which charges a fee. Items over $2,500 pay duty at the destination.<br>**Suggested defaults (1–1.5 kg boxed figure):** `shipping_yen` ≈ **¥6,000** (EMS 1.25 kg) for proxies and Suruga-ya. A typical 1/7 scale box is about 1–1.5 kg, but I have no primary source for that weight; it's an estimate. | Default Japan shipping is ¥6,000 based on EMS for a boxed figure around 1.25 kg. Collectors can change it on the compare page if they have a real quote. |
| **4. US import duty on figures from Japan (late 2026) and de minimis** | [HTS 9503.00.00 (USITC)](https://hts.usitc.gov/search?query=9503.00.00)<br>[HTS 9903.05.49 (USITC)](https://hts.usitc.gov/search?query=9903.05.49)<br>[USTR Section 301 forced-labor action (FR 2026-07-28, doc 2026-15181)](https://www.federalregister.gov/documents/2026/07/28/2026-15181/notice-of-actions-in-section-301-investigations-of-acts-policies-and-practices-of-various-economies)<br>[Presidential memorandum, doc 2026-15274](https://www.federalregister.gov/documents/2026/07/28/2026-15274/actions-by-the-united-states-in-the-investigations-under-section-301-of-the-trade-act-of-1974-of-the)<br>[USTR proposed action on Japan, doc 2026-24551 (2026-12-03)](https://www.federalregister.gov/documents/2026/12/03/2026-24551/notice-of-determination-and-request-for-comments-concerning-proposed-action-in-the-section-301)<br>[Learning Resources v. Trump (SCOTUS, 2026-02-20)](https://www.supremecourt.gov/opinions/25pdf/24-1287_4gcj.pdf)<br>[Section 122 proclamation (whitehouse.gov)](https://www.whitehouse.gov/presidential-actions/2026/02/imposing-a-temporary-import-surcharge-to-address-fundamental-international-payments-problems/)<br>[CBP de minimis rule, postal (FR 2026-12669)](https://www.federalregister.gov/documents/2026/06/24/2026-12669/indefinite-suspension-of-the-de-minimis-exemption-for-mail-shipments-and-new-postal-informal-entry)<br>[CBP de minimis rule, non-postal (FR 2026-12670)](https://www.federalregister.gov/documents/2026/06/24/2026-12670/indefinite-suspension-of-the-de-minimis-exemption-for-merchandise-arriving-through-all-modes-other)<br>[CBP compliance extension (FR 2026-21600)](https://www.federalregister.gov/documents/2026/10/22/2026-21600/indefinite-suspension-of-the-de-minimis-exemption-for-mail-shipments-and-new-postal-informal-entry) | **Base rate (HTS REST API, verified):** `9503.00.00` (*"…dolls, other toys; reduced-scale ("scale") models…"*) → General **Free**, Column 2 70%. I'm assuming figures classify here; I didn't check a CBP ruling for this exact product.<br>**History:**<br>• The 2025 IEEPA "reciprocal" tariffs (including the Japan deal, EO 14345) were struck down: SCOTUS held that *IEEPA does not authorize tariffs* (*Learning Resources v. Trump*, 2026-02-20).<br>• The replacement was a **10% Section 122 surcharge** from 2026-02-24 through **2026-07-24** (150-day limit), per the whitehouse.gov proclamation (verified).<br>**What applies now (verified, FR 2026-15181):** USTR's Section 301 "forced labor" action applies from **2026-07-24 12:01 a.m. ET**. For **Japan**: *"where such product's MFN tariff is less than 12.5 percent, the sum of the MFN tariff and the Section 301 tariff shall be 12.5 percent."* The HTS heading **9903.05.49** (Japan, column-1 rate < 12.5%) currently shows **12.5%**. No chapter 95 / heading 9503 exemption appears in the notice text. Since toys have a Free MFN rate, the **total is 12.5%**.<br>**Pending change (verified):** a USTR notice of 2026-12-03 proposes Section 301 "excess capacity" tariffs on Japan of **up to 15%** (or up to 20% if consultations fail), net of MFN and existing 301 tariffs. Comments are due 2027-01-05; hearings start 2027-01-25. Not in effect yet.<br>**De minimis (verified):** the $800 exemption is **suspended for all countries and all modes**. CBP interim final rules (FR 2026-06-24) make it indefinite for postal and non-postal shipments, effective **2026-07-24**, with a new postal informal-entry process up to **$2,500**. Some postal formal-entry compliance dates were moved to **2027-01-20** (FR 2026-10-22).<br>**Suggested default for `ImportRate`:** **12.5%**, effective **2026-07-24**, with a note that it may rise in 2027. Carriers and DDP providers add brokerage or disbursement fees on top. ShelfCheck charges the rate on the figure price only (decisions §1), while CBP actually charges duty on the customs value. | Default import rate is 12.5% starting July 24, 2026. It might go up in 2027, so the admin can add a new rate with a new date, which is why ImportRate is its own model. |
| **5. HTMX with Django: live recalculation on the compare page** | [htmx docs](https://htmx.org/docs/)<br>[hx-trigger](https://htmx.org/attributes/hx-trigger/)<br>[Django 6.0 template partials](https://docs.djangoproject.com/en/6.0/ref/templates/language/#template-partials)<br>[django-htmx docs](https://django-htmx.readthedocs.io/en/latest/)<br>[django-htmx middleware](https://django-htmx.readthedocs.io/en/latest/middleware.html)<br>[django-htmx template tags](https://django-htmx.readthedocs.io/en/latest/template_tags.html)<br>[django-htmx HTTP tools](https://django-htmx.readthedocs.io/en/latest/http.html) | **htmx attributes:**<br>• `input`/`select` fire on `change` by default. For live typing use `hx-trigger="input changed delay:300ms"`. Per the docs, `changed` means *"only fire if the value… has changed"* and `delay` *"will reset the delay"* on each new event. The docs' own example is `hx-trigger="keyup changed delay:500ms"`.<br>• `hx-swap` defaults to `innerHTML`. `hx-target="#breakdown"` points the response at the result box.<br>• GET parameters go in the URL. The triggering element sends its own `name=value`. For the other fields, put `hx-get` on the `<form>`, or add `hx-include="closest form"`, so the yen price, store and shipping override all reach the view.<br>**Partials:** Django **6.0+** (the project has **6.1.4**) supports `{% partialdef breakdown inline %}…{% endpartialdef %}` and `render(request, "pricing/compare.html#breakdown", ctx)`. That gives one template file and no separate partial file. Example in [Appendix C](#appendix-c-htmx-compare-example).<br>**What django-htmx adds** (verified in docs and in installed 1.29.0 source):<br>• `HtmxMiddleware` → `request.htmx`, which is true when `HX-Request: true`, plus `.target` and `.trigger_name`.<br>• `HttpResponseClientRedirect`, `HttpResponseClientRefresh`, `HttpResponseLocation`, `trigger_client_event`, `retarget` and `reswap`.<br>• `{% htmx_script %}`, which serves **htmx 2 bundled in the package** (v4 is beta), so no CDN is needed.<br>**Strictly needed:** only htmx.js and a view that returns the fragment. django-htmx is optional. In this project it helps in two ways: `{% htmx_script %}` serves htmx offline, and `if request.htmx:` lets one view return either the full page or the partial. It's already installed but **not yet in `INSTALLED_APPS`/`MIDDLEWARE`** in `config/settings.py`. | Use plain hx-get on the compare form with Django 6 partials so I only need one template. Keep django-htmx and add it to settings so I can use request.htmx and serve htmx without a CDN. |
| **6. django-tailwind-cli vs Tailwind + DaisyUI via CDN (local-only app)** | [Tailwind Play CDN](https://tailwindcss.com/docs/installation/play-cdn)<br>[daisyUI CDN](https://daisyui.com/docs/cdn/)<br>[django-tailwind-cli docs](https://django-tailwind-cli.readthedocs.io/latest/)<br>[django-tailwind-cli settings](https://django-tailwind-cli.readthedocs.io/latest/settings.html)<br>[django-tailwind-cli daisyUI](https://django-tailwind-cli.readthedocs.io/latest/daisyui.html)<br>[GitHub README](https://github.com/django-commons/django-tailwind-cli) | **CDN option:** `<link href="https://cdn.jsdelivr.net/npm/daisyui@5" rel="stylesheet" type="text/css" />` + `<script src="https://cdn.jsdelivr.net/npm/@tailwindcss/browser@4"></script>`.<br>• Tailwind's docs say: *"The Play CDN is designed for development purposes only, and is not intended for production."*<br>• The daisyUI CDN CSS is about 50 kB compressed. Drawer variant classes like `is-drawer-open` *"are not included in the CDN files."*<br>• Needs internet on every page load, and Tailwind generates the CSS in the browser at runtime.<br>• Pin exact versions (e.g. `daisyui@5.x.y`) so the page doesn't change unexpectedly.<br>**django-tailwind-cli:** *"Tailwind CSS for Django without Node.js."* It downloads the standalone Tailwind CLI for your platform into `.django_tailwind_cli/` (`TAILWIND_CLI_PATH`; `TAILWIND_CLI_VERSION="latest"` by default). Use `python manage.py tailwind runserver` (watcher plus server) or `tailwind build` (minified, only the classes you use), and `{% tailwind_css %}` in `<head>`. It supports Django 4.2/5.2/6.0/6.1.<br>• **daisyUI:** `TAILWIND_CLI_USE_DAISY_UI = True`. The default source, `"extra"` (a tailwind-cli-extra binary with daisyUI bundled), is **deprecated**. The current way is `TAILWIND_CLI_DAISY_UI_SOURCE = "plugin"`, which downloads `daisyui.mjs` from daisyUI's GitHub releases and loads it with `@plugin "../../.django_tailwind_cli/daisyui.mjs"`. It isn't in `pyproject.toml` yet.<br>**Tradeoffs:** CDN = zero setup, but needs a network connection, Tailwind officially says "not for production", and some daisyUI variants are missing. CLI = one extra dependency and a build step, but works offline, gives a small static CSS file, and has full daisyUI. Either is fine for a local-only class project.<br>**Repo check:** `docs/decisions.md` doesn't mention a Tailwind setup method. `proposal.md` only says Tailwind + DaisyUI "has also been a big part of previous projects". Nothing in the repo shows which method those projects used. | Use django-tailwind-cli with the DaisyUI plugin setting like my last project. It works offline and Tailwind says the CDN is only for development. |
| **7. Mocking HTTP in pytest (no test hits the internet)** | [pytest monkeypatch how-to](https://docs.pytest.org/en/stable/how-to/monkeypatch.html)<br>[unittest.mock.patch](https://docs.python.org/3/library/unittest.mock.html#patch)<br>[getsentry/responses](https://github.com/getsentry/responses)<br>[pytest-socket](https://github.com/miketheman/pytest-socket)<br>[respx (httpx)](https://lundberg.github.io/respx/)<br>[pytest-httpx](https://colin-b.github.io/pytest_httpx/) | **Client in use: `requests`** (`requests>=2.34.2` in `pyproject.toml`; proposal: "Requests: Used to call the external exchange rate API"). So use `responses`, **not** respx or pytest-httpx, which only mock `httpx`.<br>**Options:**<br>(1) **Patch your own function.** decisions §5 already puts the fetch in one function. `monkeypatch.setattr("pricing.services.fetch_frankfurter_rate", fake)` or `unittest.mock.patch`. This is the simplest option for testing the fallback logic.<br>(2) **`monkeypatch.setattr(requests, "get", mock_get)`** with a fake response class, as in the pytest docs. The docs warn to patch the reference your code uses, not builtins or stdlib functions.<br>(3) **`responses`** (latest 0.26.3, 2026-08-26) intercepts `requests` at the adapter level: `@responses.activate` + `responses.get(url, json=..., match=[matchers.query_param_matcher(...)])`. Per its README, *"If you attempt to fetch a url which doesn't hit a match, responses will raise a ConnectionError"*, which also lets you test the "API down" path. Needs `uv add --dev responses`.<br>**Global network block:**<br>• **pytest-socket** (0.8.1): `addopts = "--disable-socket"` makes any socket use raise `SocketBlockedError`. SQLite doesn't use sockets, so pytest-django tests still work.<br>• Or the pytest docs' autouse fixture: `monkeypatch.delattr("requests.sessions.Session.request")` in `conftest.py`.<br>Code: [Appendix D](#appendix-d-pytest-mocking-examples). | Mock my one rate fetch function with monkeypatch like my last project and add pytest-socket so no test can hit the internet. I won't use the delete Session.request trick since it breaks other mocking. |

---

## Appendix A: Frankfurter raw responses

Run 2026-12-05 about 20:55 UTC (Saturday) from Git Bash. The JSON bodies are copied exactly; the headers are trimmed to the relevant ones.

```text
$ curl -sS -i "https://api.frankfurter.app/latest?from=JPY&to=USD"
HTTP/1.1 301 Moved Permanently
Location: https://api.frankfurter.dev/v1/latest?from=JPY&to=USD
```

```text
$ curl -sS -i "https://api.frankfurter.dev/v1/latest?base=JPY&symbols=USD"
HTTP/1.1 200 OK
Content-Type: application/json; charset=utf-8
cache-control: public, max-age=86400
deprecation: @1779103800
link: <https://api.frankfurter.dev/v2/rates>; rel="successor-version"

{"amount":1.0,"base":"JPY","date":"2026-12-04","rates":{"USD":0.0062093}}
```

```text
$ curl -sS "https://api.frankfurter.dev/v1/latest?from=JPY&to=USD"
{"amount":1.0,"base":"JPY","date":"2026-12-04","rates":{"USD":0.0062093}}
```

```text
$ curl -sS -i "https://api.frankfurter.dev/v2/rates?base=JPY&quotes=USD"
HTTP/1.1 200 OK
Content-Type: application/json; charset=utf-8
cache-control: public, max-age=34178, stale-if-error=86400

[{"date":"2026-12-06","base":"JPY","quote":"USD","rate":0.0062168}]
```

```text
$ curl -sS "https://api.frankfurter.dev/v2/rate/JPY/USD"
{"date":"2026-12-06","base":"JPY","quote":"USD","rate":0.0062168}
```

```text
$ curl -sS "https://api.frankfurter.dev/v2/rates?base=JPY&quotes=USD&providers=ECB"
[{"date":"2026-12-04","base":"JPY","quote":"USD","rate":0.0062093}]
```

Notes:
- `@1779103800` in the `deprecation` header is a Unix timestamp: 2026-05-18 11:30:00 UTC.
- The blended v2 rate is dated 2026-12-06 even though the request was made on 2026-12-05 UTC. A blended row can apparently carry the newest date of any provider that went into it, and some providers sit in time zones that are already on the next day. The docs don't explain this, so treat it as an observation. Filtering to `providers=ECB` gives the same value and date as v1.
- Request this to see which providers cover JPY and USD: `https://api.frankfurter.dev/v2/providers`.

## Appendix B: Price data for the prototype

| Figure | Type | Store / source | Region | Price | Verified? |
|---|---|---|---|---|---|
| Claynel Frieren 1/7 | Scale | [Good Smile](https://www.goodsmile.com/en/product/60897) | JP | ¥19,800 | Yes, fetched |
| Claynel Frieren 1/7 | Scale | [Sideshow](https://www.sideshow.com/collectibles/frieren-beyond-journeys-end-frieren-claynel-913355) | US | $180.00 (sold out) | Yes, fetched |
| Claynel Frieren 1/7 | Scale | [Crunchyroll Store](https://store.crunchyroll.com/products/frieren-beyond-journeys-end-frieren-17-scale-figure-4571452943482.html) | US | $224.99 | No, search excerpt only |
| Claynel Frieren 1/7 | Scale | FABRICATED typo (extra 0) | US | $1,800.00 | Fabricated test data |
| Claynel Frieren 1/7 | Scale | FABRICATED typo (dropped 0) | US | $18.00 | Fabricated test data |
| Banpresto Frieren Glasscape | Prize | [Crunchyroll Store](https://store.crunchyroll.com/products/frieren-beyond-journeys-end-frieren-glasscape-prize-figure-4983164288964.html) | US | $24.99 | No, search excerpt only |
| Banpresto Frieren Glasscape | Prize | [bsp-prize.jp](https://bsp-prize.jp/) | JP | No official price (crane-game prize) | Yes, site lists no prices |
| Kusuriya movie Kuji | Ichiban Kuji | [1kuji.com](https://1kuji.com/products/kusuriya2) | JP | ¥800 per draw | Yes, fetched |
| POP UP PARADE (line price) | Scale (non-scale PVC) | [Reimu](https://www.goodsmile.info/en/product/12121/POP+UP+PARADE+Reimu+Hakurei.html) → [King Kazma](https://www.goodsmile.info/en/product/13004/) | JP | ¥3,900 (2022/06) → ¥4,800 (2022/11) | Yes, both product pages fetched |
| Good Smile Online Store US shipping | Fee | [6575](https://www.goodsmile.com/en/news/6575), [6738](https://www.goodsmile.com/en/news/6738), [6921](https://www.goodsmile.com/en/news/6921) | US | $18 → $34 → $52 → $46 | Yes, fetched |

**Worked landed cost (decisions §1), illustration only.** The inputs are the verified rate, the Good Smile price, Japan Post EMS, and a 12.5% import rate, as if bought from a direct store with no proxy fee:

```text
rate        = 0.0062093  (ECB, 2026-12-04)
figure_usd  = 19,800 × 0.0062093          = 122.94
proxy_fee   = 0                            (direct store)
shipping    = 5,990 × 0.0062093           =  37.19   (EMS ≤1.25 kg)
import_fee  = 122.94 × 0.125              =  15.37
total                                      ≈ 175.50  vs. Sideshow $180.00
```

This leaves out the Zonos/SafePackage DDP processing fee, which Japan Post requires for US mail but whose amount I didn't verify.

## Appendix C: HTMX compare example

Template `pricing/templates/pricing/compare.html` (a single file using a Django 6 partial):

```django
{% load django_htmx %}
<head>{% htmx_script %}</head>

<form hx-get="{% url 'pricing:compare' figure.pk %}"
      hx-trigger="input changed delay:300ms, change"
      hx-target="#breakdown"
      hx-swap="innerHTML">
  <input type="number" name="yen_price" min="1" value="{{ form.yen_price.value|default:'' }}">
  <select name="store">{% for s in japan_stores %}<option value="{{ s.pk }}">{{ s.name }}</option>{% endfor %}</select>
  <input type="number" name="shipping_yen" min="0">
</form>

<div id="breakdown">
  {% partialdef breakdown inline %}
    {% if result %}Total: ${{ result.total }} (rate {{ rate.rate }} as of {{ rate.rate_date }}){% endif %}
  {% endpartialdef %}
</div>
```

View:

```python
from django.shortcuts import render

def compare(request, pk):
    ctx = build_compare_context(request, pk)  # runs pricing.services.landed_cost(...)
    template = "pricing/compare.html"
    if request.htmx:                      # needs django_htmx.middleware.HtmxMiddleware
        template += "#breakdown"          # Django 6.0+ partial rendering
    return render(request, template, ctx)
```

Without django-htmx, use `request.headers.get("HX-Request") == "true"` instead, and load htmx.js some other way.

Settings to add if you use django-htmx ([installation](https://django-htmx.readthedocs.io/en/latest/installation.html)): `"django_htmx"` in `INSTALLED_APPS` and `"django_htmx.middleware.HtmxMiddleware"` in `MIDDLEWARE`.

## Appendix D: pytest mocking examples

The function under test (decisions §5, a single fetch point):

```python
# pricing/services.py
from decimal import Decimal
import requests

FRANKFURTER_URL = "https://api.frankfurter.dev/v1/latest"

def fetch_frankfurter_rate() -> tuple[Decimal, str]:
    resp = requests.get(FRANKFURTER_URL, params={"base": "JPY", "symbols": "USD"}, timeout=5)
    resp.raise_for_status()
    data = resp.json(parse_float=Decimal)
    return data["rates"]["USD"], data["date"]
```

Using `responses` (`uv add --dev responses`):

```python
import pytest
import requests
import responses
from responses import matchers
from decimal import Decimal
from pricing.services import fetch_frankfurter_rate, FRANKFURTER_URL

@responses.activate
def test_fetch_rate_parses_decimal():
    responses.get(
        FRANKFURTER_URL,
        json={"amount": 1.0, "base": "JPY", "date": "2026-12-04", "rates": {"USD": 0.0062093}},
        match=[matchers.query_param_matcher({"base": "JPY", "symbols": "USD"})],
    )
    rate, date = fetch_frankfurter_rate()
    assert rate == Decimal("0.0062093")
    assert date == "2026-12-04"

@responses.activate
def test_fetch_rate_api_down():
    responses.get(FRANKFURTER_URL, status=503)
    with pytest.raises(requests.HTTPError):
        fetch_frankfurter_rate()
```

Using only pytest (no extra dependency), patching the single fetch function:

```python
def test_get_current_rate_falls_back(monkeypatch, db):
    def boom():
        raise requests.ConnectionError("offline")
    monkeypatch.setattr("pricing.services.fetch_frankfurter_rate", boom)
    ...  # assert get_current_rate() returns the last saved ExchangeRate
```

Blocking the network for every test, Option A (pytest docs, `conftest.py`):

```python
import pytest

@pytest.fixture(autouse=True)
def no_requests(monkeypatch):
    monkeypatch.delattr("requests.sessions.Session.request")
```

This option breaks `responses` tests, because `responses` patches the adapter that sits underneath `Session.request`. Use Option B if you use `responses`.

Option B (`uv add --dev pytest-socket`, `pyproject.toml`):

```toml
[tool.pytest.ini_options]
addopts = "--disable-socket"
```
