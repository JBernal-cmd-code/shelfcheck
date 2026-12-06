from django import forms
from django.db.models import Q
from django.utils import timezone

from catalog.models import Store

from .models import PriceReport


class DateInput(forms.DateInput):
    input_type = "date"

    def __init__(self, attrs=None):
        super().__init__(attrs, format="%Y-%m-%d")


class DaisyErrorsMixin:
    """Inline error styling for DaisyUI inputs on fields that fail validation."""

    def full_clean(self):
        super().full_clean()
        for name in self.errors:
            if name in self.fields:
                widget = self.fields[name].widget
                # Full class names (not built from parts) so Tailwind finds them in this file.
                error = "select-error" if isinstance(widget, forms.Select) else "input-error"
                widget.attrs["class"] = f"{widget.attrs.get('class', '')} {error}"


class PriceReportForm(DaisyErrorsMixin, forms.ModelForm):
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


class CompareForm(forms.Form):
    """The compare page's GET form. It only calculates and never saves (BR17)."""

    yen_price = forms.DecimalField(
        label="Price in yen (¥)",
        min_value=1,
        max_digits=10,
        decimal_places=0,
        error_messages={
            "required": "Enter the yen price.",
            "invalid": "Enter the yen price as a whole number, like 19800.",
            "min_value": "Enter a yen price greater than ¥0.",
            "max_decimal_places": "Yen prices are whole numbers, like 19800.",
        },
        widget=forms.NumberInput(
            attrs={"class": "input w-full", "min": "1", "step": "1", "placeholder": "19800"}
        ),
    )
    store = forms.ModelChoiceField(
        label="Japan store",
        queryset=Store.objects.none(),
        empty_label=None,
        error_messages={"invalid_choice": "Choose one of the Japan stores."},
        widget=forms.Select(attrs={"class": "select w-full"}),
    )
    shipping_yen = forms.DecimalField(
        label="Shipping override (¥)",
        required=False,
        min_value=0,
        max_digits=10,
        decimal_places=0,
        help_text="Leave blank to use the store's default shipping.",
        error_messages={
            "invalid": "Enter shipping as a whole number of yen, like 6000.",
            "min_value": "Shipping can't be negative.",
            "max_decimal_places": "Shipping is a whole number of yen, like 6000.",
        },
        widget=forms.NumberInput(
            attrs={"class": "input w-full", "min": "0", "step": "1", "placeholder": "Store default"}
        ),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Japan stores only, and not archived ones (BR14).
        self.fields["store"].queryset = Store.objects.filter(
            region=Store.Region.JAPAN, archived=False
        )
