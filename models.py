"""Device registry for reMarkable sleep-screen resolutions.

Portrait dimensions match how ``suspended.png`` is authored on-device.
Paper Pro Move's native spec is quoted landscape-first (1696 x 954); the
portrait 954 x 1696 used here is the consistent assumption across this tool.
"""

from typing import Dict, Tuple


class Model(object):
    def __init__(self, name, slug, width, height, ppi, color):
        # type: (str, str, int, int, int, bool) -> None
        self.name = name
        self.slug = slug
        self.width = width
        self.height = height
        self.ppi = ppi
        self.color = color

    @property
    def size(self):
        # type: () -> Tuple[int, int]
        return (self.width, self.height)


MODELS = (
    Model("reMarkable 1", "remarkable-1", 1404, 1872, 226, False),
    Model("reMarkable 2", "remarkable-2", 1404, 1872, 226, False),
    Model("reMarkable Paper Pure", "paper-pure", 1404, 1872, 226, False),
    Model("reMarkable Paper Pro", "paper-pro", 1620, 2160, 229, True),
    # Portrait of the native 1696 x 954 spec; confirm on-device if a Move
    # sleep screen comes out rotated or letterboxed.
    Model("reMarkable Paper Pro Move", "paper-pro-move", 954, 1696, 264, True),
)

MODELS_BY_SLUG = {m.slug: m for m in MODELS}  # type: Dict[str, Model]

# xochitl already paints "is sleeping" + IdleName/IdleContact over suspended.png.
# These models only insert the figure into the existing image.
OVERLAY_SLUGS = frozenset(["remarkable-2"])


def get_model(slug):
    # type: (str) -> Model
    try:
        return MODELS_BY_SLUG[slug]
    except KeyError:
        known = ", ".join(MODELS_BY_SLUG)
        raise SystemExit("unknown model %r; choose one of: %s" % (slug, known))
