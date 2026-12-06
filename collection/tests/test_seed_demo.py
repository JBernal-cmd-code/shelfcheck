from datetime import date
from decimal import Decimal
from io import StringIO

import pytest
from django.contrib.auth import get_user_model
from django.core.management import call_command

from catalog.models import (
    Character,
    Figure,
    FigureSuggestion,
    ImportRate,
    Manufacturer,
    Series,
    Store,
)
from catalog.views import FigureListView
from collection.management.commands import seed_demo
from collection.models import CollectionItem, Purchase
from collection.services import store_has_fee_warning
from pricing.models import ExchangeRate, PriceReport

SEEDED_MODELS = [
    FigureSuggestion,
    Purchase,
    CollectionItem,
    Series,
    Manufacturer,
    Character,
    Figure,
    Store,
    ImportRate,
    PriceReport,
    ExchangeRate,
]


def row_counts():
    counts = {model.__name__: model.objects.count() for model in SEEDED_MODELS}
    counts["Figure.characters"] = Figure.characters.through.objects.count()
    counts["User"] = get_user_model().objects.count()
    return counts


@pytest.mark.django_db
def test_seed_demo_twice_gives_the_same_row_counts():
    call_command("seed_demo")
    first = row_counts()
    assert all(count > 0 for count in first.values()), first

    call_command("seed_demo")
    assert row_counts() == first


def photo_names():
    return dict(Figure.objects.exclude(photo="").values_list("name", "photo"))


@pytest.mark.django_db
def test_seed_demo_attaches_every_generated_photo_to_its_figure(media_root):
    call_command("seed_demo")

    photos = photo_names()
    assert set(photos) == set(seed_demo.SEED_PHOTOS.values())
    for figure in Figure.objects.exclude(photo=""):
        assert (media_root / figure.photo.name).is_file()


@pytest.mark.django_db
def test_seed_demo_rerun_does_not_copy_photos_again(media_root):
    call_command("seed_demo")
    first = photo_names()
    files = sorted(p.name for p in (media_root / "figures").iterdir())

    call_command("seed_demo")

    assert photo_names() == first
    assert sorted(p.name for p in (media_root / "figures").iterdir()) == files


@pytest.mark.django_db
def test_seed_demo_skips_missing_photo_files(monkeypatch, tmp_path):
    folder = tmp_path / "seed_photos"
    folder.mkdir()
    only = "fern-luminasta.png"
    (folder / only).write_bytes((seed_demo.SEED_PHOTOS_DIR / only).read_bytes())
    monkeypatch.setattr(seed_demo, "SEED_PHOTOS_DIR", folder)
    out = StringIO()

    call_command("seed_demo", stdout=out)

    assert set(photo_names()) == {"Fern Luminasta"}
    assert "Skipped missing seed photo frieren-1-7-scale.png" in out.getvalue()


@pytest.mark.django_db
def test_seed_demo_keeps_a_photo_uploaded_in_the_admin():
    call_command("seed_demo")
    figure = Figure.objects.get(name="Fern Luminasta")
    figure.photo = "figures/my-own-upload.png"
    figure.save()

    call_command("seed_demo")

    figure.refresh_from_db()
    assert figure.photo.name == "figures/my-own-upload.png"


@pytest.mark.django_db
def test_seed_demo_fills_more_than_one_catalog_page():
    call_command("seed_demo")
    assert Figure.objects.filter(archived=False).count() > FigureListView.paginate_by


@pytest.mark.django_db
def test_seed_demo_reports_give_frieren_its_typical_price_and_flag_the_typo():
    call_command("seed_demo")
    call_command("seed_demo")

    frieren = Figure.objects.get(name=seed_demo.FRIEREN)
    assert frieren.typical_price == Decimal("180.00")
    assert frieren.report_count == 7
    flagged = [r.price for r in frieren.price_reports.all() if r.is_marked_up]
    assert flagged == [Decimal("1800.00")]


@pytest.mark.django_db
def test_seed_demo_collector_can_log_in(client):
    call_command("seed_demo")
    username, password = seed_demo.DEMO_COLLECTOR
    assert client.login(username=username, password=password)


@pytest.mark.django_db
def test_seed_demo_adds_at_most_one_manual_rate():
    call_command("seed_demo")
    call_command("seed_demo")

    saved = ExchangeRate.objects.get()
    assert saved.rate == Decimal("0.0062093")
    assert saved.rate_date.isoformat() == "2026-12-04"
    assert saved.source == ExchangeRate.Source.MANUAL


@pytest.mark.django_db
def test_seed_demo_keeps_an_existing_rate_and_adds_none():
    fetched = ExchangeRate.objects.create(
        rate=Decimal("0.0063"), rate_date=date(2026, 12, 7), source=ExchangeRate.Source.API
    )

    call_command("seed_demo")

    assert list(ExchangeRate.objects.all()) == [fetched]


@pytest.mark.django_db
def test_seed_demo_purchases_cover_every_status_and_delivered_ones_are_collected():
    call_command("seed_demo")
    call_command("seed_demo")

    statuses = set(Purchase.objects.values_list("status", flat=True))
    assert statuses == set(Purchase.Status.values)
    delivered = Purchase.objects.filter(status=Purchase.Status.DELIVERED)
    assert CollectionItem.objects.filter(purchase__in=delivered).count() == delivered.count()
    assert CollectionItem.objects.filter(purchase__isnull=False).count() == delivered.count()
    assert any(p.is_over_estimate for p in Purchase.objects.all())
    japan = Purchase.objects.filter(store__region=Store.Region.JAPAN)
    assert all(p.locked_exchange_rate and p.locked_import_rate for p in japan)
    us = Purchase.objects.filter(store__region=Store.Region.US)
    assert all(p.locked_exchange_rate is None for p in us)


@pytest.mark.django_db
def test_seed_demo_flags_exactly_one_store_with_the_fee_warning():
    call_command("seed_demo")
    call_command("seed_demo")

    flagged = [store.name for store in Store.objects.all() if store_has_fee_warning(store)]
    assert flagged == [seed_demo.FEE_WARNING_STORE]


@pytest.mark.django_db
def test_seed_demo_adds_a_figure_directly_to_the_collection():
    call_command("seed_demo")
    call_command("seed_demo")

    direct = CollectionItem.objects.filter(purchase__isnull=True)
    username = seed_demo.DEMO_COLLECTOR[0]
    assert [(i.figure.name, i.user.username) for i in direct] == [
        (name, username) for name, _, _ in seed_demo.DIRECT_ITEMS
    ]


@pytest.mark.django_db
def test_seed_demo_adds_one_pending_and_one_rejected_suggestion_and_no_figures_for_them():
    call_command("seed_demo")
    call_command("seed_demo")

    statuses = sorted(FigureSuggestion.objects.values_list("status", flat=True))
    assert statuses == ["pending", "rejected"]
    names = [name for name, *_ in seed_demo.SUGGESTIONS]
    assert not Figure.objects.filter(name__in=names).exists()
