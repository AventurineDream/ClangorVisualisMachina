"""Print the B-10 debut jacket. Pass a new JPEG path as the only argument."""

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw


def jacket() -> Image.Image:
    """Frame the mast in a mug handle, then add a common grain across the inks."""
    rng = np.random.default_rng(101)
    size = 1800
    x = np.arange(size)
    y = x[:, None]
    glow = np.exp(-((x - 1060) ** 2 + (y - 1080) ** 2) / 670000)
    sky = np.array([8, 16, 52]) + glow[..., None] * [202, 142, 115]
    page = Image.fromarray(sky.astype("uint8"))
    pen = ImageDraw.Draw(page)
    navy = "#0a1832"
    blue = "#174583"
    cream = "#ffe4a4"
    for row, ink in enumerate(["#915c72", "#623f62", "#282346", navy]):
        for left in range(0, size, 115):
            top = int(rng.integers(982, 1130)) + row * 67
            pen.rectangle((left, top, left + 115, 1390), ink)
            pen.rectangle((left + 26, top - 22, left + 60, top), ink)
            for k in range(4):
                if rng.random() < 0.26:
                    pen.rectangle(
                        (left + 12 + 25 * k, top + 24, left + 23 + 25 * k, top + 31), cream
                    )
    # The two legs and alternating braces must stay distinct at thumbnail size.
    for sign in (-1, 1):
        pen.line((1070, 588, 1070 + sign * 397, 1180), blue, 3)
        pen.line((1070, 480, 1070 + sign * 98, 1180), blue, 15)
    for k in range(8):
        span = 14 * (k + 1) * (-1) ** k
        pen.line((1070 + span, 560 + k * 72, 1070 - span, 632 + k * 72), blue, 9)
    pen.rectangle((1063, 399, 1077, 575), blue)
    for level in (494, 539):
        pen.rectangle((1017, level, 1123, level + 11), blue)
    pen.ellipse((1054, 381, 1086, 413), "#ff713a")
    pen.ellipse((1062, 389, 1078, 405), cream)
    pen.rectangle((0, 1320, size, size), "#263557")
    pen.polygon([(0, 1380), (1800, 1620), (1800, 1800), (0, 1800)], navy)
    # Preserve the skyline inside each nested rim by painting through an annular mask.
    for bounds, ink in [
        ((308, 152, 1660, 1450), navy),
        ((350, 139, 1668, 1390), "#e6773c"),
        ((367, 135, 1675, 1328), cream),
        ((421, 202, 1630, 1328), "#f9ab50"),
        ((473, 277, 1571, 1341), "#a44336"),
    ]:
        mask = Image.new("L", page.size)
        ring = ImageDraw.Draw(mask)
        ring.ellipse(bounds, 255)
        ring.ellipse((595, 315, 1526, 1200), 0)
        page.paste(ink, mask=mask)
    pen.ellipse((-800, 1390, 1300, 1630), "#050e26")
    pen.rounded_rectangle((-1030, -505, 774, 1540), radius=222, fill=navy)
    pen.rounded_rectangle((-1050, -505, 752, 1499), radius=214, fill="#813637")
    pen.rounded_rectangle((-1110, -505, 701, 1464), radius=226, fill="#d75a32")
    pen.rounded_rectangle((-1200, -500, 560, 1490), radius=229, fill="#f79f4d")
    pen.rectangle((0, 0, 550, 233), cream)
    pen.polygon([(0, 380), (560, 256), (560, 347), (0, 536)], cream)
    pen.polygon([(0, 620), (560, 434), (560, 490), (0, 689)], cream)
    grain = rng.normal(0, 5, page.size)
    return Image.fromarray(np.clip(np.asarray(page) + grain[..., None], 0, 255).astype("uint8"))


if __name__ == "__main__":
    with Path(sys.argv[1]).open("xb") as output:
        jacket().save(output, format="JPEG", quality=94, subsampling=0)
