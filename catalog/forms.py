from django import forms

from .models import Figure, Manufacturer, Series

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
