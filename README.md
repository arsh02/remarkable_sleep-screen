# reMarkable sleep-screen generator

On **reMarkable 2**, this inserts a centered, brush-painted three-line
**"THIS / IS / AMAZING"** figure into the tablet's *existing* sleep screen. The OS
already draws "is sleeping" at the top and your Name / email (`IdleName` /
`IdleContact`) at the bottom; those are not redrawn. The figure is the overlay
artwork `figures/this-is-amazing.png`, scaled into the middle of
`/usr/share/remarkable/suspended.png`.

Figures stay in this repo under `figures/`. Two overlay marks are included:

- `figures/this-is-amazing.png` — centered brush-painted `THIS / IS / AMAZING`
- `figures/collection-of-useless-thoughts.png` — bold cursive Marker handwriting
  (`Collection / of / Useless Thoughts`), in the human-written layer from
  reMarkable marketing (not Maison Neue / Portrait)

`deploy.py` pulls the live sleep image from the device (once), composites the
chosen `--figure`, and uploads.

This is not an official reMarkable tool. Custom splash screens are unsupported
and can be overwritten by an OS update. Developer Mode + SSH is required.

## Requirements

- Python 3.8+ with Pillow 10.1+ (`requirements.txt`)
- `ssh` and `scp` on `PATH` (included with macOS)
- Developer Mode enabled on the tablet (for upload)

### macOS (Apple Silicon / M1)

From this directory:

```bash
chmod +x setup-macos.sh
./setup-macos.sh
source .venv/bin/activate
```

The script installs Xcode Command Line Tools if needed, Homebrew at
`/opt/homebrew`, arm64 Python 3.12, a project `.venv`, and Pillow. It does
**not** enable Developer Mode on the tablet.

## reMarkable 2: insert into the existing screen

The usual path is one command, with the tablet on USB (address `10.11.99.1`):

```bash
python deploy.py --model remarkable-2 --host 10.11.99.1
python deploy.py --model remarkable-2 --host 10.11.99.1 \
  --figure collection-of-useless-thoughts
```

That will:

1. Copy `/usr/share/remarkable/suspended.png` from the device into
   `bases/remarkable-2.original.png` (only the first time, so later runs do not
   stack the figure on an already-modified image).
2. Paste the brush-painted three-line overlay (`THIS` / `IS` / `AMAZING`) in the
   center of that PNG.
3. Write `output/remarkable-2/suspended.png` and `figures/remarkable-2.png`.
4. Upload and restart `xochitl`.

Offline, if you already copied the stock file:

```bash
cp /path/to/suspended.png bases/remarkable-2.png
python generate.py --model remarkable-2 --base bases/remarkable-2.png
python deploy.py --model remarkable-2 --host 10.11.99.1 --base bases/remarkable-2.original.png
```

Do not bake name or email into the PNG on rM2: Settings → Security → Personal
information still appears over the image.

## Generate

```bash
python generate.py                  # default: remarkable-2, this-is-amazing
python generate.py --model all      # figures for every model; rM2 overlay needs a base PNG
python generate.py --figure collection-of-useless-thoughts
```

| Flag | Default | Meaning |
| --- | --- | --- |
| `--model` | `remarkable-2` | Model slug, or `all` |
| `--figure` | `this-is-amazing` | Overlay: `this-is-amazing` or `collection-of-useless-thoughts` |
| `--base` | `bases/<slug>.png` | Existing sleep-screen PNG (overlay models only) |
| `--header-text` | `Paper tablet is sleeping` | Used only for non-overlay models |
| `--name` | `Your Name` | Used only for non-overlay models |
| `--email` | `you@example.com` | Used only for non-overlay models |

reMarkable 2 is an overlay model. Without `--base` / `bases/remarkable-2.png`,
`generate.py` still writes `figures/remarkable-2.png` and skips the full
`suspended.png` until a base exists (or you use `deploy.py` to pull it).

## Models

| Model | Slug | Size (px) | PPI | Panel | Sleep screen |
| --- | --- | --- | --- | --- | --- |
| reMarkable 2 | `remarkable-2` | 1404 x 1872 | 226 | monochrome | **insert figure into existing PNG** |
| reMarkable 1 | `remarkable-1` | 1404 x 1872 | 226 | monochrome | full generated screen |
| reMarkable Paper Pure | `paper-pure` | 1404 x 1872 | 226 | monochrome | full generated screen |
| reMarkable Paper Pro | `paper-pro` | 1620 x 2160 | 229 | color | full generated screen |
| reMarkable Paper Pro Move | `paper-pro-move` | 954 x 1696 | 264 | color | full generated screen |

Paper Pro Move's native spec is quoted landscape-first (`1696 x 954`); this tool
uses portrait `954 x 1696`.

Full generated screens (non-rM2) are header, then figure, then name/email, on
white.

## Upload flags

```bash
python deploy.py --model remarkable-2 --host 10.11.99.1
```

| Flag | Default | Meaning |
| --- | --- | --- |
| `--model` | `remarkable-2` | Which model |
| `--figure` | `this-is-amazing` | Overlay mark to insert |
| `--host` | `10.11.99.1` | USB or Wi-Fi address |
| `--user` | `root` | SSH user |
| `--method` | `direct` | `direct` or `config` |
| `--base` | pull from device | Overlay base PNG (rM2) |
| `--disable-carousel` | off | Paper Pro / Pro Move OS 3.25+ overlay illustrations |

`--method direct` remounts `/` read-write, copies the file to
`/usr/share/remarkable/suspended.png`, and restarts `xochitl`.

`--method config` writes `SleepScreenPath=/home/root/rm-stdbyfig-suspended.png`
under `[General]` in `/home/root/.config/remarkable/xochitl.conf` (OS **3.20+**).

## Manual upload (fallback)

1. Enable Developer Mode. On USB, SSH as `root` at `10.11.99.1` (password is
   on the tablet under Settings → General → Help → About → Copyrights &
   licenses → General information).
2. Pull the current sleep screen (keep a copy):

   ```bash
   scp root@10.11.99.1:/usr/share/remarkable/suspended.png bases/remarkable-2.original.png
   python generate.py --model remarkable-2 --base bases/remarkable-2.original.png
   scp output/remarkable-2/suspended.png root@10.11.99.1:/home/root/rm-stdbyfig-suspended.png
   ssh root@10.11.99.1
   ```

3. **Direct replace**:

   ```bash
   mount -o remount,rw /
   cp /home/root/rm-stdbyfig-suspended.png /usr/share/remarkable/suspended.png
   systemctl restart xochitl
   ```

4. **Or** persist via config (OS 3.20+): add under `[General]` in
   `/home/root/.config/remarkable/xochitl.conf`:

   ```
   SleepScreenPath=/home/root/rm-stdbyfig-suspended.png
   ```

   then `systemctl restart xochitl`.

Press the power button to sleep the tablet. Some OS versions only pick up a
new image after `xochitl` restarts or a reboot.
