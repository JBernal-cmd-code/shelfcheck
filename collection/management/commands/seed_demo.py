"""Demo data for ShelfCheck.

Every row is looked up by a natural key with get_or_create / update_or_create, so running the
command again never creates duplicates. Each phase of the build extends it.

Sources are labeled: "research" means docs/research.md (Appendix B and §3–4); "demo" means a
made-up value used only so the app has something to show (for example, release dates).
"""

from datetime import date
from decimal import Decimal

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.files import File
from django.core.management.base import BaseCommand
from django.db import transaction

from catalog.models import (
    Character,
    Figure,
    FigureSuggestion,
    ImportRate,
    Manufacturer,
    Series,
    Store,
)
from collection.models import CollectionItem, Purchase
from pricing.models import ExchangeRate, PriceReport

JAPAN_DEFAULT_SHIPPING_YEN = Decimal(6000)  # research §3: EMS for a ~1.25 kg boxed figure

# (name, flat fee ¥, proxy fee %) — research §3 / PRD Further Notes. Verify by hand.
# Percents are typed as normal percents: 12.5 means 12.5%.
JAPAN_STORES = [
    ("Doorzo", Decimal(300), Decimal(0)),
    ("Suruga-ya", Decimal(0), Decimal(0)),
    ("AmiAmi", Decimal(0), Decimal(0)),  # direct store, no proxy fee
]

US_STORES = ["GameStop", "Barnes & Noble", "FYE", "Crunchyroll", "Sideshow"]

# research §4: heading 9503 is Free + the Section 301 top-up on Japanese goods.
IMPORT_RATES = [
    (date(2026, 7, 24), Decimal("12.5"), "Research default (docs/research.md §4)"),
]

SERIES = [
    "Frieren: Beyond Journey's End",
    "Touhou Project",
    "Summer Wars",
    "The Apothecary Diaries",
]

MANUFACTURERS = ["Claynel", "Banpresto", "Good Smile Company", "Bandai Spirits", "SEGA"]

# (name, series, manufacturer, type, release date [demo], characters)
FIGURES = [
    (
        "Frieren 1/7 Scale Figure",
        "Frieren: Beyond Journey's End",
        "Claynel",
        Figure.FigureType.SCALE,
        date(2025, 9, 30),
        ["Frieren"],
    ),
    (
        "Frieren Glasscape",
        "Frieren: Beyond Journey's End",
        "Banpresto",
        Figure.FigureType.PRIZE,
        date(2025, 6, 15),
        ["Frieren"],
    ),
    (
        "POP UP PARADE Reimu Hakurei",
        "Touhou Project",
        "Good Smile Company",
        Figure.FigureType.SCALE,
        date(2022, 6, 30),
        ["Reimu Hakurei"],
    ),
    (
        "POP UP PARADE King Kazma",
        "Summer Wars",
        "Good Smile Company",
        Figure.FigureType.SCALE,
        date(2022, 11, 30),
        ["King Kazma"],
    ),
    (
        "Ichiban Kuji Maomao Prize A",
        "The Apothecary Diaries",
        "Bandai Spirits",
        Figure.FigureType.ICHIBAN_KUJI,
        date(2026, 3, 20),
        ["Maomao", "Jinshi"],
    ),
    # Phase 2 (demo): more figures so the catalog fills more than one page of 12.
    (
        "POP UP PARADE Frieren",
        "Frieren: Beyond Journey's End",
        "Good Smile Company",
        Figure.FigureType.SCALE,
        date(2024, 8, 31),
        ["Frieren"],
    ),
    (
        "POP UP PARADE Fern",
        "Frieren: Beyond Journey's End",
        "Good Smile Company",
        Figure.FigureType.SCALE,
        date(2024, 10, 31),
        ["Fern"],
    ),
    (
        "Fern Luminasta",
        "Frieren: Beyond Journey's End",
        "SEGA",
        Figure.FigureType.PRIZE,
        date(2025, 2, 28),
        ["Fern"],
    ),
    (
        "Stark Prize Figure",
        "Frieren: Beyond Journey's End",
        "Banpresto",
        Figure.FigureType.PRIZE,
        date(2025, 4, 30),
        ["Stark"],
    ),
    (
        "Ichiban Kuji Frieren Prize A",
        "Frieren: Beyond Journey's End",
        "Bandai Spirits",
        Figure.FigureType.ICHIBAN_KUJI,
        date(2025, 11, 22),
        ["Frieren", "Fern", "Stark"],
    ),
    (
        "POP UP PARADE Marisa Kirisame",
        "Touhou Project",
        "Good Smile Company",
        Figure.FigureType.SCALE,
        date(2023, 3, 31),
        ["Marisa Kirisame"],
    ),
    (
        "Marisa Kirisame Luminasta",
        "Touhou Project",
        "SEGA",
        Figure.FigureType.PRIZE,
        date(2024, 1, 31),
        ["Marisa Kirisame"],
    ),
    (
        "Natsuki Koiso Prize Figure",
        "Summer Wars",
        "Banpresto",
        Figure.FigureType.PRIZE,
        date(2023, 7, 31),
        ["Natsuki Koiso"],
    ),
    (
        "Maomao 1/7 Scale Figure",
        "The Apothecary Diaries",
        "Good Smile Company",
        Figure.FigureType.SCALE,
        date(2026, 8, 31),
        ["Maomao"],
    ),
    (
        "Ichiban Kuji Jinshi Prize B",
        "The Apothecary Diaries",
        "Bandai Spirits",
        Figure.FigureType.ICHIBAN_KUJI,
        date(2026, 3, 20),
        ["Jinshi"],
    ),
]


# Generated test images (not product photos; see seed_photos/README.md): file → figure name.
SEED_PHOTOS_DIR = settings.BASE_DIR / "seed_photos"
SEED_PHOTOS = {
    "frieren-1-7-scale.png": "Frieren 1/7 Scale Figure",
    "pop-up-parade-reimu.png": "POP UP PARADE Reimu Hakurei",
    "fern-luminasta.png": "Fern Luminasta",
    "ichiban-kuji-maomao-a.png": "Ichiban Kuji Maomao Prize A",
    "natsuki-koiso-prize.png": "Natsuki Koiso Prize Figure",
}


# A demo collector to log in with. The password is only set when the account is created.
DEMO_COLLECTOR = ("demo", "shelfcheck-demo")

# (figure, US store, price USD, date seen, source). Dates seen are demo values; the number of
# reports follows the prototype (several collectors seeing the same store price).
FRIEREN = "Frieren 1/7 Scale Figure"
PRICE_REPORTS = [
    (FRIEREN, "Sideshow", "180.00", date(2026, 9, 10), "research (real)"),
    (FRIEREN, "Crunchyroll", "224.99", date(2026, 9, 18), "research (real)"),
    (FRIEREN, "Sideshow", "180.00", date(2026, 10, 2), "research (real)"),
    (FRIEREN, "Crunchyroll", "224.99", date(2026, 10, 20), "research (real)"),
    (FRIEREN, "Sideshow", "180.00", date(2026, 11, 5), "research (real)"),
    (FRIEREN, "GameStop", "1800.00", date(2026, 11, 20), "FABRICATED typo (extra 0)"),
    (FRIEREN, "FYE", "18.00", date(2026, 11, 21), "FABRICATED typo (dropped 0)"),
    # Demo prices so the catalog's typical-price sort has more than one figure to order.
    ("POP UP PARADE Reimu Hakurei", "GameStop", "39.99", date(2026, 11, 2), "demo"),
    ("POP UP PARADE Reimu Hakurei", "FYE", "44.99", date(2026, 11, 9), "demo"),
    ("Fern Luminasta", "Barnes & Noble", "29.99", date(2026, 10, 28), "demo"),
    ("Ichiban Kuji Maomao Prize A", "Crunchyroll", "89.99", date(2026, 11, 12), "demo"),
]


# research Appendix A: the ECB rate Frankfurter returned on 2026-12-05. Seeded as a manual rate
# only when no rate is saved, so the compare page works offline. A newer rate is never replaced.
DEMO_EXCHANGE_RATE = (Decimal("0.0062093"), date(2026, 12, 4))


# Demo purchases for the demo collector, one in every status (all values are demo). Japan
# estimates are roughly what the compare page shows at the seeded rates.
# (figure, store, order date, preorder, yen price, estimated USD, actual USD, status moves)
_S = Purchase.Status
PURCHASES = [
    # US store: Shipped → Delivered without In customs (BR7).
    (
        FRIEREN,
        "Sideshow",
        date(2026, 9, 12),
        False,
        None,
        "180.00",
        "180.00",
        [_S.SHIPPED, _S.DELIVERED],
    ),
    # Japan store, through customs, delivered, and more than 10% over its estimate (BR12).
    (
        "POP UP PARADE Reimu Hakurei",
        "AmiAmi",
        date(2026, 10, 5),
        False,
        4800,
        "70.00",
        "82.50",
        [_S.SHIPPED, _S.IN_CUSTOMS, _S.DELIVERED],
    ),
    (
        "Fern Luminasta",
        "Doorzo",
        date(2026, 11, 10),
        False,
        2500,
        "57.00",
        None,
        [_S.SHIPPED, _S.IN_CUSTOMS],
    ),
    (
        "Natsuki Koiso Prize Figure",
        "Suruga-ya",
        date(2026, 11, 20),
        False,
        3000,
        "58.00",
        None,
        [_S.SHIPPED],
    ),
    ("Maomao 1/7 Scale Figure", "Doorzo", date(2026, 7, 15), True, 19800, "177.50", None, []),
    (
        "Ichiban Kuji Jinshi Prize B",
        "GameStop",
        date(2026, 11, 2),
        False,
        None,
        "34.99",
        None,
        [_S.CANCELLED],
    ),
    # Phase 6 (demo): three Suruga-ya orders that each came in more than 10% over the estimate,
    # so Suruga-ya gets the store fee warning on the compare page (BR13).
    (
        "POP UP PARADE Marisa Kirisame",
        "Suruga-ya",
        date(2026, 8, 4),
        False,
        4200,
        "64.00",
        "79.00",
        [_S.SHIPPED, _S.IN_CUSTOMS, _S.DELIVERED],
    ),
    (
        "Marisa Kirisame Luminasta",
        "Suruga-ya",
        date(2026, 8, 20),
        False,
        2800,
        "56.00",
        "68.50",
        [_S.SHIPPED, _S.IN_CUSTOMS, _S.DELIVERED],
    ),
    (
        "Stark Prize Figure",
        "Suruga-ya",
        date(2026, 9, 3),
        False,
        3100,
        "58.00",
        "70.25",
        [_S.SHIPPED, _S.DELIVERED],
    ),
]

FEE_WARNING_STORE = "Suruga-ya"

# Figures the demo collector owned before ShelfCheck, added with no purchase (demo).
# (figure, date added, notes)
DIRECT_ITEMS = [
    (
        "Frieren Glasscape",
        date(2025, 7, 5),
        "Bought at a convention before I started using ShelfCheck.",
    ),
]


# Figure suggestions from the demo collector (demo values): one waiting for the admin and one
# the admin rejected. An approved one isn't seeded, since approving adds a catalog figure.
# (name, series, manufacturer, characters, type, release date, rejected?)
SUGGESTIONS = [
    (
        "Himmel 1/7 Scale Figure",
        "Frieren: Beyond Journey's End",
        "Kotobukiya",
        "Himmel",
        Figure.FigureType.SCALE,
        date(2027, 3, 31),
        False,
    ),
    (
        "Frieren Nendroid",  # a typo the admin rejected
        "Frieren: Beyond Journey's End",
        "Good Smile Company",
        "Frieren",
        Figure.FigureType.SCALE,
        date(2026, 6, 30),
        True,
    ),
]


class Command(BaseCommand):
    help = "Load demo data. Safe to run more than once."

    @transaction.atomic
    def handle(self, *args, **options):
        self.seed_stores()
        self.seed_import_rates()
        self.seed_exchange_rate()
        self.seed_catalog()
        self.seed_photos()
        self.seed_collector()
        self.seed_price_reports()
        self.seed_purchases()
        self.seed_collection_items()
        self.seed_suggestions()
        self.stdout.write(self.style.SUCCESS("Demo data is loaded."))
        self.stdout.write(f"Demo collector: {DEMO_COLLECTOR[0]} / {DEMO_COLLECTOR[1]}")

    def seed_stores(self):
        for name, flat_fee, percent in JAPAN_STORES:
            store, _ = Store.objects.update_or_create(
                name=name,
                defaults={
                    "region": Store.Region.JAPAN,
                    "flat_fee_yen": flat_fee,
                    "proxy_percent": percent,
                    "default_shipping_yen": JAPAN_DEFAULT_SHIPPING_YEN,
                },
            )
            store.full_clean()
        for name in US_STORES:
            store, _ = Store.objects.update_or_create(
                name=name, defaults={"region": Store.Region.US}
            )
            store.full_clean()

    def seed_import_rates(self):
        for effective_date, percent, note in IMPORT_RATES:
            rate, _ = ImportRate.objects.update_or_create(
                effective_date=effective_date, defaults={"rate_percent": percent, "note": note}
            )
            rate.full_clean()

    def seed_exchange_rate(self):
        if ExchangeRate.objects.exists():
            return
        rate, rate_date = DEMO_EXCHANGE_RATE
        saved = ExchangeRate(rate=rate, rate_date=rate_date, source=ExchangeRate.Source.MANUAL)
        saved.full_clean()
        saved.save()

    def seed_catalog(self):
        series = {name: Series.objects.get_or_create(name=name)[0] for name in SERIES}
        makers = {name: Manufacturer.objects.get_or_create(name=name)[0] for name in MANUFACTURERS}
        for name, series_name, maker, figure_type, released, characters in FIGURES:
            figure, _ = Figure.objects.update_or_create(
                name=name,
                series=series[series_name],
                defaults={
                    "manufacturer": makers[maker],
                    "figure_type": figure_type,
                    "release_date": released,
                },
            )
            # set() replaces the links, so a rerun never adds duplicates.
            figure.characters.set([Character.objects.get_or_create(name=c)[0] for c in characters])

    def seed_photos(self):
        """Attach the generated test images. A figure that already has a photo keeps it (so a
        rerun doesn't copy the file again, and an admin upload is never replaced), and a missing
        image file is skipped."""
        for file_name, figure_name in SEED_PHOTOS.items():
            path = SEED_PHOTOS_DIR / file_name
            figure = Figure.objects.filter(name=figure_name).first()
            if figure is None or figure.photo:
                continue
            if not path.is_file():
                self.stdout.write(self.style.WARNING(f"Skipped missing seed photo {file_name}."))
                continue
            with path.open("rb") as image:
                figure.photo.save(file_name, File(image), save=True)

    def seed_collector(self):
        username, password = DEMO_COLLECTOR
        user, created = get_user_model().objects.get_or_create(username=username)
        if created:
            user.set_password(password)
            user.save()
        self.collector = user

    def seed_price_reports(self):
        """Natural key: figure + store + reporter + date seen. Saving goes through the model
        signals, so each figure's typical price is recalculated."""
        for figure_name, store_name, price, seen, _source in PRICE_REPORTS:
            report, _ = PriceReport.objects.update_or_create(
                figure=Figure.objects.get(name=figure_name),
                store=Store.objects.get(name=store_name),
                reporter=self.collector,
                date_seen=seen,
                defaults={"price": Decimal(price)},
            )
            report.full_clean()

    def seed_purchases(self):
        """Natural key: collector + figure + store + order date. A new purchase goes through
        full_clean() (so Japan purchases lock their rates) and then through the status methods,
        so the delivered ones get their collection items. An existing one is left alone."""
        for figure_name, store_name, ordered, preorder, yen, estimate, actual, moves in PURCHASES:
            key = {
                "user": self.collector,
                "figure": Figure.objects.get(name=figure_name),
                "store": Store.objects.get(name=store_name),
                "order_date": ordered,
            }
            if Purchase.objects.filter(**key).exists():
                continue
            purchase = Purchase(
                **key,
                is_preorder=preorder,
                yen_price=None if yen is None else Decimal(yen),
                estimated_cost=Decimal(estimate),
                actual_cost=None if actual is None else Decimal(actual),
            )
            purchase.full_clean()
            purchase.save()
            for status in moves:
                if status == Purchase.Status.CANCELLED:
                    purchase.cancel()
                else:
                    purchase.advance_to(status)

    def seed_collection_items(self):
        """Natural key: collector + figure, with no purchase. Delivered orders add their own
        items through advance_to(), so only directly added figures are seeded here."""
        for figure_name, added, notes in DIRECT_ITEMS:
            item, _ = CollectionItem.objects.update_or_create(
                user=self.collector,
                figure=Figure.objects.get(name=figure_name),
                purchase=None,
                defaults={"date_added": added, "notes": notes},
            )
            item.full_clean()

    def seed_suggestions(self):
        """Natural key: collector + name + series. A new suggestion is saved as pending, and the
        rejected one goes through reject(). An existing one is left alone."""
        for name, series, maker, characters, figure_type, released, rejected in SUGGESTIONS:
            key = {"suggested_by": self.collector, "name": name, "series_name": series}
            if FigureSuggestion.objects.filter(**key).exists():
                continue
            suggestion = FigureSuggestion(
                **key,
                manufacturer_name=maker,
                characters=characters,
                figure_type=figure_type,
                release_date=released,
            )
            suggestion.full_clean()
            suggestion.save()
            if rejected:
                suggestion.reject()
