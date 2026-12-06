"""The admin reviews figure suggestions: a pending filter, and approve/reject actions that go
through the model's rules."""

from datetime import date

import pytest
from django.urls import reverse

from catalog.models import Figure, FigureSuggestion

CHANGELIST = "admin:catalog_figuresuggestion_changelist"


@pytest.fixture
def make_suggestion(collector):
    def make(name, **fields):
        fields.setdefault("series_name", "Frieren")
        fields.setdefault("manufacturer_name", "Kotobukiya")
        fields.setdefault("figure_type", "scale")
        fields.setdefault("release_date", date(2027, 3, 31))
        return FigureSuggestion.objects.create(suggested_by=collector, name=name, **fields)

    return make


def run_action(client, action, *suggestions):
    return client.post(
        reverse(CHANGELIST),
        {"action": action, "_selected_action": [s.pk for s in suggestions]},
        follow=True,
    )


@pytest.mark.django_db
def test_admin_can_filter_to_pending_suggestions(admin_client, make_suggestion):
    pending = make_suggestion("Himmel 1/7")
    make_suggestion("Typo Figure").reject()

    response = admin_client.get(reverse(CHANGELIST), {"status__exact": "pending"})

    assert list(response.context["cl"].result_list) == [pending]


@pytest.mark.django_db
def test_approve_action_adds_the_figure_to_the_catalog(admin_client, make_suggestion):
    suggestion = make_suggestion("Himmel 1/7", characters="Himmel")

    response = run_action(admin_client, "approve_selected", suggestion)

    suggestion.refresh_from_db()
    assert suggestion.status == FigureSuggestion.Status.APPROVED
    assert suggestion.figure == Figure.objects.get(name="Himmel 1/7")
    assert "Approved 1 suggestion." in response.text


@pytest.mark.django_db
def test_reject_action_keeps_it_out_of_the_catalog(admin_client, make_suggestion):
    suggestion = make_suggestion("Typo Figure")

    response = run_action(admin_client, "reject_selected", suggestion)

    suggestion.refresh_from_db()
    assert suggestion.status == FigureSuggestion.Status.REJECTED
    assert not Figure.objects.exists()
    assert "Rejected 1 suggestion." in response.text


@pytest.mark.django_db
def test_approving_a_mixed_selection_skips_reviewed_ones_without_duplicates(
    admin_client, make_suggestion
):
    already = make_suggestion("Himmel 1/7")
    already.approve()
    rejected = make_suggestion("Typo Figure")
    rejected.reject()
    pending = make_suggestion("Fern 1/7")

    response = run_action(admin_client, "approve_selected", already, rejected, pending)

    assert sorted(Figure.objects.values_list("name", flat=True)) == ["Fern 1/7", "Himmel 1/7"]
    assert "Approved 1 suggestion." in response.text
    assert "Only pending suggestions can be approved" in response.text


@pytest.mark.django_db
def test_approving_a_figure_that_is_already_in_the_catalog_reports_an_error(
    admin_client, make_suggestion, make_figure
):
    make_figure("Himmel 1/7", series="Frieren")
    suggestion = make_suggestion("Himmel 1/7")

    response = run_action(admin_client, "approve_selected", suggestion)

    suggestion.refresh_from_db()
    assert suggestion.status == FigureSuggestion.Status.PENDING
    assert Figure.objects.count() == 1
    assert "already in the catalog" in response.text


@pytest.mark.django_db
def test_admin_can_fix_a_pending_suggestion_but_not_a_reviewed_one(admin_client, make_suggestion):
    pending = make_suggestion("Himmell 1/7")
    reviewed = make_suggestion("Typo Figure")
    reviewed.reject()

    def change_url(suggestion):
        return reverse("admin:catalog_figuresuggestion_change", args=[suggestion.pk])

    assert 'name="name"' in admin_client.get(change_url(pending)).text
    assert 'name="name"' not in admin_client.get(change_url(reviewed)).text
    # The admin adds figures directly in Figures, not as suggestions.
    assert admin_client.get(reverse("admin:catalog_figuresuggestion_add")).status_code == 403


@pytest.mark.django_db
def test_non_staff_users_cannot_review_suggestions(client, collector, make_suggestion):
    suggestion = make_suggestion("Himmel 1/7")
    client.force_login(collector)

    response = run_action(client, "approve_selected", suggestion)

    suggestion.refresh_from_db()
    assert suggestion.status == FigureSuggestion.Status.PENDING
    assert "admin/login" in response.redirect_chain[0][0]
