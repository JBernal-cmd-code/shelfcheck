from datetime import date, timedelta
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.db.models import ProtectedError
from django.utils import timezone

from catalog.models import Store
from pricing.models import PriceReport


def unsaved(figure, store, collector, **fields):
    fields.setdefault("price", Decimal("180.00"))
    fields.setdefault("date_seen", date(2026, 11, 1))
    return PriceReport(figure=figure, store=store, reporter=collector, **fields)


@pytest.mark.django_db
def test_report_for_a_japan_store_fails_validation(make_figure, make_store, collector):
    japan = make_store("Doorzo", region=Store.Region.JAPAN)
    report = unsaved(make_figure("Frieren"), japan, collector)

    with pytest.raises(ValidationError) as error:
        report.full_clean()
    assert "store" in error.value.message_dict


@pytest.mark.django_db
@pytest.mark.parametrize("price", ["0", "-5.00"])
def test_report_price_must_be_above_zero(make_figure, make_store, collector, price):
    report = unsaved(make_figure("Frieren"), make_store(), collector, price=Decimal(price))

    with pytest.raises(ValidationError) as error:
        report.full_clean()
    assert error.value.message_dict["price"] == ["Enter a price greater than $0."]


@pytest.mark.django_db
def test_report_date_cant_be_in_the_future(make_figure, make_store, collector):
    tomorrow = timezone.localdate() + timedelta(days=1)
    report = unsaved(make_figure("Frieren"), make_store(), collector, date_seen=tomorrow)

    with pytest.raises(ValidationError) as error:
        report.full_clean()
    assert "date_seen" in error.value.message_dict

    report.date_seen = timezone.localdate()
    report.full_clean()  # today is fine


@pytest.mark.django_db
def test_deleting_a_store_or_figure_with_reports_is_blocked(make_figure, make_report):
    report = make_report(make_figure("Frieren"), "180.00")

    with pytest.raises(ProtectedError):
        report.store.delete()
    with pytest.raises(ProtectedError):
        report.figure.delete()
    assert PriceReport.objects.filter(pk=report.pk).exists()


@pytest.mark.django_db
@pytest.mark.parametrize("model", ["store", "figure"])
def test_admin_refuses_to_delete_a_store_or_figure_with_reports(
    admin_client, make_figure, make_report, model
):
    report = make_report(make_figure("Frieren"), "180.00")
    target = getattr(report, model)
    url = f"/admin/catalog/{model}/{target.pk}/delete/"

    page = admin_client.get(url)
    admin_client.post(url, {"post": "yes"})

    assert "Cannot delete" in page.content.decode()
    assert type(target).objects.filter(pk=target.pk).exists()


@pytest.mark.django_db
def test_report_is_marked_up_against_the_current_typical_price(make_figure, make_report):
    figure = make_figure("Frieren")
    reports = [make_report(figure, p, date(2026, 11, d)) for d, p in [(1, "180"), (2, "180")]]
    typo = make_report(figure, "1800.00", date(2026, 11, 3))

    for report in [*reports, typo]:
        report.figure.refresh_from_db()
    assert typo.is_marked_up
    assert not any(report.is_marked_up for report in reports)
