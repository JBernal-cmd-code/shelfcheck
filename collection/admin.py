from django.contrib import admin

from catalog.money import format_usd

from .models import CollectionItem, Purchase


@admin.register(Purchase)
class PurchaseAdmin(admin.ModelAdmin):
    """Status and locked rates are read-only: status changes go through the model's status
    rules (BR7–BR10), and locked rates are copied when a Japan purchase is saved (BR11)."""

    list_display = [
        "figure",
        "store",
        "user",
        "order_date",
        "status",
        "estimated",
        "actual",
        "over_estimate",
    ]
    list_filter = ["status", "is_preorder", "store"]
    search_fields = ["figure__name", "store__name", "user__username"]
    list_select_related = ["figure", "store", "user"]
    date_hierarchy = "order_date"
    readonly_fields = ["status", "locked_exchange_rate", "locked_import_rate"]
    autocomplete_fields = ["figure", "store"]

    @admin.display(description="Estimated", ordering="estimated_cost")
    def estimated(self, obj):
        return format_usd(obj.estimated_cost)

    @admin.display(description="Actual", ordering="actual_cost")
    def actual(self, obj):
        return format_usd(obj.actual_cost)

    @admin.display(boolean=True, description="Over estimate")
    def over_estimate(self, obj):
        return obj.is_over_estimate


@admin.register(CollectionItem)
class CollectionItemAdmin(admin.ModelAdmin):
    list_display = ["figure", "user", "date_added", "purchase"]
    search_fields = ["figure__name", "user__username"]
    list_select_related = ["figure", "user", "purchase"]
    date_hierarchy = "date_added"
    autocomplete_fields = ["figure", "purchase"]
