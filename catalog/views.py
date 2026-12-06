from django.db.models import F
from django.views.generic import DetailView, ListView

from .forms import CatalogFilterForm
from .models import Figure

# BR4: figures with no typical price sort last in both directions. Name breaks ties so the order
# (and so the pages) stays stable.
SORT_ORDER = {
    "name": ["name"],
    "-name": ["-name"],
    "release_date": ["release_date", "name"],
    "-release_date": ["-release_date", "name"],
    "price": [F("typical_price").asc(nulls_last=True), "name"],
    "-price": [F("typical_price").desc(nulls_last=True), "name"],
}


class FigureListView(ListView):
    template_name = "catalog/figure_list.html"
    context_object_name = "figures"
    paginate_by = 12

    def get_queryset(self):
        self.form = CatalogFilterForm(self.request.GET)
        self.form.is_valid()
        filters = self.form.cleaned_data
        # BR14: archived figures are hidden from browsing (the detail page still works).
        figures = Figure.objects.filter(archived=False).select_related("series")
        if filters.get("q"):
            figures = figures.filter(name__icontains=filters["q"])
        if filters.get("series"):
            figures = figures.filter(series=filters["series"])
        if filters.get("type"):
            figures = figures.filter(figure_type=filters["type"])
        if filters.get("manufacturer"):
            figures = figures.filter(manufacturer=filters["manufacturer"])
        sort = filters.get("sort") or CatalogFilterForm.DEFAULT_SORT
        return figures.order_by(*SORT_ORDER[sort])

    def paginate_queryset(self, queryset, page_size):
        """Like ListView's, but a bad page number falls back instead of returning a 404:
        anything that isn't a number shows page 1, and a number past the end shows the last page.
        """
        paginator = self.get_paginator(queryset, page_size)
        page = paginator.get_page(self.request.GET.get("page"))
        return paginator, page, page.object_list, page.has_other_pages()

    def get_context_data(self, **kwargs):
        return super().get_context_data(form=self.form, **kwargs)


class FigureDetailView(DetailView):
    template_name = "catalog/figure_detail.html"
    context_object_name = "figure"
    queryset = Figure.objects.select_related("series", "manufacturer").prefetch_related(
        "characters"
    )

    def get_context_data(self, **kwargs):
        # Newest first. Through the reverse relation, so catalog never imports from pricing.
        reports = self.object.price_reports.select_related("store")
        return super().get_context_data(reports=reports, **kwargs)
