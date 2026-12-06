from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import get_object_or_404
from django.views.generic import CreateView, DeleteView, UpdateView

from catalog.models import Figure

from .forms import PriceReportForm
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
