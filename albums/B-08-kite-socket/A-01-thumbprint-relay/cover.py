"""Della Nip's near miss. Run with Pillow to proof the jacket beside this file."""

from pathlib import Path

from PIL import Image, ImageDraw

ink, red, rose, mint, teal, gold, cream = (
    "#100923",
    "#fa5037",
    "#bf2246",
    "#51dcc4",
    "#168599",
    "#ffbe38",
    "#fff1d1",
)
plate = Image.new("RGB", (4000, 4000), ink)
pen = ImageDraw.Draw(plate)


def shape(color, start, *segments, edge=0):
    """Sample quadratic cuts in jacket coordinates before reducing the print."""
    points = [start]
    for seg in segments:
        if len(seg) == 2:
            points.append(seg)
            continue
        x, y = points[-1]
        a, b, c, d = seg
        for i in range(1, 65):
            t = i / 64
            s = 1 - t
            points.append(
                (s * s * x + 2 * t * s * a + t * t * c, s * s * y + 2 * t * s * b + t * t * d)
            )
    xy = [(4 * x, 4 * y) for x, y in points]
    pen.polygon(xy, color)
    if edge:
        pen.line(xy + xy[:1], ink, width=edge * 4, joint="curve")


def disk(color, x, y, r, h=None):
    """Cut a round or oval detail."""
    h = h or r
    pen.ellipse(((x - r) * 4, (y - h) * 4, (x + r) * 4, (y + h) * 4), color)


# A sloping track with three different margins of error.
for i in range(3):
    shape("#5536a5", (0, 570 + i * 142), (1050, 35 + i * 142), (0, 702 + i * 142))
for x, y, r in [(80, 480, 29), (594, 82, 40), (910, 390, 23), (210, 934, 44), (941, 917, 20)]:
    shape(
        cream,
        (x, y - r),
        (x + r * 0.22, y - r * 0.2),
        (x + r, y),
        (x + r * 0.22, y + r * 0.2),
        (x, y + r),
        (x - r * 0.22, y + r * 0.2),
        (x - r, y),
        (x - r * 0.22, y - r * 0.2),
    )
shape(red, (79, 1050), (203, 669), (381, 527), (573, 764), (407, 1050), edge=19)
shape(cream, (231, 1050), (311, 737, 483, 760), (375, 1050))
shape(rose, (313, 445), (-126, 316, 26, 207), (113, 154, 373, 361), edge=18)
shape(gold, (283, 373), (34, 307, 57, 255), (89, 224, 283, 373))
shape(red, (321, 365), (63, -12, 233, 29), (357, 63, 425, 333), edge=18)
shape(cream, (349, 295), (165, 59, 234, 84), (294, 101, 349, 295))
# Bent checkerboard hems terminate off the trim.
for j in range(2):
    for i in range(7):

        def corner(a, b):
            """Warp one scarf tile with its neighbours."""
            return (a * 60 - 28, 629 + 64 * b + 64 * a - 11 * a * a)

        shape(
            gold if (i + j) % 2 else ink,
            corner(i, j),
            corner(i + 1, j),
            corner(i + 1, j + 1),
            corner(i, j + 1),
        )
shape(
    red,
    (230, 484),
    (226, 241, 467, 239),
    (613, 239, 627, 423),
    (694, 587, 455, 651),
    (270, 680, 230, 484),
    edge=18,
)
shape(rose, (244, 495), (325, 613, 522, 576), (412, 719, 263, 562))
disk(ink, 490, 378, 97, 123)
disk(cream, 490, 378, 83, 109)
disk(ink, 531, 351, 41, 66)
disk(cream, 518, 321, 14)
shape(ink, (290, 383), (372, 247, 406, 281), (434, 302, 290, 383))
shape(cream, (381, 553), (409, 456, 615, 425), (722, 443, 614, 548), (461, 711, 381, 553), edge=12)
shape(ink, (598, 429), (682, 368, 663, 433), (650, 477, 598, 429))
shape(ink, (456, 548), (515, 567, 606, 488), (526, 592, 456, 548))
for y in [497, 530, 563]:
    shape(ink, (443, y), (321, y + (y - 530) * 0.9), (446, y + 7))
# A huge leading glove crosses the scarf and grazes the ball's path.
shape(teal, (289, 711), (497, 581), (699, 877), (457, 1014), edge=20)
shape(mint, (310, 716), (377, 682), (523, 952), (462, 986))
shape(
    mint,
    (529, 859),
    (365, 630, 494, 539),
    (561, 485, 624, 562),
    (810, 323, 937, 523),
    (1060, 757, 786, 895),
    (621, 1001, 529, 859),
    edge=22,
)
shape(teal, (511, 807), (733, 985, 968, 639), (923, 821, 728, 910), (589, 968, 511, 807))
shape(ink, (621, 551), (576, 604, 627, 681), (553, 621, 621, 551))
shape(cream, (693, 538), (816, 414, 899, 545), (807, 501, 693, 538))
disk(ink, 801, 365, 79)
disk(gold, 801, 365, 65)
disk(cream, 783, 340, 20)
for x in [741, 830, 919]:
    shape(gold, (769 + (x - 741) * 0.52, 275), (x, 134), (785 + (x - 741) * 0.52, 267))
plate.resize((1600, 1600), Image.Resampling.LANCZOS).save(
    Path(__file__).with_name("cover.jpg"), quality=96, subsampling=0
)
