"""Paint the Trotline Purridise cover from Hourglass Bloom's own scene painter.

The cover is one still frame of a chosen cue, painted on a square canvas at
pixel-art resolution with no score influence, then enlarged by whole pixels and
saved as a baseline JPEG. It contains no text, logos or people. Run from any
directory; --option paints one of the three cover options the band considered.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
from PIL import Image

from clangor_visualis_machina.viz.albums.tin_pail_hepcats import SCENES, HourglassBloomScene
from clangor_visualis_machina.viz.audio import SILENT
from clangor_visualis_machina.viz.scene import Frame, Movement
from clangor_visualis_machina.viz.surface import Surface

ROOT = Path(__file__).resolve().parents[1]
ALBUM = ROOT / "albums/B-06-tin-pail-hepcats/A-01-trotline-purridise"
# Option -> (cue number, picture seconds). A was chosen: dawn, cast-off and the trotline.
OPTIONS = {"A": (1, 96.0), "B": (6, 140.0), "C": (12, 70.0)}
SIDE = 312
SCALE = 4


def paint(option: str) -> np.ndarray:
    """Return the option's square picture as 8-bit sRGB pixels."""
    number, at = OPTIONS[option]
    movement = Movement(
        "tin_pail_hepcats",
        number - 1,
        12,
        "cover",
        SCENES[number - 1],
        "COVER",
        300,
        (),
        120,
        (4, 4),
        0,
    )
    surface = Surface(SIDE, SIDE // 2, 1, 2)
    scene = HourglassBloomScene(movement)
    scene.render(surface, Frame(at, at, 0.0, 0.0, at / 300, SILENT, None, None, None))
    linear = np.clip(surface.rgb, 0, 1)
    srgb = np.where(linear <= 0.0031308, 12.92 * linear, 1.055 * linear ** (1 / 2.4) - 0.055)
    pixels = np.round(srgb * 255).astype(np.uint8)
    return pixels.repeat(SCALE, axis=0).repeat(SCALE, axis=1)


def main() -> int:
    """Write cover.jpg, or one option to --out for comparison."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--option", choices=sorted(OPTIONS), default="A")
    parser.add_argument("--out", type=Path, default=ALBUM / "cover.jpg")
    args = parser.parse_args()
    image = Image.fromarray(paint(args.option), "RGB")
    image.save(args.out, "JPEG", quality=92, optimize=False, progressive=False, subsampling=0)
    print(f"{args.out}: {image.size[0]}x{image.size[1]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
