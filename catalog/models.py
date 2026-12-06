from decimal import Decimal

from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.urls import reverse
from django.utils import timezone

NOT_NEGATIVE = MinValueValidator(Decimal(0))

# Percents are stored exactly as the admin types them (12.5 means 12.5%) so the edit box and the
# list always show the same number. The cost math converts with percent_to_fraction().
PERCENT_VALIDATORS = [
    NOT_NEGATIVE,
    MaxValueValidator(Decimal(100), message="Enter a percent from 0 to 100."),
]


def percent_to_fraction(percent):
    """12.5 → 0.125. None stays None (US stores have no proxy fee)."""
    if percent is None:
        return None
    return Decimal(percent) / 100


class ArchivableModel(models.Model):
    """A catalog entry that can be archived instead of deleted (BR14)."""

    archived = models.BooleanField(
        default=False, help_text="Archived entries are hidden from browsing and new forms."
    )

    class Meta:
        abstract = True


class Series(ArchivableModel):
    name = models.CharField(max_length=200, unique=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "series"

    def __str__(self):
        return self.name


class Manufacturer(ArchivableModel):
    name = models.CharField(max_length=200, unique=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Character(ArchivableModel):
    name = models.CharField(max_length=200, unique=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Figure(ArchivableModel):
    class FigureType(models.TextChoices):
        SCALE = "scale", "Scale"
        PRIZE = "prize", "Prize"
        ICHIBAN_KUJI = "ichiban_kuji", "Ichiban Kuji"

    name = models.CharField(max_length=200)
    series = models.ForeignKey(Series, on_delete=models.PROTECT, related_name="figures")
    manufacturer = models.ForeignKey(Manufacturer, on_delete=models.PROTECT, related_name="figures")
    characters = models.ManyToManyField(Character, related_name="figures")
    figure_type = models.CharField(max_length=20, choices=FigureType.choices)
    release_date = models.DateField()
    photo = models.ImageField(upload_to="figures/", blank=True)
    typical_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        editable=False,
        help_text="Median of recent US price reports. Calculated automatically.",
    )
    report_count = models.PositiveIntegerField(
        default=0,
        editable=False,
        help_text="Number of US price reports. Calculated automatically.",
    )

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(fields=["name", "series"], name="unique_figure_per_series")
        ]

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("catalog:figure_detail", args=[self.pk])


class Store(ArchivableModel):
    class Region(models.TextChoices):
        US = "us", "US"
        JAPAN = "jp", "Japan"

    JAPAN_FEE_FIELDS = ("flat_fee_yen", "proxy_percent", "default_shipping_yen")

    name = models.CharField(max_length=200, unique=True)
    region = models.CharField(max_length=2, choices=Region.choices)
    flat_fee_yen = models.DecimalField(
        "flat fee (¥)",
        max_digits=10,
        decimal_places=0,
        null=True,
        blank=True,
        validators=[NOT_NEGATIVE],
        help_text="Japan stores only. Use 0 for direct stores.",
    )
    proxy_percent = models.DecimalField(
        "proxy fee (%)",
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
        validators=PERCENT_VALIDATORS,
        help_text="Japan stores only. Type a normal percent: 5 means 5%. Use 0 for none.",
    )
    default_shipping_yen = models.DecimalField(
        "default shipping (¥)",
        max_digits=10,
        decimal_places=0,
        null=True,
        blank=True,
        validators=[NOT_NEGATIVE],
        help_text="Japan stores only.",
    )

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name

    @property
    def is_japan(self):
        return self.region == self.Region.JAPAN

    @property
    def proxy_fraction(self):
        """The proxy percent as a fraction for the cost math (12.5 → 0.125)."""
        return percent_to_fraction(self.proxy_percent)

    def clean(self):
        """BR2: fee and shipping fields are required for Japan stores and unused for US stores."""
        super().clean()
        if self.is_japan:
            missing = {
                field: "Required for Japan stores."
                for field in self.JAPAN_FEE_FIELDS
                if getattr(self, field) is None
            }
            if missing:
                raise ValidationError(missing)
        else:
            # US prices are already in USD, so Japan fees never apply.
            for field in self.JAPAN_FEE_FIELDS:
                setattr(self, field, None)


class ImportRate(models.Model):
    rate_percent = models.DecimalField(
        "import rate (%)",
        max_digits=5,
        decimal_places=2,
        validators=PERCENT_VALIDATORS,
        help_text="Type a normal percent: 12.5 means 12.5%.",
    )
    effective_date = models.DateField(unique=True)
    note = models.CharField(max_length=300, blank=True)

    class Meta:
        ordering = ["-effective_date"]

    def __str__(self):
        return f"{self.rate_percent:.2f}% from {self.effective_date}"

    @classmethod
    def current(cls):
        """BR16: the rate with the latest effective date on or before today (local time).
        A row dated in the future waits until its day. None when no rate applies yet."""
        return (
            cls.objects.filter(effective_date__lte=timezone.localdate())
            .order_by("-effective_date")
            .first()
        )

    @property
    def fraction(self):
        """The rate as a fraction for the cost math (12.5 → 0.125)."""
        return percent_to_fraction(self.rate_percent)
