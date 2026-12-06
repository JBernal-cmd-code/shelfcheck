from django.contrib import admin

from catalog.models import Store
from catalog.money import format_usd

from .models import ExchangeRate, PriceReport


@admin.register(PriceReport)
class PriceReportAdmin(admin.ModelAdmin):
    """Admins can find and delete any report, e.g. a $1,800 typo. Deleting (one or "Delete
    selected") recalculates the typical price through the model signals."""

    list_display = [
        "figure",
        "store",
        "price_usd",
        "date_seen",
        "reporter",
        "marked_up",
        "created_at",
    ]
    list_filter = ["store", "date_seen"]
    search_fields = ["figure__name", "store__name", "reporter__username"]
    list_select_related = ["figure", "store", "reporter"]
    date_hierarchy = "date_seen"
    readonly_fields = ["created_at"]

    @admin.display(description="Price (USD)", ordering="price")
    def price_usd(self, obj):
        return format_usd(obj.price)

    @admin.display(boolean=True, description="Marked up")
    def marked_up(self, obj):
        return obj.is_marked_up

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == "store":
            kwargs["queryset"] = Store.objects.filter(region=Store.Region.US)
        return super().formfield_for_foreignkey(db_field, request, **kwargs)


@admin.register(ExchangeRate)
class ExchangeRateAdmin(admin.ModelAdmin):
    """One row per fetch; the newest is current. Add a manual rate here when the API is down and
    nothing is saved (BR15). Edit "fetched at" to make a rate older for testing the fallback."""

    list_display = ["rate_display", "rate_date", "fetched_at", "source"]
    list_filter = ["source"]
    date_hierarchy = "rate_date"
    fields = ["rate", "rate_date", "fetched_at", "source"]

    @admin.display(description="Rate (1 ¥ in USD)", ordering="rate")
    def rate_display(self, obj):
        return f"${obj.rate_display}"
