from django.contrib import admin, messages
from django.core.exceptions import ValidationError
from django.template.defaultfilters import pluralize
from django.urls import reverse
from django.utils.html import format_html

from .models import Character, Figure, FigureSuggestion, ImportRate, Manufacturer, Series, Store
from .money import format_usd


def show_percent(value):
    """Same number as the edit box (two decimals), plus a % sign."""
    return "-" if value is None else f"{value:.2f}%"


@admin.action(description="Archive selected")
def archive_selected(modeladmin, request, queryset):
    """BR14: hide entries from browsing without deleting them."""
    count = queryset.update(archived=True)
    modeladmin.message_user(request, f"Archived {count} entries.", messages.SUCCESS)


class ArchivableAdmin(admin.ModelAdmin):
    """Shared admin for catalog entries that can be archived.

    Deleting an entry that collectors' records use is blocked by the PROTECT foreign keys:
    the admin shows the "cannot delete" page listing the protected records.
    """

    actions = [archive_selected]
    list_display = ["name", "archived"]
    list_filter = ["archived"]
    search_fields = ["name"]


@admin.register(Series)
class SeriesAdmin(ArchivableAdmin):
    pass


@admin.register(Manufacturer)
class ManufacturerAdmin(ArchivableAdmin):
    pass


@admin.register(Character)
class CharacterAdmin(ArchivableAdmin):
    pass


@admin.register(Figure)
class FigureAdmin(ArchivableAdmin):
    list_display = [
        "name",
        "series",
        "manufacturer",
        "figure_type",
        "release_date",
        "typical_us_price",
        "archived",
    ]
    list_filter = ["figure_type", "series", "manufacturer", "archived"]
    search_fields = ["name", "series__name", "manufacturer__name", "characters__name"]
    list_select_related = ["series", "manufacturer"]
    filter_horizontal = ["characters"]
    readonly_fields = ["photo_preview", "typical_us_price", "report_count"]
    fields = [
        "name",
        "series",
        "manufacturer",
        "characters",
        "figure_type",
        "release_date",
        "photo",
        "photo_preview",
        "typical_us_price",
        "report_count",
        "archived",
    ]

    @admin.display(description="Typical price", ordering="typical_price")
    def typical_us_price(self, obj):
        return format_usd(obj.typical_price)

    @admin.display(description="Current photo")
    def photo_preview(self, obj):
        if obj.photo:
            return format_html(
                '<a href="{0}"><img src="{0}" alt="" style="max-height: 160px"></a>', obj.photo.url
            )
        return "No photo"


@admin.register(Store)
class StoreAdmin(ArchivableAdmin):
    list_display = [
        "name",
        "region",
        "flat_fee_yen",
        "proxy_fee",
        "default_shipping_yen",
        "archived",
    ]
    list_filter = ["region", "archived"]
    fieldsets = [
        (None, {"fields": ["name", "region", "archived"]}),
        (
            "Japan store fees",
            {
                "fields": list(Store.JAPAN_FEE_FIELDS),
                "description": "Japan stores only, and required for them. "
                "Leave blank for US stores; any values are cleared on save.",
            },
        ),
    ]

    @admin.display(description="Proxy fee (%)", ordering="proxy_percent")
    def proxy_fee(self, obj):
        return show_percent(obj.proxy_percent)


@admin.register(ImportRate)
class ImportRateAdmin(admin.ModelAdmin):
    list_display = ["import_rate", "effective_date", "note"]
    search_fields = ["note"]
    date_hierarchy = "effective_date"

    @admin.display(description="Import rate (%)", ordering="rate_percent")
    def import_rate(self, obj):
        return show_percent(obj.rate_percent)


def review_selected(modeladmin, request, queryset, method, done):
    """Run approve() or reject() on each selected suggestion. Ones that can't be reviewed (not
    pending, already in the catalog) are reported and left unchanged."""
    count = 0
    for suggestion in queryset.select_related("suggested_by"):
        try:
            getattr(suggestion, method)()
        except ValidationError as error:
            for message in error.messages:
                modeladmin.message_user(request, message, messages.ERROR)
        else:
            count += 1
    if count:
        modeladmin.message_user(
            request, f"{done} {count} suggestion{pluralize(count)}.", messages.SUCCESS
        )


@admin.action(description="Approve selected (add to the catalog)")
def approve_selected(modeladmin, request, queryset):
    review_selected(modeladmin, request, queryset, "approve", "Approved")


@admin.action(description="Reject selected")
def reject_selected(modeladmin, request, queryset):
    review_selected(modeladmin, request, queryset, "reject", "Rejected")


@admin.register(FigureSuggestion)
class FigureSuggestionAdmin(admin.ModelAdmin):
    """Collectors' figure suggestions. Fix typos while a suggestion is pending, then approve it
    (which creates the catalog figure) or reject it. Reviewed suggestions are read-only."""

    list_display = [
        "name",
        "series_name",
        "manufacturer_name",
        "figure_type",
        "release_date",
        "suggested_by",
        "status",
        "created_at",
    ]
    list_filter = ["status", "figure_type"]
    search_fields = ["name", "series_name", "manufacturer_name", "suggested_by__username"]
    list_select_related = ["suggested_by"]
    actions = [approve_selected, reject_selected]
    fields = [
        "name",
        "series_name",
        "manufacturer_name",
        "characters",
        "figure_type",
        "release_date",
        "photo",
        "photo_preview",
        "suggested_by",
        "status",
        "catalog_figure",
        "created_at",
    ]
    readonly_fields = ["photo_preview", "suggested_by", "status", "catalog_figure", "created_at"]

    def get_readonly_fields(self, request, obj=None):
        if obj is not None and obj.status != FigureSuggestion.Status.PENDING:
            return self.fields
        return self.readonly_fields

    def has_add_permission(self, request):
        # Suggestions come from collectors; the admin adds figures directly in Figures.
        return False

    @admin.display(description="Photo")
    def photo_preview(self, obj):
        return FigureAdmin.photo_preview(self, obj)

    @admin.display(description="Catalog figure")
    def catalog_figure(self, obj):
        if obj.figure is None:
            return "-"
        url = reverse("admin:catalog_figure_change", args=[obj.figure.pk])
        return format_html('<a href="{}">{}</a>', url, obj.figure)
