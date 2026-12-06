from django import forms
from django.db.models import Q
from django.utils import timezone

from catalog.models import Store

from .models import PriceReport


class DateInput(forms.DateInput):
    input_type = "date"

    def __init__(self, attrs=None):
        super().__init__(attrs, format="%Y-%m-%d")


class PriceReportForm(forms.ModelForm):
    """The collector's report form. The figure and reporter come from the view, not the form."""

    class Meta:
        model = PriceReport
        fields = ["store", "price", "date_seen"]
        labels = {"store": "US store", "price": "Price (USD)", "date_seen": "Date seen"}
        widgets = {
            "store": forms.Select(attrs={"class": "select w-full"}),
            "price": forms.NumberInput(attrs={"class": "input w-full", "min": "0.01"}),
            "date_seen": DateInput(attrs={"class": "input w-full"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        today = timezone.localdate()
        self.fields["date_seen"].widget.attrs["max"] = today.isoformat()
        if not self.instance.pk:
            self.fields["date_seen"].initial = today
        # BR5 + BR14: only US stores that aren't archived. When editing, the report's own store
        # stays a choice even if it was archived later, so the edit can still be saved.
        stores = Q(region=Store.Region.US, archived=False)
        if self.instance.store_id:
            stores |= Q(pk=self.instance.store_id)
        self.fields["store"].queryset = Store.objects.filter(stores)
        self.fields["store"].empty_label = "Choose a store"

    def full_clean(self):
        super().full_clean()
        # Inline error styling for DaisyUI inputs.
        for name in self.errors:
            if name in self.fields:
                widget = self.fields[name].widget
                # Full class names (not built from parts) so Tailwind finds them in this file.
                error = "select-error" if isinstance(widget, forms.Select) else "input-error"
                widget.attrs["class"] = f"{widget.attrs.get('class', '')} {error}"
