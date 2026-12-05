from datetime import date
from decimal import Decimal

import pytest
from django.contrib.admin.sites import site
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import RequestFactory
from django.urls import reverse

from catalog.models import Figure, ImportRate, Manufacturer, Series, Store


def japan_store(**overrides):
    fields = {
        "name": "Doorzo",
        "region": Store.Region.JAPAN,
        "flat_fee_yen": Decimal(300),
        "proxy_percent": Decimal(0),
        "default_shipping_yen": Decimal(6000),
    }
    fields.update(overrides)
    return Store(**fields)


@pytest.mark.django_db
def test_complete_japan_store_is_valid():
    japan_store().full_clean()


@pytest.mark.django_db
@pytest.mark.parametrize("field", Store.JAPAN_FEE_FIELDS)
def test_negative_store_fees_are_rejected(field):
    with pytest.raises(ValidationError) as exc:
        japan_store(**{field: Decimal(-1)}).full_clean()
    assert field in exc.value.message_dict


@pytest.mark.django_db
def test_us_store_fees_are_cleared():
    store = Store(name="FYE", region=Store.Region.US, flat_fee_yen=Decimal(300))
    store.full_clean()
    assert store.flat_fee_yen is None


@pytest.mark.django_db
def test_negative_import_rate_is_rejected():
    with pytest.raises(ValidationError) as exc:
        ImportRate(rate_percent=Decimal("-12.5"), effective_date=date(2026, 7, 24)).full_clean()
    assert "rate_percent" in exc.value.message_dict


@pytest.mark.django_db
def test_admin_rejects_japan_store_without_fees(admin_client):
    response = admin_client.post(
        reverse("admin:catalog_store_add"), {"name": "Doorzo", "region": "jp"}
    )
    assert response.status_code == 200  # form redisplayed with errors
    assert "Required for Japan stores." in response.content.decode()
    assert not Store.objects.exists()


@pytest.mark.django_db
def test_admin_saves_us_store_without_fees(admin_client):
    response = admin_client.post(
        reverse("admin:catalog_store_add"), {"name": "GameStop", "region": "us"}
    )
    assert response.status_code == 302
    assert Store.objects.filter(name="GameStop").exists()


@pytest.mark.django_db
def test_figure_photo_must_be_an_image(admin_user):
    series = Series.objects.create(name="Frieren: Beyond Journey's End")
    maker = Manufacturer.objects.create(name="Claynel")
    request = RequestFactory().get("/")
    request.user = admin_user
    FigureForm = site._registry[Figure].get_form(request)

    form = FigureForm(
        data={
            "name": "Frieren 1/7 Scale Figure",
            "series": series.pk,
            "manufacturer": maker.pk,
            "figure_type": Figure.FigureType.SCALE,
            "release_date": "2025-09-30",
        },
        files={"photo": SimpleUploadedFile("frieren.png", b"not an image", "image/png")},
    )

    assert not form.is_valid()
    assert "photo" in form.errors
