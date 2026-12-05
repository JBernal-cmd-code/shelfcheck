"""Generate the demo test photos in this folder.

These are simple original images (a colored background, a figure silhouette, and the figure's
name), labeled "GENERATED TEST IMAGE". They are not product photos. seed_demo attaches them to
the matching figures so the grid and detail page show what real photos look like.

Run from the repo root:  uv run python seed_photos/generate.py
"""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
SIZE = (600, 800)

# (file name, figure name as seeded, background color, silhouette color)
PHOTOS = [
    ("frieren-1-7-scale.png", "Frieren 1/7 Scale Figure", "#dbe7f3", "#5b7fa6"),
    ("pop-up-parade-reimu.png", "POP UP PARADE Reimu Hakurei", "#f6dede", "#b3474d"),
    ("fern-luminasta.png", "Fern Luminasta", "#e6defa", "#6d4fb3"),
    ("ichiban-kuji-maomao-a.png", "Ichiban Kuji Maomao Prize A", "#dff1e4", "#3f8a5a"),
    ("natsuki-koiso-prize.png", "Natsuki Koiso Prize Figure", "#fbecd6", "#c07a2c"),
]


def wrap(text, font, draw, width):
    """Split text into lines that fit in width pixels."""
    lines, line = [], ""
    for word in text.split():
        trial = f"{line} {word}".strip()
        if draw.textlength(trial, font=font) <= width:
            line = trial
        else:
            lines.append(line)
            line = word
    return [*lines, line]


def draw_photo(name, background, color):
    image = Image.new("RGB", SIZE, background)
    draw = ImageDraw.Draw(image)
    cx = SIZE[0] // 2

    # Display base, then a simple standing figure: legs, dress, arms, head, hair.
    draw.ellipse((cx - 170, 600, cx + 170, 660), fill="#ffffff", outline=color, width=4)
    draw.rectangle((cx - 40, 470, cx - 12, 620), fill=color)
    draw.rectangle((cx + 12, 470, cx + 40, 620), fill=color)
    draw.polygon([(cx - 60, 240), (cx + 60, 240), (cx + 120, 500), (cx - 120, 500)], fill=color)
    draw.polygon([(cx - 60, 250), (cx - 140, 420), (cx - 115, 430), (cx - 45, 290)], fill=color)
    draw.polygon([(cx + 60, 250), (cx + 140, 420), (cx + 115, 430), (cx + 45, 290)], fill=color)
    draw.ellipse((cx - 85, 85, cx + 85, 255), fill=color)
    draw.polygon([(cx - 95, 140), (cx - 120, 330), (cx - 60, 230)], fill=color)
    draw.polygon([(cx + 95, 140), (cx + 120, 330), (cx + 60, 230)], fill=color)

    label = ImageFont.load_default(size=22)
    draw.text((cx, 30), "GENERATED TEST IMAGE", font=label, fill=color, anchor="mt")
    title = ImageFont.load_default(size=34)
    y = 690
    for line in wrap(name, title, draw, SIZE[0] - 60):
        draw.text((cx, y), line, font=title, fill="#1f2937", anchor="mt")
        y += 42
    return image


def main():
    for file_name, name, background, color in PHOTOS:
        draw_photo(name, background, color).save(HERE / file_name, optimize=True)
        print(f"Wrote seed_photos/{file_name}")


if __name__ == "__main__":
    main()
