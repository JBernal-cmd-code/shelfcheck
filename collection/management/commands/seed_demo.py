"""Demo data for ShelfCheck.

Every row is looked up by a natural key with get_or_create / update_or_create, so running the
command again never creates duplicates. Each phase of the build extends it.

Sources are labeled: "research" means docs/research.md (Appendix B and §3–4); "demo" means a
made-up value used only so the app has something to show (for example, release dates).
"""

from datetime import date
from decimal import Decimal

from django.conf import settings
from django.core.files import File
from django.core.management.base import BaseCommand
from django.db import transaction

from catalog.models import Character, Figure, ImportRate, Manufacturer, Series, Store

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


class Command(BaseCommand):
    help = "Load demo data. Safe to run more than once."

    @transaction.atomic
    def handle(self, *args, **options):
        self.seed_stores()
        self.seed_import_rates()
        self.seed_catalog()
        self.seed_photos()
        self.stdout.write(self.style.SUCCESS("Demo data is loaded."))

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
