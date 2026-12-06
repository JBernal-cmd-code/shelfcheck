from datetime import date
from decimal import Decimal

import pytest

from catalog.models import Character, Figure, Manufacturer, Series, Store


@pytest.fixture(autouse=True)
def media_root(settings, tmp_path):
    """Uploaded files (and seed_demo's photos) go to a temp folder, never the real media/."""
    settings.MEDIA_ROOT = tmp_path / "media"
    return settings.MEDIA_ROOT


@pytest.fixture
def admin_user(django_user_model):
    return django_user_model.objects.create_superuser("admin", "admin@example.com", "pw")


@pytest.fixture
def admin_client(client, admin_user):
    client.force_login(admin_user)
    return client


@pytest.fixture
def make_figure(db):
    """Create a figure with sensible defaults. Series, manufacturer and characters are given by
    name and created on first use."""

    def make(name, *, series="Frieren", manufacturer="Claynel", characters=(), **fields):
        fields.setdefault("figure_type", Figure.FigureType.SCALE)
        fields.setdefault("release_date", date(2025, 1, 1))
        if fields.get("typical_price") is not None:
            fields["typical_price"] = Decimal(fields["typical_price"])
        figure = Figure.objects.create(
            name=name,
            series=Series.objects.get_or_create(name=series)[0],
            manufacturer=Manufacturer.objects.get_or_create(name=manufacturer)[0],
            **fields,
        )
        figure.characters.set([Character.objects.get_or_create(name=c)[0] for c in characters])
        return figure

    return make


@pytest.fixture
def make_store(db):
    """A US store by default; pass region=Store.Region.JAPAN for a Japan store with fees."""

    def make(name="Sideshow", region=Store.Region.US, **fields):
        if region == Store.Region.JAPAN:
            fields.setdefault("flat_fee_yen", Decimal(300))
            fields.setdefault("proxy_percent", Decimal(0))
            fields.setdefault("default_shipping_yen", Decimal(6000))
        return Store.objects.create(name=name, region=region, **fields)

    return make


@pytest.fixture
def collector(django_user_model):
    return django_user_model.objects.create_user("collector", password="pw")


@pytest.fixture
def make_report(db, make_store, collector):
    """Save a US price report. Store and reporter default to one shared store and collector."""
    from pricing.models import PriceReport

    def make(figure, price, date_seen=date(2026, 11, 1), *, store=None, reporter=None):
        store = store or Store.objects.filter(name="Sideshow").first() or make_store("Sideshow")
        return PriceReport.objects.create(
            figure=figure,
            store=store,
            reporter=reporter or collector,
            price=Decimal(price),
            date_seen=date_seen,
        )

    return make
