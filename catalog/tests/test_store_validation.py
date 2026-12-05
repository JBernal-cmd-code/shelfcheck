import pytest
from django.core.exceptions import ValidationError

from catalog.models import Store


@pytest.mark.django_db
def test_japan_store_requires_fees_but_us_store_does_not():
    japan = Store(name="Doorzo", region=Store.Region.JAPAN)
    with pytest.raises(ValidationError) as exc:
        japan.full_clean()
    assert set(exc.value.message_dict) >= {
        "flat_fee_yen",
        "proxy_percent",
        "default_shipping_yen",
    }

    us = Store(name="GameStop", region=Store.Region.US)
    us.full_clean()
    us.save()
    assert Store.objects.filter(name="GameStop").exists()
