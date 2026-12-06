from django import forms
from django.db.models import Q

from catalog.models import Figure, Store
from pricing.forms import DaisyErrorsMixin, DateInput

from .models import Purchase


class PurchaseForm(DaisyErrorsMixin, forms.ModelForm):
    """The collector's purchase form. The collector comes from the view. Status isn't a field:
    it only changes through Purchase.advance_to() and cancel() (BR7–BR10)."""

    class Meta:
        model = Purchase
        fields = [
            "figure",
            "store",
            "order_date",
            "is_preorder",
            "yen_price",
            "estimated_cost",
            "actual_cost",
        ]
        labels = {
            "yen_price": "Price in yen (¥)",
            "estimated_cost": "Estimated cost (USD)",
            "actual_cost": "Actual cost (USD)",
            "is_preorder": "This is a preorder",
        }
        help_texts = {
            "yen_price": "Japan stores only. Leave blank for US stores.",
        }
        widgets = {
            "figure": forms.Select(attrs={"class": "select w-full"}),
            "store": forms.Select(attrs={"class": "select w-full"}),
            "order_date": DateInput(attrs={"class": "input w-full"}),
            "is_preorder": forms.CheckboxInput(attrs={"class": "checkbox checkbox-primary"}),
            "yen_price": forms.NumberInput(
                attrs={"class": "input w-full", "min": "1", "step": "1"}
            ),
            "estimated_cost": forms.NumberInput(
                attrs={"class": "input w-full", "min": "0.01", "step": "0.01"}
            ),
            "actual_cost": forms.NumberInput(
                attrs={"class": "input w-full", "min": "0.01", "step": "0.01"}
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # BR14: archived entries aren't offered on new forms. When editing, the purchase's own
        # figure and store stay choices even if they were archived later.
        figures = Q(archived=False)
        stores = Q(archived=False)
        if self.instance.figure_id:
            figures |= Q(pk=self.instance.figure_id)
        if self.instance.store_id:
            stores |= Q(pk=self.instance.store_id)
        self.fields["figure"].queryset = Figure.objects.filter(figures).select_related("series")
        self.fields["store"].queryset = Store.objects.filter(stores)
        self.fields["figure"].empty_label = "Choose a figure"
        self.fields["store"].empty_label = "Choose a store"
        self.fields["store"].label_from_instance = lambda s: f"{s} ({s.get_region_display()})"
