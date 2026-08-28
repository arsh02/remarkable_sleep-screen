#!/usr/bin/env python3
"""Generate per-model sleep-screen figures and full suspended.png files."""

import argparse
from pathlib import Path

from PIL import Image

from compose import compose_sleep_screen, insert_figure_on_base
from figure import DEFAULT_OVERLAY, OVERLAYS, flatten_figure, get_overlay
from models import MODELS, OVERLAY_SLUGS, get_model

ROOT = Path(__file__).resolve().parent
FIGURES_DIR = ROOT / "figures"
OUTPUT_DIR = ROOT / "output"
BASES_DIR = ROOT / "bases"

DEFAULT_HEADER = "Paper tablet is sleeping"
DEFAULT_NAME = "Your Name"
DEFAULT_EMAIL = "you@example.com"


def _base_path(slug, explicit):
    if explicit:
        return Path(explicit)
    return BASES_DIR / ("%s.png" % slug)


def generate_one(slug, header_text, name, email, base_path, overlay_id):
    model = get_model(slug)
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    out_dir = OUTPUT_DIR / model.slug
    out_dir.mkdir(parents=True, exist_ok=True)

    # Always write a named preview for every overlay, plus {slug}.png for the selected one.
    for oid in OVERLAYS:
        named = FIGURES_DIR / ("%s-%s.png" % (model.slug, oid))
        flatten_figure(model.size, overlay_id=oid).save(str(named), format="PNG")
        print("%s: %s" % (model.name, named.relative_to(ROOT)))

    figure_path = FIGURES_DIR / ("%s.png" % model.slug)
    flatten_figure(model.size, overlay_id=overlay_id).save(str(figure_path), format="PNG")
    print("%s: %s (selected %s)" % (model.name, figure_path.relative_to(ROOT), overlay_id))

    screen_path = out_dir / "suspended.png"
    if slug in OVERLAY_SLUGS:
        if base_path is None or not base_path.is_file():
            print(
                "%s: skipped %s (no existing sleep screen; "
                "copy suspended.png to %s or run deploy.py to pull it from the device)"
                % (model.name, screen_path.relative_to(ROOT), _base_path(slug, None))
            )
            return
        base = Image.open(str(base_path))
        insert_figure_on_base(base, model, overlay_id=overlay_id).save(
            str(screen_path), format="PNG"
        )
        print(
            "%s: %s (figure %s inserted into %s)"
            % (model.name, screen_path.relative_to(ROOT), overlay_id, base_path)
        )
        return

    compose_sleep_screen(
        model, header_text, name, email, overlay_id=overlay_id
    ).save(str(screen_path), format="PNG")
    print("%s: %s" % (model.name, screen_path.relative_to(ROOT)))


def parse_args():
    slugs = [m.slug for m in MODELS]
    overlay_ids = list(OVERLAYS)
    parser = argparse.ArgumentParser(
        description="Generate reMarkable sleep-screen figures and full screens.",
    )
    parser.add_argument(
        "--model",
        default="remarkable-2",
        help="model slug or 'all' (default: remarkable-2). Known: %s" % ", ".join(slugs),
    )
    parser.add_argument(
        "--figure",
        default=DEFAULT_OVERLAY,
        help="overlay figure for the sleep screen (default: %s). Known: %s"
        % (DEFAULT_OVERLAY, ", ".join(overlay_ids)),
    )
    parser.add_argument(
        "--base",
        default=None,
        help="existing sleep-screen PNG to insert the figure into "
        "(default for overlay models: bases/<slug>.png)",
    )
    parser.add_argument("--header-text", default=DEFAULT_HEADER)
    parser.add_argument("--name", default=DEFAULT_NAME)
    parser.add_argument("--email", default=DEFAULT_EMAIL)
    return parser.parse_args()


def main():
    args = parse_args()
    overlay_id, _spec = get_overlay(args.figure)
    if args.model == "all":
        slugs = [m.slug for m in MODELS]
    else:
        slugs = [get_model(args.model).slug]
    for slug in slugs:
        base = Path(args.base) if args.base else _base_path(slug, None)
        generate_one(slug, args.header_text, args.name, args.email, base, overlay_id)


if __name__ == "__main__":
    main()
