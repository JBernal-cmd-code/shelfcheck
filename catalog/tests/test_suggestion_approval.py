"""Approving a figure suggestion creates the real catalog figure; only pending suggestions can be
approved or rejected."""

from datetime import date
from io import BytesIO

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image

from catalog.models import Character, Figure, FigureSuggestion, Manufacturer, Series


def png(name="himmel.png"):
    buffer = BytesIO()
    Image.new("RGB", (4, 4), "white").save(buffer, "PNG")
    return SimpleUploadedFile(name, buffer.getvalue(), "image/png")


@pytest.fixture
def make_suggestion(collector):
    def make(**fields):
        fields.setdefault("name", "Himmel 1/7 Scale Figure")
        fields.setdefault("series_name", "Frieren")
        fields.setdefault("manufacturer_name", "Kotobukiya")
        fields.setdefault("characters", "Himmel")
        fields.setdefault("figure_type", Figure.FigureType.SCALE)
        fields.setdefault("release_date", date(2027, 3, 31))
        return FigureSuggestion.objects.create(suggested_by=collector, **fields)

    return make


@pytest.mark.django_db
def test_approving_creates_a_catalog_figure_reusing_existing_entries_by_name(
    make_figure, make_suggestion
):
    existing = make_figure("Frieren 1/7 Scale Figure", series="Frieren", characters=["Frieren"])
    suggestion = make_suggestion(
        series_name="  FRIEREN ",  # matches the existing series, ignoring case and spaces
        manufacturer_name="Kotobukiya",  # new
        characters="frieren, Himmel, , himmel",  # one existing, one new, blanks and repeats
        photo=png(),
    )

    suggestion.approve()

    suggestion.refresh_from_db()
    assert Figure.objects.filter(name="Himmel 1/7 Scale Figure").exists()
    figure = Figure.objects.get(name="Himmel 1/7 Scale Figure")
    assert suggestion.status == FigureSuggestion.Status.APPROVED
    assert suggestion.figure == figure
    assert figure.series == existing.series
    assert figure.manufacturer == Manufacturer.objects.get(name="Kotobukiya")
    assert sorted(c.name for c in figure.characters.all()) == ["Frieren", "Himmel"]
    assert Series.objects.count() == 1
    assert Character.objects.count() == 2
    assert (figure.figure_type, figure.release_date) == ("scale", date(2027, 3, 31))
    assert figure.photo.name == suggestion.photo.name
    assert not figure.archived and figure in Figure.objects.filter(archived=False)


@pytest.mark.django_db
def test_only_pending_suggestions_can_be_approved_or_rejected(make_suggestion):
    from django.core.exceptions import ValidationError

    rejected = make_suggestion(name="Typo Figure")
    rejected.reject()
    rejected.refresh_from_db()
    assert rejected.status == FigureSuggestion.Status.REJECTED

    with pytest.raises(ValidationError):
        rejected.approve()
    with pytest.raises(ValidationError):
        rejected.reject()

    approved = make_suggestion()
    approved.approve()
    with pytest.raises(ValidationError):
        approved.approve()
    with pytest.raises(ValidationError):
        approved.reject()

    approved.refresh_from_db()
    assert approved.status == FigureSuggestion.Status.APPROVED
    assert Figure.objects.count() == 1  # no duplicate, and nothing for the rejected one
    assert not Figure.objects.filter(name="Typo Figure").exists()
