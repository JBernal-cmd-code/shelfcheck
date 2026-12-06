from django.urls import path

from . import views

app_name = "pricing"

urlpatterns = [
    path("figures/<int:pk>/reports/new/", views.ReportCreateView.as_view(), name="report_create"),
    path("reports/<int:pk>/edit/", views.ReportUpdateView.as_view(), name="report_update"),
    path("reports/<int:pk>/delete/", views.ReportDeleteView.as_view(), name="report_delete"),
    path("figures/<int:pk>/compare/", views.compare, name="compare"),
]
