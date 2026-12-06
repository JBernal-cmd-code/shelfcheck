from django.urls import path

from . import views

app_name = "collection"

urlpatterns = [
    path("purchases/", views.PurchaseListView.as_view(), name="purchase_list"),
    path("purchases/new/", views.PurchaseCreateView.as_view(), name="purchase_create"),
    path("purchases/<int:pk>/", views.PurchaseDetailView.as_view(), name="purchase_detail"),
    path("purchases/<int:pk>/edit/", views.PurchaseUpdateView.as_view(), name="purchase_update"),
    path("purchases/<int:pk>/delete/", views.PurchaseDeleteView.as_view(), name="purchase_delete"),
    path("purchases/<int:pk>/status/", views.purchase_advance, name="purchase_advance"),
    path("purchases/<int:pk>/cancel/", views.purchase_cancel, name="purchase_cancel"),
    path("collection/", views.ItemListView.as_view(), name="item_list"),
    path("collection/new/", views.ItemCreateView.as_view(), name="item_create"),
    path("collection/<int:pk>/", views.ItemDetailView.as_view(), name="item_detail"),
    path("collection/<int:pk>/edit/", views.ItemUpdateView.as_view(), name="item_update"),
    path("collection/<int:pk>/delete/", views.ItemDeleteView.as_view(), name="item_delete"),
]
