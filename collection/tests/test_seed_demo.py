from io import StringIO

import pytest
from django.core.management import call_command

from catalog.models import Character, Figure, ImportRate, Manufacturer, Series, Store
from catalog.views import FigureListView
from collection.management.commands import seed_demo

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


def photo_names():
    return dict(Figure.objects.exclude(photo="").values_list("name", "photo"))


@pytest.mark.django_db
def test_seed_demo_attaches_every_generated_photo_to_its_figure(media_root):
    call_command("seed_demo")

    photos = photo_names()
    assert set(photos) == set(seed_demo.SEED_PHOTOS.values())
    for figure in Figure.objects.exclude(photo=""):
        assert (media_root / figure.photo.name).is_file()


@pytest.mark.django_db
def test_seed_demo_rerun_does_not_copy_photos_again(media_root):
    call_command("seed_demo")
    first = photo_names()
    files = sorted(p.name for p in (media_root / "figures").iterdir())

    call_command("seed_demo")

    assert photo_names() == first
    assert sorted(p.name for p in (media_root / "figures").iterdir()) == files


@pytest.mark.django_db
def test_seed_demo_skips_missing_photo_files(monkeypatch, tmp_path):
    folder = tmp_path / "seed_photos"
    folder.mkdir()
    only = "fern-luminasta.png"
    (folder / only).write_bytes((seed_demo.SEED_PHOTOS_DIR / only).read_bytes())
    monkeypatch.setattr(seed_demo, "SEED_PHOTOS_DIR", folder)
    out = StringIO()

    call_command("seed_demo", stdout=out)

    assert set(photo_names()) == {"Fern Luminasta"}
    assert "Skipped missing seed photo frieren-1-7-scale.png" in out.getvalue()


@pytest.mark.django_db
def test_seed_demo_keeps_a_photo_uploaded_in_the_admin():
    call_command("seed_demo")
    figure = Figure.objects.get(name="Fern Luminasta")
    figure.photo = "figures/my-own-upload.png"
    figure.save()

    call_command("seed_demo")

    figure.refresh_from_db()
    assert figure.photo.name == "figures/my-own-upload.png"


@pytest.mark.django_db
def test_seed_demo_fills_more_than_one_catalog_page():
    call_command("seed_demo")
    assert Figure.objects.filter(archived=False).count() > FigureListView.paginate_by
