"""Percent fields are typed as normal percents: 12.5 means 12.5%, never 1250%."""

from datetime import date
from decimal import Decimal

import pytest
from django.urls import reverse

from catalog.models import ImportRate, Store

DOORZO = {
    "name": "Doorzo",
    "region": "jp",
    "flat_fee_yen": "300",
    "default_shipping_yen": "6000",
}


@pytest.mark.django_db
def test_admin_import_rate_of_12_5_means_12_5_percent(admin_client):
    response = admin_client.post(
        reverse("admin:catalog_importrate_add"),
        {"rate_percent": "12.5", "effective_date": "2026-07-24", "note": ""},
    )

    assert response.status_code == 302
    rate = ImportRate.objects.get()
    assert rate.fraction == Decimal("0.125")

    # The list and the edit box show the same number.
    changelist = admin_client.get(reverse("admin:catalog_importrate_changelist"))
    assert "12.50%" in changelist.content.decode()
    change = admin_client.get(reverse("admin:catalog_importrate_change", args=[rate.pk]))
    assert 'value="12.50"' in change.content.decode()


@pytest.mark.django_db
def test_admin_rejects_import_rate_over_100_percent(admin_client):
    response = admin_client.post(
        reverse("admin:catalog_importrate_add"),
        {"rate_percent": "150", "effective_date": "2026-07-24", "note": ""},
    )

    assert response.status_code == 200
    assert "rate_percent" in response.context["adminform"].form.errors
    assert not ImportRate.objects.exists()


@pytest.mark.django_db
def test_admin_proxy_percent_of_12_5_means_12_5_percent(admin_client):
    response = admin_client.post(
        reverse("admin:catalog_store_add"), {**DOORZO, "proxy_percent": "12.5"}
    )

    assert response.status_code == 302
    store = Store.objects.get()
    assert store.proxy_fraction == Decimal("0.125")

    changelist = admin_client.get(reverse("admin:catalog_store_changelist"))
    assert "12.50%" in changelist.content.decode()
    change = admin_client.get(reverse("admin:catalog_store_change", args=[store.pk]))
    assert 'value="12.50"' in change.content.decode()


@pytest.mark.django_db
def test_admin_rejects_proxy_percent_over_100(admin_client):
    response = admin_client.post(
        reverse("admin:catalog_store_add"), {**DOORZO, "proxy_percent": "150"}
    )

    assert response.status_code == 200
    assert "proxy_percent" in response.context["adminform"].form.errors
    assert not Store.objects.exists()


@pytest.mark.django_db
def test_us_store_has_no_proxy_fraction():
    assert Store(name="FYE", region=Store.Region.US).proxy_fraction is None


@pytest.mark.django_db
def test_seeded_import_rate_is_12_5_percent():
    from django.core.management import call_command

    call_command("seed_demo")

    rate = ImportRate.objects.get(effective_date=date(2026, 7, 24))
    assert rate.rate_percent == Decimal("12.5")
    assert rate.fraction == Decimal("0.125")
    assert Store.objects.get(name="Doorzo").proxy_fraction == Decimal(0)
