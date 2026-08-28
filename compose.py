"""Sleep-screen composition: overlay onto an existing image, or a full layout."""

from PIL import Image, ImageDraw

from figure import draw_centered_text, draw_figure, load_font

INK = (0, 0, 0, 255)


def _resample():
    try:
        return Image.Resampling.LANCZOS
    except AttributeError:
        return Image.LANCZOS


def _as_rgb(image):
    if image.mode == "RGB":
        return image
    if image.mode == "RGBA":
        canvas = Image.new("RGB", image.size, (255, 255, 255))
        canvas.paste(image, mask=image.split()[-1])
        return canvas
    return image.convert("RGB")


def insert_figure_on_base(base_image, model, overlay_id=None):
    """Paste the transparent figure onto an existing sleep screen.

    Header and name/email stay as xochitl overlays; they are not redrawn.
    """
    canvas = _as_rgb(base_image).copy()
    if canvas.size != model.size:
        canvas = canvas.resize(model.size, _resample())
    mark = draw_figure(model.size, overlay_id=overlay_id)
    canvas.paste(mark, (0, 0), mark)
    return canvas


def compose_sleep_screen(model, header_text, name, email, overlay_id=None):
    """Return an RGB sleep-screen image sized to *model*."""
    width, height = model.size
    canvas = Image.new("RGB", (width, height), (255, 255, 255))
    mark = draw_figure((width, height), overlay_id=overlay_id)
    canvas.paste(mark, (0, 0), mark)

    overlay = Image.new("RGBA", (width, height), (255, 255, 255, 0))
    draw = ImageDraw.Draw(overlay)

    header_font = load_font(width * 0.038)
    footer_font = load_font(width * 0.032)

    draw_centered_text(draw, (width / 2.0, height * 0.10), header_text, header_font)
    draw_centered_text(draw, (width / 2.0, height * 0.88), name, footer_font)
    draw_centered_text(draw, (width / 2.0, height * 0.925), email, footer_font)

    canvas.paste(overlay, (0, 0), overlay)
    return canvas
