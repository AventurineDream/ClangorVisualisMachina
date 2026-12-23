"""Print Mind the Gravy to the supplied fresh JPEG path with Pillow and NumPy."""

import math
import sys

import numpy as np
from PIL import Image, ImageDraw

INK = "#142435"
PAPER = "#ffe8b7"
RED = "#ed5730"
GOLD = "#ffc046"
TEAL = "#38a39a"
BROWN = "#842f21"


def print_cover():
    """Return the trimmed square print with a repeatable paper grain."""
    sheet = Image.new("RGB", (2400, 2400), INK)
    d = ImageDraw.Draw(sheet)

    def box(x, y, w, h, color, r=0):
        d.rounded_rectangle((x - w, y - h, x + w, y + h), radius=r, fill=color)

    def oval(x, y, w, h, color):
        d.ellipse((x - w, y - h, x + w, y + h), color)

    for x in range(0, 2400, 112):
        for y in range(0, 2400, 112):
            if (x + y) % 224:
                box(x, y, 56, 56, "#203949")
    for y in (768, 1632):
        for x in (790, 1200, 1610):
            box(x + 18, y + 26, 159, 188, INK, 60)
            box(x, y, 159, 188, TEAL, 60)
            box(x, y, 133, 119, INK, 39)
            box(x, y, 118, 102, "#207676", 30)
            for k in range(-2, 3):
                box(x + k * 48, y, 6, 82, TEAL)
            box(x, y + (147 if y > 1200 else -147), 99, 12, INK, 10)
    box(1214, 1236, 674, 339, INK, 124)
    box(1200, 1200, 674, 339, RED, 124)
    box(1200, 1200, 168, 339, GOLD)
    for x in (1030, 1370):
        box(x, 1200, 5, 339, INK)
    for y in (1033, 1372):
        for x in (790, 1200, 1610):
            if y == 1372 and x == 1610:
                continue
            oval(x + 9, y + 17, 139, 139, BROWN)
            oval(x, y, 139, 139, PAPER)
            for r, col in ((123, TEAL), (114, PAPER), (95, INK), (91, "#edca92"), (81, PAPER)):
                oval(x, y, r, r, col)
            for a in range(0, 360, 30):
                t = math.radians(a)
                oval(x + 104 * math.cos(t), y + 104 * math.sin(t), 5, 5, RED)
    for i in range(34):
        t = math.radians(52 + 9.7 * i)
        x = 1200 + (811 + (-1) ** i * 32) * math.cos(t)
        y = 1200 + (715 + (-1) ** i * 31) * math.sin(t)
        sole = Image.new("RGBA", (150, 100))
        pen = ImageDraw.Draw(sole)
        pen.ellipse((15, 30, 47, 67), BROWN)
        pen.ellipse((53, 19, 129, 77), BROWN)
        pen.arc((66, 27, 118, 68), 222, 330, PAPER, 5)
        sole = sole.rotate(-90 - math.degrees(t) + (-1) ** i * 13)
        sheet.paste(sole, (int(x) - 75, int(y) - 50), sole)
    for x, y in [(1510, 1740), (1540, 1670), (1660, 1580)]:
        oval(x, y, 19, 23, BROWN)
        oval(x - 4, y - 10, 6, 4, PAPER)
    for dx, dy, c in [(15, 20, INK), (0, 0, "#abcad1")]:
        box(1610 + dx, 1540 + dy, 23, 194, c, 22)
        oval(1610 + dx, 1720 + dy, 39, 59, c)
        oval(1610 + dx, 1330 + dy, 101, 141, c)
    oval(1619, 1325, 80, 118, "#5d8997")
    d.arc((1522, 1205, 1696, 1454), 120, 264, PAPER, 14)
    box(1599, 1566, 5, 95, PAPER)
    oval(1620, 1317, 56, 56, INK)
    oval(1620, 1317, 48, 48, GOLD)
    oval(1633, 1304, 24, 24, INK)
    oval(1641, 1295, 7, 7, PAPER)
    # Rotate before trimming to keep the table edge continuous in the bleed.
    crop = sheet.rotate(22, Image.Resampling.BICUBIC).crop((300, 300, 2100, 2100))
    rng = np.random.default_rng(901)
    grain = rng.normal(0, 8, (1800, 1800, 1))
    grain[rng.random((1800, 1800)) < 0.012] += 44
    return Image.fromarray(np.clip(np.asarray(crop) + grain, 0, 255).astype("uint8"))


if __name__ == "__main__":
    with open(sys.argv[1], "xb") as output:
        print_cover().save(output, "JPEG", quality=95, subsampling=0)
