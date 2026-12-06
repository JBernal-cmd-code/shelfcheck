from django import forms

from .models import Figure, FigureSuggestion, Manufacturer, Series

SELECT = {"class": "select select-bordered w-full"}


class CatalogFilterForm(forms.Form):
    """The search, filter, and sort bar above the catalog grid.

    Every field is optional. A value that doesn't validate (an unknown sort, a series that doesn't
    exist or is archived) is simply left out of cleaned_data, so the list falls back to its
    default instead of failing.
    """

    SORT_CHOICES = [
        ("name", "Name (A–Z)"),
        ("-name", "Name (Z–A)"),
        ("release_date", "Release date (oldest)"),
        ("-release_date", "Release date (newest)"),
        ("price", "Typical price (low to high)"),
        ("-price", "Typical price (high to low)"),
    ]
    DEFAULT_SORT = "name"

    q = forms.CharField(
        required=False,
        label="Search",
        widget=forms.SearchInput(
            attrs={"class": "input input-bordered w-full", "placeholder": "Search figures"}
        ),
    )
    series = forms.ModelChoiceField(
        queryset=Series.objects.filter(archived=False),
        required=False,
        empty_label="All series",
        widget=forms.Select(attrs=SELECT),
    )
    type = forms.ChoiceField(
        choices=[("", "All types"), *Figure.FigureType.choices],
        required=False,
        widget=forms.Select(attrs=SELECT),
    )
    manufacturer = forms.ModelChoiceField(
        queryset=Manufacturer.objects.filter(archived=False),
        required=False,
        empty_label="All manufacturers",
        widget=forms.Select(attrs=SELECT),
    )
    sort = forms.ChoiceField(
        choices=SORT_CHOICES, required=False, widget=forms.Select(attrs=SELECT)
    )


OTHER = "__other__"


class SuggestionForm(forms.ModelForm):
    """A collector's figure suggestion. The collector comes from the view, and the status only
    changes through FigureSuggestion.approve() and reject() in the admin.

    Series and manufacturer are each a dropdown of the existing (non-archived) names plus
    "Other (type a new one)", and a text box for the new name. clean() turns each pair back into
    the suggestion's series_name / manufacturer_name, so approve() still reuses existing names
    and creates new ones. With JavaScript the text box only shows for "Other"; without it the
    box is always shown, so a typed name with nothing picked is accepted too.
    """

    # (field prefix, model field, catalog model, label)
    NAMED = [
        ("series", "series_name", Series, "Series"),
        ("manufacturer", "manufacturer_name", Manufacturer, "Manufacturer"),
    ]

    series_choice = forms.ChoiceField(label="Series", required=False)
    series_new = forms.CharField(label="New series name", required=False, max_length=200)
    manufacturer_choice = forms.ChoiceField(label="Manufacturer", required=False)
    manufacturer_new = forms.CharField(
        label="New manufacturer name", required=False, max_length=200
    )

    field_order = [
        "name",
        "series_choice",
        "series_new",
        "manufacturer_choice",
        "manufacturer_new",
        "characters",
        "figure_type",
        "release_date",
        "photo",
    ]

    class Meta:
        model = FigureSuggestion
        fields = ["name", "characters", "figure_type", "release_date", "photo"]
        labels = {
            "name": "Figure name",
            "figure_type": "Type",
            "photo": "Photo (optional)",
        }
        help_texts = {
            "name": "As the store lists it, e.g. “Frieren 1/7 Scale Figure”.",
            "characters": "Separate names with commas, e.g. “Frieren, Fern”.",
            "release_date": "Use the announced date for a figure that isn't out yet.",
            "photo": "A JPG, PNG, GIF or WebP image. Store photos work well.",
        }
        widgets = {
            "name": forms.TextInput(attrs={"class": "input w-full"}),
            "characters": forms.TextInput(attrs={"class": "input w-full"}),
            "figure_type": forms.Select(attrs={"class": "select w-full"}),
            "release_date": forms.DateInput(
                attrs={"class": "input w-full", "type": "date"}, format="%Y-%m-%d"
            ),
            "photo": forms.ClearableFileInput(
                attrs={"class": "file-input w-full", "accept": "image/*"}
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for prefix, _, model, label in self.NAMED:
            names = model.objects.filter(archived=False).values_list("name", flat=True)
            choice = self.fields[f"{prefix}_choice"]
            choice.choices = [
                ("", f"Choose a {label.lower()}"),
                *((name, name) for name in names),
                (OTHER, "Other (type a new one)"),
            ]
            choice.widget.attrs = {"class": "select w-full", "data-other-select": prefix}
            new = self.fields[f"{prefix}_new"]
            new.widget.attrs = {"class": "input w-full", "data-other-input": prefix}
            new.help_text = (
                f"Only for “Other”. Leave it blank when you pick a {label.lower()} from the list."
            )

    def clean(self):
        cleaned = super().clean()
        for prefix, model_field, _, label in self.NAMED:
            picked = cleaned.get(f"{prefix}_choice", "")
            typed = " ".join(cleaned.get(f"{prefix}_new", "").split())
            if f"{prefix}_choice" in self.errors:
                continue
            if picked and picked != OTHER:
                if typed:
                    self.add_error(
                        f"{prefix}_new",
                        f"Leave this blank when you pick a {label.lower()} from the list, or "
                        "choose “Other (type a new one)”.",
                    )
                    continue
                name = picked
            elif typed:
                name = typed  # "Other", or a name typed with nothing picked (no JavaScript)
            elif picked == OTHER:
                self.add_error(f"{prefix}_new", f"Type the new {label.lower()} name.")
                continue
            else:
                self.add_error(
                    f"{prefix}_choice", f"Choose a {label.lower()}, or pick “Other” and type one."
                )
                continue
            # Set before the model's own clean() runs, which checks for duplicates by series.
            setattr(self.instance, model_field, name)
        return cleaned
