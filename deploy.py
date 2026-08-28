#!/usr/bin/env python3
"""Upload a generated sleep screen to a reMarkable over SSH/SCP."""

import argparse
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

from compose import insert_figure_on_base
from figure import DEFAULT_OVERLAY, OVERLAYS, flatten_figure, get_overlay
from models import MODELS, OVERLAY_SLUGS, get_model
from PIL import Image

ROOT = Path(__file__).resolve().parent
OUTPUT_DIR = ROOT / "output"
BASES_DIR = ROOT / "bases"
FIGURES_DIR = ROOT / "figures"

HOME_IMAGE = "/home/root/rm-stdbyfig-suspended.png"
SYSTEM_IMAGE = "/usr/share/remarkable/suspended.png"
XOCHITL_CONF = "/home/root/.config/remarkable/xochitl.conf"
CAROUSEL_DIR = "/usr/share/remarkable/carousel"
CAROUSEL_BACKUP = "/usr/share/remarkable/carousel/backup"


def require_bin(name):
    path = shutil.which(name)
    if path is None:
        raise SystemExit("error: %s not found on PATH" % name)
    return path


def run_cmd(argv):
    print("+ " + " ".join(shlex.quote(a) for a in argv))
    subprocess.run(argv, check=True)


def remote_script(method, disable_carousel):
    lines = ["set -e"]
    if method == "direct" or disable_carousel:
        lines.append("mount -o remount,rw /")
    if method == "direct":
        lines.append("cp %s %s" % (shlex.quote(HOME_IMAGE), shlex.quote(SYSTEM_IMAGE)))
    else:
        # SleepScreenPath under [General]; survives typical OS upgrades on 3.20+.
        conf = shlex.quote(XOCHITL_CONF)
        path = shlex.quote(HOME_IMAGE)
        lines.extend(
            [
                "CONF=%s" % conf,
                "PATHVAL=%s" % path,
                'if [ ! -f "$CONF" ]; then mkdir -p "$(dirname "$CONF")"; printf "[General]\\n" > "$CONF"; fi',
                "TMP=$(mktemp)",
                'if grep -q "^SleepScreenPath=" "$CONF"; then',
                '  sed "s|^SleepScreenPath=.*|SleepScreenPath=$PATHVAL|" "$CONF" > "$TMP" && mv "$TMP" "$CONF"',
                'elif grep -q "^\\[General\\]" "$CONF"; then',
                '  awk -v p="$PATHVAL" \'{ print } /^\\[General\\]/ { print "SleepScreenPath=" p }\' "$CONF" > "$TMP" && mv "$TMP" "$CONF"',
                "else",
                '  printf "\\n[General]\\nSleepScreenPath=%s\\n" "$PATHVAL" >> "$CONF"',
                "fi",
            ]
        )
    if disable_carousel:
        lines.extend(
            [
                "mkdir -p %s" % shlex.quote(CAROUSEL_BACKUP),
                "if ls %s/sleep_Illustration_* >/dev/null 2>&1; then"
                % shlex.quote(CAROUSEL_DIR),
                "  mv %s/sleep_Illustration_* %s/"
                % (shlex.quote(CAROUSEL_DIR), shlex.quote(CAROUSEL_BACKUP)),
                "fi",
            ]
        )
    lines.append("systemctl restart xochitl")
    return "\n".join(lines) + "\n"


def original_path(slug):
    return BASES_DIR / ("%s.original.png" % slug)


def pull_existing(target, dest):
    dest.parent.mkdir(parents=True, exist_ok=True)
    run_cmd(["scp", "%s:%s" % (target, SYSTEM_IMAGE), str(dest)])


def ensure_original_sleep_screen(model, target):
    """Pull the device sleep screen once and keep it as the overlay base."""
    original = original_path(model.slug)
    if original.is_file():
        print("using saved original %s" % original)
        return original
    pulled = BASES_DIR / ("%s.pulled.png" % model.slug)
    pull_existing(target, pulled)
    shutil.copy(str(pulled), str(original))
    print("saved original sleep screen to %s" % original)
    return original


def build_overlay(model, base_file, overlay_id):
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    figure_path = FIGURES_DIR / ("%s.png" % model.slug)
    flatten_figure(model.size, overlay_id=overlay_id).save(str(figure_path), format="PNG")

    out_dir = OUTPUT_DIR / model.slug
    out_dir.mkdir(parents=True, exist_ok=True)
    screen_path = out_dir / "suspended.png"
    base = Image.open(str(base_file))
    insert_figure_on_base(base, model, overlay_id=overlay_id).save(
        str(screen_path), format="PNG"
    )
    print("inserted figure %s into %s -> %s" % (overlay_id, base_file, screen_path))
    return screen_path


def parse_args():
    slugs = [m.slug for m in MODELS]
    parser = argparse.ArgumentParser(
        description="Upload a generated suspended.png to a reMarkable over SSH/SCP.",
    )
    parser.add_argument(
        "--model",
        default="remarkable-2",
        help="model slug (default: remarkable-2). Known: %s" % ", ".join(slugs),
    )
    parser.add_argument(
        "--host",
        default="10.11.99.1",
        help="device address (USB ethernet-over-USB default: 10.11.99.1)",
    )
    parser.add_argument("--user", default="root")
    parser.add_argument(
        "--method",
        choices=("direct", "config"),
        default="direct",
        help="direct: replace /usr/share/remarkable/suspended.png; "
        "config: SleepScreenPath in xochitl.conf (OS 3.20+)",
    )
    parser.add_argument(
        "--disable-carousel",
        action="store_true",
        help="move OS 3.25+ sleep_Illustration_* overlays aside (Paper Pro / Pro Move)",
    )
    parser.add_argument(
        "--figure",
        default=DEFAULT_OVERLAY,
        help="overlay figure to insert (default: %s). Known: %s"
        % (DEFAULT_OVERLAY, ", ".join(OVERLAYS)),
    )
    parser.add_argument(
        "--base",
        default=None,
        help="existing sleep-screen PNG for overlay models "
        "(default: pull /usr/share/remarkable/suspended.png once, saved as bases/<slug>.original.png)",
    )
    return parser.parse_args()


def main():
    args = parse_args()
    model = get_model(args.model)
    overlay_id, _spec = get_overlay(args.figure)
    require_bin("ssh")
    require_bin("scp")
    target = "%s@%s" % (args.user, args.host)

    if model.slug in OVERLAY_SLUGS:
        if args.base:
            base_file = Path(args.base)
            if not base_file.is_file():
                raise SystemExit("error: base image not found: %s" % base_file)
        else:
            base_file = ensure_original_sleep_screen(model, target)
        local = build_overlay(model, base_file, overlay_id)
    else:
        local = OUTPUT_DIR / model.slug / "suspended.png"
        if not local.is_file():
            raise SystemExit(
                "error: %s not found; run: python generate.py --model %s"
                % (local, model.slug)
            )

    run_cmd(["scp", str(local), "%s:%s" % (target, HOME_IMAGE)])
    script = remote_script(args.method, args.disable_carousel)
    run_cmd(["ssh", target, script])
    print("uploaded %s to %s (%s)" % (local, target, args.method))


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as exc:
        sys.exit(exc.returncode)
