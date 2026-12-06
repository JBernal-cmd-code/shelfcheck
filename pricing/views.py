from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import get_object_or_404, render
from django.views.generic import CreateView, DeleteView, UpdateView

from catalog.models import Figure, ImportRate

from . import services
from .forms import CompareForm, PriceReportForm
from .models import PriceReport


class ReportCreateView(LoginRequiredMixin, CreateView):
    form_class = PriceReportForm
    template_name = "pricing/report_form.html"

    def dispatch(self, request, *args, **kwargs):
        # Archived figures are hidden from new forms (BR14).
        self.figure = get_object_or_404(Figure, pk=kwargs["pk"], archived=False)
        return super().dispatch(request, *args, **kwargs)

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["instance"] = PriceReport(figure=self.figure, reporter=self.request.user)
        return kwargs

    def get_context_data(self, **kwargs):
        return super().get_context_data(figure=self.figure, **kwargs)

    def form_valid(self, form):
        messages.success(self.request, "Thanks! Your price report was added.")
        return super().form_valid(form)

    def get_success_url(self):
        return self.figure.get_absolute_url()


class OwnReportMixin(LoginRequiredMixin):
    """Collectors can only reach their own reports. Anyone else's is a 404."""

    def get_queryset(self):
        return PriceReport.objects.filter(reporter=self.request.user).select_related("figure")

    def get_context_data(self, **kwargs):
        return super().get_context_data(figure=self.object.figure, **kwargs)

    def get_success_url(self):
        return self.object.figure.get_absolute_url()


class ReportUpdateView(OwnReportMixin, UpdateView):
    form_class = PriceReportForm
    template_name = "pricing/report_form.html"

    def form_valid(self, form):
        messages.success(self.request, "Your price report was updated.")
        return super().form_valid(form)


class ReportDeleteView(OwnReportMixin, DeleteView):
    template_name = "pricing/report_confirm_delete.html"

    def form_valid(self, form):
        messages.success(self.request, "Your price report was deleted.")
        return super().form_valid(form)


def compare(request, pk):
    """BR1/BR15/BR17: the US price next to the itemized Japan total. Calculates only, so visitors
    can use it. HTMX requests get just the breakdown partial."""
    figure = get_object_or_404(Figure.objects.select_related("series"), pk=pk)
    form = CompareForm(request.GET if "yen_price" in request.GET else None)
    current = services.get_current_rate()
    import_rate = ImportRate.current()

    result = store = shipping_yen = None
    if form.is_valid():
        # The chosen store is passed on even without a rate, so its fee warning still shows.
        store = form.cleaned_data["store"]
    if store is not None and current.rate is not None and import_rate is not None:
        override = form.cleaned_data["shipping_yen"]
        shipping_yen = store.default_shipping_yen if override is None else override
        result = services.landed_cost(
            form.cleaned_data["yen_price"],
            current.rate.rate,
            flat_fee_yen=store.flat_fee_yen,
            proxy_percent=store.proxy_percent,
            shipping_yen=shipping_yen,
            import_percent=import_rate.rate_percent,
        )

    context = {
        "figure": figure,
        "form": form,
        "current": current,
        "import_rate": import_rate,
        "result": result,
        "store": store,
        "shipping_yen": shipping_yen,
        "shipping_overridden": result is not None and form.cleaned_data["shipping_yen"] is not None,
        "verdict": services.compare_routes(figure.typical_price, result and result.total),
    }
    # Django 6 template partial: HTMX swaps only the breakdown, so only that is rendered.
    template = "pricing/compare.html#breakdown" if request.htmx else "pricing/compare.html"
    return render(request, template, context)
