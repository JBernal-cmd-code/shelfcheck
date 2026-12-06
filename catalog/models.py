from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models, transaction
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


class FigureSuggestion(models.Model):
    """A figure a collector asked to add. It isn't a Figure, so it can't appear anywhere in the
    catalog, compare, reports, purchases, or the collection until the admin approves it and
    approve() creates the real figure. Series, manufacturer, and characters are typed names,
    matched to existing entries (ignoring case) on approval."""

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"

    suggested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="figure_suggestions"
    )
    name = models.CharField(max_length=200)
    series_name = models.CharField("series", max_length=200)
    manufacturer_name = models.CharField("manufacturer", max_length=200)
    characters = models.CharField(
        max_length=500, blank=True, help_text="Separate names with commas."
    )
    figure_type = models.CharField(max_length=20, choices=Figure.FigureType.choices)
    release_date = models.DateField()
    photo = models.ImageField(upload_to="suggestions/", blank=True)
    status = models.CharField(
        max_length=10, choices=Status.choices, default=Status.PENDING, editable=False
    )
    figure = models.OneToOneField(
        Figure,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        editable=False,
        related_name="suggestion",
        help_text="The catalog figure created when this suggestion was approved.",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-pk"]

    def __str__(self):
        return f"{self.name} ({self.series_name})"

    @property
    def character_names(self):
        """The typed character names: trimmed, blanks dropped, repeats (ignoring case) removed."""
        names = {}
        for name in self.characters.split(","):
            name = tidy(name)
            if name:
                names.setdefault(name.casefold(), name)
        return list(names.values())

    def matching_figure(self):
        """A catalog figure with this name in this series (ignoring case), if there is one."""
        return Figure.objects.filter(
            name__iexact=tidy(self.name), series__name__iexact=tidy(self.series_name)
        ).first()

    def clean(self):
        """Catch a figure that's already in the catalog, or that this collector already
        suggested and is still waiting on, before it reaches the admin."""
        super().clean()
        if self.status != self.Status.PENDING or not (self.name and self.series_name):
            return
        figure = self.matching_figure()
        if figure is not None:
            raise ValidationError(
                {"name": f"“{figure.name}” is already in the catalog under {figure.series}."}
            )
        waiting = FigureSuggestion.objects.filter(
            suggested_by_id=self.suggested_by_id,
            status=self.Status.PENDING,
            name__iexact=tidy(self.name),
            series_name__iexact=tidy(self.series_name),
        ).exclude(pk=self.pk)
        if self.suggested_by_id and waiting.exists():
            raise ValidationError(
                {"name": "You already suggested this figure. It's waiting for the admin."}
            )

    def approve(self):
        """Create the catalog figure. Series, manufacturer, and characters reuse an existing
        entry with the same name (ignoring case, archived ones included, since names are
        unique) or are created. Only a pending suggestion can be approved."""
        self.require_pending("approved")
        if self.matching_figure() is not None:
            raise ValidationError(f"“{self}” is already in the catalog.")
        with transaction.atomic():
            figure = Figure(
                name=tidy(self.name),
                series=named(Series, self.series_name),
                manufacturer=named(Manufacturer, self.manufacturer_name),
                figure_type=self.figure_type,
                release_date=self.release_date,
                photo=self.photo.name,
            )
            figure.full_clean()
            figure.save()
            figure.characters.set([named(Character, name) for name in self.character_names])
            self.status = self.Status.APPROVED
            self.figure = figure
            self.save(update_fields=["status", "figure"])
        return figure

    def reject(self):
        """Only a pending suggestion can be rejected. An approved one's figure may already be
        in collectors' records, so it's archived instead (BR14)."""
        self.require_pending("rejected")
        self.status = self.Status.REJECTED
        self.save(update_fields=["status"])

    def require_pending(self, action):
        if self.status != self.Status.PENDING:
            raise ValidationError(
                f"“{self}” is already {self.get_status_display().lower()}. Only pending "
                f"suggestions can be {action}."
            )


def tidy(name):
    """Trim a typed name and collapse repeated spaces."""
    return " ".join(name.split())


def named(model, name):
    """The Series, Manufacturer, or Character with this name (ignoring case and extra spaces),
    created if there isn't one."""
    name = tidy(name)
    return model.objects.filter(name__iexact=name).first() or model.objects.create(name=name)
