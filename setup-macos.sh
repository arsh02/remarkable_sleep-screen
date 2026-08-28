#!/usr/bin/env bash
# Install host-side prerequisites for rm-stdbyfig on Apple Silicon (M1/M2/M3).
# Does not enable Developer Mode on the tablet — do that in Settings first.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"

fail() { echo "error: $*" >&2; exit 1; }
info() { echo "==> $*"; }

if [ "$(uname -s)" != "Darwin" ]; then
  fail "this script is for macOS only (found $(uname -s))"
fi

ARCH="$(uname -m)"
if [ "$ARCH" != "arm64" ]; then
  fail "this script is for Apple Silicon (arm64). This Mac reports ${ARCH}.
If this is an M1/M2/M3 Mac, you are likely running a Rosetta (x86_64) shell.
Open Terminal with 'Open using Rosetta' unchecked, then re-run."
fi

info "Apple Silicon macOS ($(sw_vers -productVersion)), arch=${ARCH}"

# Xcode Command Line Tools (needed by Homebrew and some Python wheels).
if ! xcode-select -p >/dev/null 2>&1; then
  info "installing Xcode Command Line Tools (a GUI dialog may appear)"
  xcode-select --install || true
  echo "Wait until the Command Line Tools finish installing, then re-run:"
  echo "  $0"
  exit 1
fi

# Homebrew lives at /opt/homebrew on Apple Silicon.
if [ -x /opt/homebrew/bin/brew ]; then
  eval "$(/opt/homebrew/bin/brew shellenv)"
elif command -v brew >/dev/null 2>&1; then
  eval "$("$(command -v brew)" shellenv)"
  BREW_PREFIX="$(brew --prefix)"
  if [ "$BREW_PREFIX" != "/opt/homebrew" ]; then
    fail "Homebrew is at ${BREW_PREFIX}, not /opt/homebrew.
That is the Intel/Rosetta prefix. Install the arm64 Homebrew, then re-run:
  /bin/bash -c \"\$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)\""
  fi
else
  info "installing Homebrew to /opt/homebrew"
  NONINTERACTIVE="${NONINTERACTIVE:-1}" /bin/bash -c \
    "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
  if [ ! -x /opt/homebrew/bin/brew ]; then
    fail "Homebrew install finished but /opt/homebrew/bin/brew is missing"
  fi
  eval "$(/opt/homebrew/bin/brew shellenv)"
fi

info "Homebrew $(brew --version | head -n1) at $(brew --prefix)"

# Native arm64 Python 3.12+ (Pillow 10.1 wheels exist for macosx_arm64).
if ! brew list --versions python@3.12 >/dev/null 2>&1 && \
   ! brew list --versions python@3.13 >/dev/null 2>&1 && \
   ! brew list --versions python >/dev/null 2>&1; then
  info "installing python@3.12 (arm64)"
  brew install python@3.12
else
  info "Python already installed via Homebrew; upgrading if needed"
  brew upgrade python@3.12 2>/dev/null || brew upgrade python 2>/dev/null || true
fi

# Prefer the keg python, then brew's python3.
PY=""
for candidate in \
  /opt/homebrew/opt/python@3.12/bin/python3.12 \
  /opt/homebrew/opt/python@3.13/bin/python3.13 \
  /opt/homebrew/bin/python3.12 \
  /opt/homebrew/bin/python3
do
  if [ -x "$candidate" ]; then
    PY="$candidate"
    break
  fi
done
[ -n "$PY" ] || fail "could not find Homebrew python3"

PY_VER="$("$PY" -c 'import sys; print("%d.%d" % sys.version_info[:2])')"
"$PY" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 8) else 1)' \
  || fail "need Python 3.8+ for Pillow>=10.1 (found ${PY_VER})"
info "using $PY (${PY_VER}, $("$PY" -c 'import platform; print(platform.machine())'))"

info "creating ${ROOT}/.venv"
"$PY" -m venv "${ROOT}/.venv"
# shellcheck disable=SC1091
source "${ROOT}/.venv/bin/activate"
python -m pip install --upgrade pip
info "installing Python packages from requirements.txt"
python -m pip install -r "${ROOT}/requirements.txt"

python - <<'PY'
import PIL
from PIL import Image, ImageDraw, ImageFont
print("Pillow", PIL.__version__)
Image.new("RGB", (8, 8), (255, 255, 255))
ImageDraw.Draw
ImageFont.load_default
print("Pillow import ok")
PY

# ssh/scp ship with macOS; fail clearly if a stripped install is missing them.
command -v ssh >/dev/null || fail "ssh not found on PATH (expected with macOS)"
command -v scp >/dev/null || fail "scp not found on PATH (expected with macOS)"
info "ssh $(ssh -V 2>&1 | head -n1)"
info "scp $(command -v scp)"

cat <<EOF

Setup complete.

Activate the venv in this shell (or any new Terminal tab):

  source ${ROOT}/.venv/bin/activate

Then generate overlays and (with the tablet in Developer Mode, USB) deploy:

  python generate.py --model remarkable-2
  python deploy.py --model remarkable-2 --host 10.11.99.1
  python deploy.py --model remarkable-2 --host 10.11.99.1 \\
    --figure collection-of-useless-thoughts

Tablet side (not installed by this script):
  Settings → General → Help → About → Copyrights & licenses
  Note the SSH password. Enable Developer Mode before the first SSH login.
  USB address is usually 10.11.99.1
EOF
