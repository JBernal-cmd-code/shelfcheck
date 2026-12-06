from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models, transaction
from django.urls import reverse
from django.utils import timezone

from catalog.models import PERCENT_VALIDATORS, Figure, ImportRate, Store
from pricing.services import get_current_rate, landed_cost

from . import services

MORE_THAN_ZERO_USD = MinValueValidator(Decimal("0.01"), message="Enter an amount greater than $0.")


class Purchase(models.Model):
    """An order or preorder a collector placed. Status only changes through advance_to() and
    cancel() (BR7–BR10), never by editing the field."""

    class Status(models.TextChoices):
        ORDERED = "ordered", "Ordered"
        SHIPPED = "shipped", "Shipped"
        IN_CUSTOMS = "in_customs", "In customs"
        DELIVERED = "delivered", "Delivered"
        CANCELLED = "cancelled", "Cancelled"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="purchases"
    )
    figure = models.ForeignKey(Figure, on_delete=models.PROTECT, related_name="purchases")
    store = models.ForeignKey(Store, on_delete=models.PROTECT, related_name="purchases")
    order_date = models.DateField(default=timezone.localdate)
    is_preorder = models.BooleanField("preorder", default=False)
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.ORDERED, editable=False
    )
    yen_price = models.DecimalField(
        "price (¥)",
        max_digits=10,
        decimal_places=0,
        null=True,
        blank=True,
        validators=[MinValueValidator(Decimal(1), message="Enter a yen price greater than ¥0.")],
        help_text="Japan stores only.",
    )
    # Never empty once saved. Blank is allowed on the form so a Japan purchase can leave it for
    # clean() to calculate; a US purchase must type it.
    estimated_cost = models.DecimalField(
        "estimated cost (USD)",
        max_digits=10,
        decimal_places=2,
        blank=True,
        validators=[MORE_THAN_ZERO_USD],
        help_text="Required for US stores. For a Japan store, leave it blank to calculate it from "
        "the yen price, the store's fees and default shipping, and today's rates.",
    )
    actual_cost = models.DecimalField(
        "actual cost (USD)",
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MORE_THAN_ZERO_USD],
        help_text="What you were really charged. Add it later if you don't know it yet.",
    )
    # BR11: copied (not linked) when a Japan-store purchase is recorded. Empty for US stores.
    locked_exchange_rate = models.DecimalField(
        "locked exchange rate (1 ¥ in USD)",
        max_digits=12,
        decimal_places=8,
        null=True,
        blank=True,
        editable=False,
    )
    locked_import_rate = models.DecimalField(
        "locked import rate (%)",
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
        validators=PERCENT_VALIDATORS,
        editable=False,
    )

    class Meta:
        ordering = ["-order_date", "-pk"]

    def __str__(self):
        return f"{self.figure} from {self.store} ({self.get_status_display()})"

    def get_absolute_url(self):
        return reverse("collection:purchase_detail", args=[self.pk])

    def clean_fields(self, exclude=None):
        # An empty estimate is filled in (Japan) or reported (US) by clean(), not as "can't be
        # null" here.
        exclude = set(exclude or ())
        if self.estimated_cost is None:
            exclude.add("estimated_cost")
        super().clean_fields(exclude=exclude)

    def clean(self):
        super().clean()
        if self.store_id is None:
            return
        if self.store.is_japan:
            if self.yen_price is None:
                raise ValidationError({"yen_price": "Enter the yen price for a Japan store."})
            self.lock_rates()
            if self.estimated_cost is None:
                self.estimated_cost = self.calculated_estimate()
        else:
            # US prices are already in USD: no yen price, no exchange or import rate (BR11).
            self.yen_price = None
            self.locked_exchange_rate = self.locked_import_rate = None
            if self.estimated_cost is None:
                raise ValidationError(
                    {"estimated_cost": "Enter the estimated cost in US dollars for a US store."}
                )

    def calculated_estimate(self):
        """The BR1 landed cost total for a Japan purchase: its yen price, the store's fees and
        default shipping, and the purchase's own locked rates (so it matches what was saved)."""
        return landed_cost(
            self.yen_price,
            self.locked_exchange_rate,
            flat_fee_yen=self.store.flat_fee_yen,
            proxy_percent=self.store.proxy_percent,
            shipping_yen=self.store.default_shipping_yen,
            import_percent=self.locked_import_rate,
        ).total

    @property
    def is_over_estimate(self):
        return services.is_over_estimate(self.estimated_cost, self.actual_cost)

    def lock_rates(self):
        """BR11: copy today's exchange rate and import rate onto a Japan-store purchase, once.
        Already-locked rates are kept, so editing the purchase later never changes them."""
        if self.locked_exchange_rate is None:
            current = get_current_rate()
            if current.rate is None:
                raise ValidationError(
                    "No exchange rate is available right now, so a Japan-store purchase can't be "
                    "saved. Try again later, or ask the admin to add a manual rate."
                )
            self.locked_exchange_rate = current.rate.rate
        if self.locked_import_rate is None:
            import_rate = ImportRate.current()
            if import_rate is None:
                raise ValidationError(
                    "No import rate is set yet, so a Japan-store purchase can't be saved. "
                    "Ask the admin to add one."
                )
            self.locked_import_rate = import_rate.rate_percent

    @property
    def next_statuses(self):
        """The statuses advance_to() accepts from here (cancelling is separate)."""
        return ADVANCE_MOVES.get(self.status, [])

    @property
    def can_cancel(self):
        return self.status == self.Status.ORDERED

    def advance_to(self, status):
        """BR7: move forward one step through the allowed-moves table."""
        if status not in self.next_statuses:
            raise ValidationError(
                f"This order can't move from {self.get_status_display()} to "
                f"{self.Status(status).label if status in self.Status else status}."
            )
        release_date = self.figure.release_date
        if (
            status == self.Status.SHIPPED
            and self.is_preorder
            and timezone.localdate() < release_date
        ):
            # BR9: a preorder can't ship before the figure is released.
            raise ValidationError(
                f"This is a preorder, so it can't ship before the figure's release date "
                f"({release_date:%b} {release_date.day}, {release_date.year})."
            )
        with transaction.atomic():
            self.status = status
            self.save(update_fields=["status"])
            if status == self.Status.DELIVERED:
                # BR10. get_or_create, so the purchase can never have two collection items.
                CollectionItem.objects.get_or_create(
                    purchase=self, defaults={"user": self.user, "figure": self.figure}
                )

    def cancel(self):
        """BR8: only before the order ships. Cancelled is final."""
        if not self.can_cancel:
            raise ValidationError(
                f"This order is {self.get_status_display().lower()}, so it can't be cancelled. "
                "Orders can only be cancelled before they ship."
            )
        self.status = self.Status.CANCELLED
        self.save(update_fields=["status"])


_S = Purchase.Status

# BR7: forward moves for advance_to(). In customs is optional. Ordered → Cancelled goes through
# cancel() (BR8). Delivered and Cancelled are final.
ADVANCE_MOVES = {
    _S.ORDERED: [_S.SHIPPED],
    _S.SHIPPED: [_S.IN_CUSTOMS, _S.DELIVERED],
    _S.IN_CUSTOMS: [_S.DELIVERED],
}


class CollectionItem(models.Model):
    """A figure a collector owns. Created on delivery (BR10) or added directly (no purchase)."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="collection_items"
    )
    figure = models.ForeignKey(Figure, on_delete=models.PROTECT, related_name="collection_items")
    purchase = models.OneToOneField(
        Purchase,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="collection_item",
    )
    date_added = models.DateField(default=timezone.localdate)
    photo = models.ImageField("your photo", upload_to="collection/", blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-date_added", "-pk"]

    def __str__(self):
        return f"{self.figure} ({self.user})"

    def get_absolute_url(self):
        return reverse("collection:item_detail", args=[self.pk])
