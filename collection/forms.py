from django import forms
from django.core.exceptions import ValidationError
from django.db.models import Q

from catalog.models import Figure, Store
from pricing.forms import DaisyErrorsMixin, DateInput

from .models import CollectionItem, Purchase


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

    PREFILL_FIELDS = ["figure", "store", "yen_price", "estimated_cost"]

    def prefill(self, query):
        """Start an unbound form from the compare page's "Log purchase from this estimate" link.

        Each value goes through its field's own validation, and anything that fails (a store
        that doesn't exist or is archived, a typo'd price) is just left out, so a hand-edited
        URL never crashes the page. A yen price is dropped for a US store (BR11).
        """
        cleaned = {}
        for name in self.PREFILL_FIELDS:
            if not query.get(name):
                continue
            try:
                value = self.fields[name].clean(query[name])
                # The model's own validators too (e.g. prices above zero), which the form field
                # alone doesn't run.
                Purchase._meta.get_field(name).run_validators(getattr(value, "pk", value))
                cleaned[name] = value
            except ValidationError:
                continue
        store = cleaned.get("store")
        if store is not None and not store.is_japan:
            cleaned.pop("yen_price", None)
        for name, value in cleaned.items():
            self.initial[name] = getattr(value, "pk", value)


class CollectionItemForm(DaisyErrorsMixin, forms.ModelForm):
    """The collector's form for a figure they own. The collector comes from the view. An item
    created by a delivery keeps its figure: it has to match the purchase it came from."""

    class Meta:
        model = CollectionItem
        fields = ["figure", "date_added", "photo", "notes"]
        labels = {
            "date_added": "Date added",
            "photo": "Photo of your copy",
        }
        help_texts = {
            "photo": "Optional. A JPG, PNG, GIF or WebP image of your own figure.",
        }
        widgets = {
            "figure": forms.Select(attrs={"class": "select w-full"}),
            "date_added": DateInput(attrs={"class": "input w-full"}),
            "photo": forms.ClearableFileInput(
                attrs={"class": "file-input w-full", "accept": "image/*"}
            ),
            "notes": forms.Textarea(attrs={"class": "textarea w-full", "rows": 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        figures = Q(archived=False)
        if self.instance.figure_id:
            figures |= Q(pk=self.instance.figure_id)
        figure = self.fields["figure"]
        figure.queryset = Figure.objects.filter(figures).select_related("series")
        figure.empty_label = "Choose a figure"
        if self.instance.purchase_id:
            figure.disabled = True
            figure.help_text = "This figure came from a delivered order, so it can't be changed."
