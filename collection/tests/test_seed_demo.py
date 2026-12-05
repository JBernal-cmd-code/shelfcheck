import pytest
from django.core.management import call_command

from catalog.models import Character, Figure, ImportRate, Manufacturer, Series, Store

SEEDED_MODELS = [Series, Manufacturer, Character, Figure, Store, ImportRate]


def row_counts():
    counts = {model.__name__: model.objects.count() for model in SEEDED_MODELS}
    counts["Figure.characters"] = Figure.characters.through.objects.count()
    return counts


@pytest.mark.django_db
def test_seed_demo_twice_gives_the_same_row_counts():
    call_command("seed_demo")
    first = row_counts()
    assert all(count > 0 for count in first.values()), first

    call_command("seed_demo")
    assert row_counts() == first
