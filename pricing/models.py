from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone

from catalog.models import Figure, Store
from catalog.money import format_usd

from . import services


def not_in_future(value):
    """BR19: a report can't be dated after today (local time)."""
    if value > timezone.localdate():
        raise ValidationError("The date seen can't be in the future.")


class PriceReport(models.Model):
    """A US price a collector saw for a figure (BR5: US stores only, in USD)."""

    figure = models.ForeignKey(Figure, on_delete=models.PROTECT, related_name="price_reports")
    store = models.ForeignKey(Store, on_delete=models.PROTECT, related_name="price_reports")
    reporter = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="price_reports"
    )
    price = models.DecimalField(
        "price (USD)",
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"), message="Enter a price greater than $0.")],
    )
    date_seen = models.DateField(validators=[not_in_future])
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-date_seen", "-pk"]

    def __str__(self):
        return f"{self.figure} at {self.store}: {format_usd(self.price)} on {self.date_seen}"

    @classmethod
    def from_db(cls, db, field_names, values, **kwargs):
        instance = super().from_db(db, field_names, values, **kwargs)
        # Remembered so moving a report to another figure (in the admin) updates both figures.
        instance._loaded_figure_id = instance.__dict__.get("figure_id")
        return instance

    def clean(self):
        super().clean()
        if self.store_id is not None and self.store.region != Store.Region.US:
            raise ValidationError({"store": "Price reports are for US stores only."})

    @property
    def is_marked_up(self):
        """BR6, calculated live against the figure's current typical price."""
        return services.is_marked_up(
            self.price, self.figure.typical_price, self.figure.report_count
        )
