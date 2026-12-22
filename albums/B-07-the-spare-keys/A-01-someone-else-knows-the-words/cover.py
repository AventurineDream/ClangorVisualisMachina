"""Print six impressions of the stage heron. Run from the project with PYTHONPATH=src."""

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from clangor_visualis_machina.viz.albums.spare_figures import heron


def print_cover():
    """Lay the print flat before turning the page diagonally and adding paper grain."""
    night = "#141b3a"
    blue = "#214887"
    cream = "#ffdfae"
    mint = "#61cdc0"
    coral = "#fa6152"
    gold = "#ffa53c"
    image = Image.new("RGB", (2400, 2400), night)
    d = ImageDraw.Draw(image)
    d.ellipse((740, 740, 1660, 1660), fill=blue)
    for r in range(470, 540, 15):
        d.ellipse((1200 - r, 1200 - r, 1200 + r, 1200 + r), outline=blue, width=4)

    def hand(x, sign, c, sleeve, front):
        def p(a, b):
            return x + a, 1200 + sign * b

        def poly(t, *pts):
            d.polygon([p(*pair) for pair in pts], fill=t)

        if front:
            poly(
                c,
                (-113, 210),
                (-113, 168),
                (-94, 113),
                (-68, 90),
                (-43, 94),
                (-39, 113),
                (-60, 157),
                (-56, 206),
            )
            poly(cream, (-94, 122), (-76, 102), (-56, 104), (-56, 115), (-72, 131))
            return
        poly(sleeve, (-143, 1020), (-81, 333), (80, 333), (156, 1020))
        for k in range(-60, 76, 26):
            poly(night, (k, 368), (k + 5, 368), (k * 2 + 15, 1000), (k * 2, 1000))
        poly(
            c,
            (-65, 367),
            (-67, 293),
            (-113, 210),
            (-78, 142),
            (95, 143),
            (89, 231),
            (64, 309),
            (64, 367),
        )
        for j in range(4):
            a = -76 + j * 44
            b = (59, 20, 34, 79)[j]
            poly(
                c,
                (a, 185),
                (a - 5, b + 12),
                (a + 6, b),
                (a + 25, b),
                (a + 31, b + 13),
                (a + 36, 185),
            )
            poly(night, (a, 157), (a + 4, 157), (a + 6, 217))
        poly(night, (-62, 205), (-16, 237), (-9, 274), (-21, 241))
        poly(night, (64, 230), (26, 251), (12, 252))
        poly(cream, (-86, 332), (82, 332), (85, 366), (-88, 366))
        poly(night, (47, 349), (57, 339), (67, 349), (57, 359))

    hands = [
        (580 + i * 246 - (176 if i == 5 else 0), (-1) ** i, c, s)
        for i, (c, s) in enumerate(
            ((mint, coral), (gold, mint), (coral, blue), (mint, coral), (gold, mint), (coral, blue))
        )
    ]
    for args in hands:
        hand(*args, False)
    d.rectangle((437, 1060, 1792, 1364), fill=coral)
    d.rectangle((430, 1048, 1780, 1352), fill=cream)
    for x in range(450, 1775, 28):
        for y in (1062, 1338):
            d.ellipse((x - 6, y - 6, x + 6, y + 6), fill=night)
    for i in range(len(hands)):

        def point(a, b, x=580 + i * 246, i=i):
            return round(x + a * 2.12), round(1200 + b * 2.12 - (37 if i == 5 else 0))

        tint = ("#829aa9", "#718eaa", "#567e9e", "#386395", "#224689")[i] if i < 5 else blue
        colors = (night, blue, coral, tint, mint, gold)
        heron(d, point, 1, (0.06, 0.34, 0.79, 1.14, 1.43, 1.68)[i], 0.4, colors, i != 5)
    for args in hands:
        hand(*args, True)
    image = image.rotate(35, resample=Image.Resampling.BICUBIC).crop((400, 400, 2000, 2000))
    rng = np.random.default_rng(7001)
    grain = rng.normal(0, 7, (1600, 1600, 1)).astype(np.int16)
    result = np.clip(np.asarray(image) + grain, 0, 255).astype(np.uint8)
    Image.fromarray(result).save(Path(__file__).with_suffix(".jpg"), quality=95, subsampling=0)


if __name__ == "__main__":
    print_cover()
