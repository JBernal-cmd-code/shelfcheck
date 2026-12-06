from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.views.decorators.http import require_POST
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from .forms import CollectionItemForm, PurchaseForm
from .models import CollectionItem, Purchase


def own_purchases(user):
    """Collectors only ever reach their own purchases; anyone else's is a 404."""
    return Purchase.objects.filter(user=user).select_related("figure__series", "store")


class OwnPurchaseMixin(LoginRequiredMixin):
    def get_queryset(self):
        return own_purchases(self.request.user)


class PurchaseListView(OwnPurchaseMixin, ListView):
    template_name = "collection/purchase_list.html"
    context_object_name = "purchases"
    paginate_by = 20


class PurchaseDetailView(OwnPurchaseMixin, DetailView):
    template_name = "collection/purchase_detail.html"
    context_object_name = "purchase"


class PurchaseCreateView(LoginRequiredMixin, CreateView):
    form_class = PurchaseForm
    template_name = "collection/purchase_form.html"

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["instance"] = Purchase(user=self.request.user)
        return kwargs

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        if self.request.method == "GET":
            form.prefill(self.request.GET)
        return form

    def form_valid(self, form):
        messages.success(self.request, "Your purchase was logged.")
        return super().form_valid(form)


class PurchaseUpdateView(OwnPurchaseMixin, UpdateView):
    form_class = PurchaseForm
    template_name = "collection/purchase_form.html"

    def form_valid(self, form):
        messages.success(self.request, "Your purchase was updated.")
        return super().form_valid(form)


class PurchaseDeleteView(OwnPurchaseMixin, DeleteView):
    template_name = "collection/purchase_confirm_delete.html"
    success_url = reverse_lazy("collection:purchase_list")

    def form_valid(self, form):
        messages.success(self.request, "Your purchase was deleted.")
        return super().form_valid(form)


def change_status(request, pk, change):
    """Run a status rule and report the result as a message. Rule errors never change anything."""
    purchase = get_object_or_404(own_purchases(request.user), pk=pk)
    try:
        success = change(purchase)
    except ValidationError as error:
        for message in error.messages:
            messages.error(request, message)
    else:
        messages.success(request, success)
    return redirect(purchase)


@login_required
@require_POST
def purchase_advance(request, pk):
    """BR7–BR10: move the order forward. Delivery adds the figure to the collection."""

    def advance(purchase):
        purchase.advance_to(request.POST.get("status", ""))
        if purchase.status == Purchase.Status.DELIVERED:
            return "Marked as delivered. The figure was added to your collection."
        return f"Marked as {purchase.get_status_display().lower()}."

    return change_status(request, pk, advance)


@login_required
@require_POST
def purchase_cancel(request, pk):
    """BR8: only before the order ships."""

    def cancel(purchase):
        purchase.cancel()
        return "The order was cancelled."

    return change_status(request, pk, cancel)


# --- Collection -------------------------------------------------------------------------------


def own_items(user):
    """Collectors only ever reach their own collection items; anyone else's is a 404."""
    return CollectionItem.objects.filter(user=user).select_related(
        "figure__series", "purchase__store"
    )


class OwnItemMixin(LoginRequiredMixin):
    def get_queryset(self):
        return own_items(self.request.user)


class ItemListView(OwnItemMixin, ListView):
    template_name = "collection/item_list.html"
    context_object_name = "items"
    paginate_by = 24


class ItemDetailView(OwnItemMixin, DetailView):
    template_name = "collection/item_detail.html"
    context_object_name = "item"


class ItemCreateView(LoginRequiredMixin, CreateView):
    """Add a figure the collector already owns, with no purchase (BR10)."""

    form_class = CollectionItemForm
    template_name = "collection/item_form.html"

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["instance"] = CollectionItem(user=self.request.user)
        return kwargs

    def form_valid(self, form):
        messages.success(self.request, "The figure was added to your collection.")
        return super().form_valid(form)


class ItemUpdateView(OwnItemMixin, UpdateView):
    form_class = CollectionItemForm
    template_name = "collection/item_form.html"

    def form_valid(self, form):
        messages.success(self.request, "Your collection item was updated.")
        return super().form_valid(form)


class ItemDeleteView(OwnItemMixin, DeleteView):
    template_name = "collection/item_confirm_delete.html"
    success_url = reverse_lazy("collection:item_list")

    def form_valid(self, form):
        messages.success(self.request, "The figure was removed from your collection.")
        return super().form_valid(form)
