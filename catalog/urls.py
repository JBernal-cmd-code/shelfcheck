from django.urls import path

from . import views

app_name = "catalog"

urlpatterns = [
    path("", views.FigureListView.as_view(), name="figure_list"),
    path("figures/<int:pk>/", views.FigureDetailView.as_view(), name="figure_detail"),
    path("suggestions/", views.SuggestionListView.as_view(), name="suggestion_list"),
    path("suggestions/new/", views.SuggestionCreateView.as_view(), name="suggestion_create"),
]
