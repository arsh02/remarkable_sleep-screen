"""Overlay figures for reMarkable sleep screens."""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

FIGURE_DIR = Path(__file__).resolve().parent / "figures"

# Overlay artwork. "collection-of-useless-thoughts" is bold cursive Marker
# handwriting in the human-written layer from reMarkable marketing
# (packaging scribbles alongside Maison Neue / Portrait — not those print faces).
OVERLAYS = {
    "this-is-amazing": {
        "file": "this-is-amazing.png",
        "lines": ("THIS", "IS", "AMAZING"),
    },
    "collection-of-useless-thoughts": {
        "file": "collection-of-useless-thoughts.png",
        "lines": ("Collection", "of", "Useless Thoughts"),
    },
}
DEFAULT_OVERLAY = "this-is-amazing"
HAND_ART = FIGURE_DIR / OVERLAYS[DEFAULT_OVERLAY]["file"]
FIGURE_LINES = OVERLAYS[DEFAULT_OVERLAY]["lines"]
INK = (0, 0, 0, 255)

_SYSTEM_FONTS = (
    "/usr/share/fonts/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/TTF/DejaVuSans.ttf",
    "/Library/Fonts/Arial.ttf",
    "C:\\Windows\\Fonts\\arial.ttf",
)


def _resample():
    try:
        return Image.Resampling.LANCZOS
    except AttributeError:
        return Image.LANCZOS


def load_font(size):
    """Prefer Pillow 10.1+ scalable default; else a system sans-serif TTF."""
    size = max(8, int(size))
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        pass
    for candidate in _SYSTEM_FONTS:
        if Path(candidate).is_file():
            return ImageFont.truetype(candidate, size=size)
    return ImageFont.load_default()


def _text_size(draw, text, font):
    return draw.textbbox((0, 0), text, font=font)


def draw_centered_text(draw, center, text, font, fill=INK):
    """Draw *text* centered on *center*. Returns the ink bounding box."""
    left, top, right, bottom = _text_size(draw, text, font)
    tw, th = right - left, bottom - top
    x = int(round(center[0] - tw / 2.0 - left))
    y = int(round(center[1] - th / 2.0 - top))
    draw.text((x, y), text, font=font, fill=fill)
    return (x + left, y + top, x + right, y + bottom)


def _fit_box(src_size, max_w, max_h):
    sw, sh = src_size
    scale = min(float(max_w) / sw, float(max_h) / sh)
    return max(1, int(round(sw * scale))), max(1, int(round(sh * scale)))


def get_overlay(overlay_id):
    overlay_id = overlay_id or DEFAULT_OVERLAY
    try:
        return overlay_id, OVERLAYS[overlay_id]
    except KeyError:
        known = ", ".join(OVERLAYS)
        raise SystemExit("unknown figure %r; choose one of: %s" % (overlay_id, known))


def _draw_three_line_fallback(size, lines):
    """Typed three-line fallback if the overlay PNG is missing."""
    width, height = size
    image = Image.new("RGBA", (width, height), (255, 255, 255, 0))
    draw = ImageDraw.Draw(image)
    font = load_font(width * 0.09)
    cx = width / 2.0
    spacing = height * 0.09
    start_y = height * 0.5 - spacing
    for i, line in enumerate(lines):
        draw_centered_text(draw, (cx, start_y + i * spacing), line, font)
    return image


def draw_figure(size, overlay_id=None):
    """Return an RGBA image of *size* with the chosen overlay mark centered."""
    overlay_id, spec = get_overlay(overlay_id)
    width, height = size
    canvas = Image.new("RGBA", (width, height), (255, 255, 255, 0))
    art_path = FIGURE_DIR / spec["file"]
    if not art_path.is_file():
        return _draw_three_line_fallback(size, spec["lines"])

    art = Image.open(str(art_path)).convert("RGBA")
    # Sit between the OS header and the name/email overlay.
    max_w = int(width * 0.56)
    max_h = int(height * 0.40)
    nw, nh = _fit_box(art.size, max_w, max_h)
    art = art.resize((nw, nh), _resample())
    x = int(round((width - nw) / 2.0))
    y = int(round((height - nh) / 2.0))
    canvas.paste(art, (x, y), art)
    return canvas


def flatten_figure(size, overlay_id=None):
    """Same mark on an opaque white RGB canvas, for standalone ``figures/`` PNGs."""
    canvas = Image.new("RGB", size, (255, 255, 255))
    mark = draw_figure(size, overlay_id=overlay_id)
    canvas.paste(mark, (0, 0), mark)
    return canvas
