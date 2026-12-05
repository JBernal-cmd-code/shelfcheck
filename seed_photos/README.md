# Seed photos: generated test images

**These are not real product photos.** Each image is a simple original drawing made with Pillow
(a colored background, a figure silhouette, and the figure's name), with "GENERATED TEST IMAGE"
printed at the top. They exist only so the catalog grid and detail page show what figures with
photos look like during development and demos.

- `python manage.py seed_demo` attaches each image to the figure named below, but only when that
  figure has no photo yet, so a photo uploaded in the admin is never replaced. A missing file is
  skipped.
- To rebuild the images: `uv run python seed_photos/generate.py`

| File | Figure |
|---|---|
| `frieren-1-7-scale.png` | Frieren 1/7 Scale Figure |
| `pop-up-parade-reimu.png` | POP UP PARADE Reimu Hakurei |
| `fern-luminasta.png` | Fern Luminasta |
| `ichiban-kuji-maomao-a.png` | Ichiban Kuji Maomao Prize A |
| `natsuki-koiso-prize.png` | Natsuki Koiso Prize Figure |
