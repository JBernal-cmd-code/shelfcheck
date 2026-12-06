from django.contrib import admin, messages
from django.utils.html import format_html

from .models import Character, Figure, ImportRate, Manufacturer, Series, Store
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
