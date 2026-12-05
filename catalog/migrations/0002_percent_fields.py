"""Store percents as typed (12.5 means 12.5%) instead of as fractions (0.125).

Existing rows are converted by multiplying by 100, so a saved 0.125 becomes 12.50. A saved value
above 1 (over 100% under the old meaning) can only be a percent typed into the old field, which is
the bug this migration fixes, so it is kept as typed: a saved 12.5 stays 12.50.
"""

from decimal import Decimal

import django.core.validators
from django.db import migrations, models

PERCENT_VALIDATORS = [
    django.core.validators.MinValueValidator(Decimal("0")),
    django.core.validators.MaxValueValidator(
        Decimal("100"), message="Enter a percent from 0 to 100."
    ),
]


def to_percent(value):
    return value if value > 1 else value * 100


def fractions_to_percents(apps, schema_editor):
    ImportRate = apps.get_model("catalog", "ImportRate")
    Store = apps.get_model("catalog", "Store")
    for rate in ImportRate.objects.all():
        rate.rate_percent = to_percent(rate.rate_percent)
        rate.save(update_fields=["rate_percent"])
    for store in Store.objects.exclude(proxy_percent=None):
        store.proxy_percent = to_percent(store.proxy_percent)
        store.save(update_fields=["proxy_percent"])


def percents_to_fractions(apps, schema_editor):
    ImportRate = apps.get_model("catalog", "ImportRate")
    Store = apps.get_model("catalog", "Store")
    for rate in ImportRate.objects.all():
        rate.rate_percent = rate.rate_percent / 100
        rate.save(update_fields=["rate_percent"])
    for store in Store.objects.exclude(proxy_percent=None):
        store.proxy_percent = store.proxy_percent / 100
        store.save(update_fields=["proxy_percent"])


class Migration(migrations.Migration):
    dependencies = [
        ("catalog", "0001_initial"),
    ]

    operations = [
        migrations.RenameField(
            model_name="importrate", old_name="rate", new_name="rate_percent"
        ),
        # Widen first so converted values fit, then convert, then set the final shape.
        migrations.AlterField(
            model_name="importrate",
            name="rate_percent",
            field=models.DecimalField(decimal_places=4, max_digits=12),
        ),
        migrations.AlterField(
            model_name="store",
            name="proxy_percent",
            field=models.DecimalField(blank=True, null=True, decimal_places=4, max_digits=12),
        ),
        migrations.RunPython(fractions_to_percents, percents_to_fractions),
        migrations.AlterField(
            model_name="importrate",
            name="rate_percent",
            field=models.DecimalField(
                decimal_places=2,
                help_text="Type a normal percent: 12.5 means 12.5%.",
                max_digits=5,
                validators=PERCENT_VALIDATORS,
                verbose_name="import rate (%)",
            ),
        ),
        migrations.AlterField(
            model_name="store",
            name="proxy_percent",
            field=models.DecimalField(
                blank=True,
                decimal_places=2,
                help_text="Japan stores only. Type a normal percent: 5 means 5%. Use 0 for none.",
                max_digits=5,
                null=True,
                validators=PERCENT_VALIDATORS,
                verbose_name="proxy fee (%)",
            ),
        ),
    ]
