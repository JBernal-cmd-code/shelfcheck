from datetime import date
from io import BytesIO

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from PIL import Image

from catalog.models import Figure


def detail_html(client, figure):
    response = client.get(reverse("catalog:figure_detail", args=[figure.pk]))
    assert response.status_code == 200
    return response.content.decode()


def png_upload(name="frieren.png"):
    buffer = BytesIO()
    Image.new("RGB", (4, 4), "white").save(buffer, "PNG")
    return SimpleUploadedFile(name, buffer.getvalue(), "image/png")


@pytest.mark.django_db
def test_detail_shows_type_manufacturer_release_date_and_price(client, make_figure):
    figure = make_figure(
        "Frieren 1/7 Scale Figure",
        series="Frieren: Beyond Journey's End",
        manufacturer="Claynel",
        release_date=date(2025, 9, 30),
    )

    html = detail_html(client, figure)

    assert "Frieren 1/7 Scale Figure" in html
    assert "Frieren: Beyond Journey&#x27;s End" in html
    assert "Scale" in html
    assert "Claynel" in html
    assert "Sep 30, 2025" in html
    assert "No reports yet" in html


@pytest.mark.django_db
def test_detail_lists_every_character(client, make_figure):
    figure = make_figure("Ichiban Kuji Maomao Prize A", characters=["Maomao", "Jinshi"])
    make_figure("Someone else", characters=["Himmel"])

    html = detail_html(client, figure)

    assert "Maomao" in html
    assert "Jinshi" in html
    assert "Himmel" not in html


def placeholder_of(html):
    """The placeholder's markup, from its opening tag to the "No photo yet" line."""
    return html.split("data-placeholder", 1)[1].split("No photo yet", 1)[0]


@pytest.mark.django_db
def test_figure_without_photo_shows_a_dark_placeholder_with_silhouette(client, make_figure):
    figure = make_figure("Frieren 1/7 Scale Figure")

    detail = detail_html(client, figure)
    listing = client.get(reverse("catalog:figure_list")).content.decode()

    for html in (detail, listing):
        placeholder = placeholder_of(html)
        assert "<svg" in placeholder  # the figure silhouette icon
        assert "Scale figure" in placeholder
        assert "No photo yet" in html
        assert "<img" not in html
        # The light panel is only for real photos.
        assert "photo-panel" not in html


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("figure_type", "label", "color"),
    [
        (Figure.FigureType.SCALE, "Scale figure", "text-primary"),
        (Figure.FigureType.PRIZE, "Prize figure", "text-secondary"),
        (Figure.FigureType.ICHIBAN_KUJI, "Ichiban Kuji", "text-warning"),
    ],
)
def test_placeholder_label_and_color_depend_on_figure_type(
    client, make_figure, figure_type, label, color
):
    figure = make_figure("Maomao Figure", figure_type=figure_type)

    placeholder = placeholder_of(detail_html(client, figure))

    assert f'data-type="{figure_type}"' in placeholder
    assert label in placeholder
    assert color in placeholder
    others = {"text-primary", "text-secondary", "text-warning"} - {color}
    assert not any(other in placeholder for other in others)


@pytest.mark.django_db
def test_figure_with_photo_shows_the_photo_on_the_light_panel(client, make_figure):
    figure = make_figure("Frieren 1/7 Scale Figure", photo=png_upload())

    html = detail_html(client, figure)

    assert f'src="{figure.photo.url}"' in html
    assert "photo-panel" in html
    assert "data-placeholder" not in html


@pytest.mark.django_db
def test_unknown_figure_is_a_404(client):
    assert client.get(reverse("catalog:figure_detail", args=[999])).status_code == 404


@pytest.mark.django_db
def test_active_figure_has_no_archived_badge(client, make_figure):
    assert ">Archived<" not in detail_html(client, make_figure("Current Figure"))
