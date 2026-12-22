"""Play the violin part on Someone Else Knows the Words."""


def part(track, bar, section, i, n, chord, next_chord, bpm, meter, hit, lead):
    """Emit one bar in quarter beats, taking the head when lead contains a phrase."""

    def bow(t, d, p, v):
        hit(
            t,
            d,
            p,
            v,
            pressure=round(0.38 + 0.47 * v, 3),
            vibrato_depth=0.14 if d > 0.72 else 0,
            vibrato_rate=5.7,
            vibrato_delay=0.21,
        )

    if lead:
        v = dict(A=0.68, B=0.76, A2=0.55, B2=0.81, A3=0.75)[section]
        for j, (t, d, p) in enumerate(lead):
            release = (0.92, 0.71, 0.98, 0.84, 0.87, 0.77)[track - 1]
            if i % 4 == 3 and j == len(lead) - 1:
                release *= 0.78
            bow(t, d * release, p, v if j == 0 else v - 0.07)
        return
    if section == "Open":
        if track == 3 and i < 16:
            # Two arcs that lean harder on the second ascent.
            low = [
                (74, 72, 70),
                (72, 69, 64),
                (70, 69, 67),
                (69, 65, 60),
                (65, 69, 74),
                (77, 74, 70),
                (74, 70, 67),
                (67, 64, 60),
            ]
            a, b, c = low[i % 8]
            v = 0.53 + 0.018 * i
            if i == 15:
                bow(0, 1.8, 72, v - 0.13)
            elif i % 4 == 3:
                bow(0, 2.52, a, v - 0.1)
            elif i >= 8:
                for t, p in enumerate((a, b, c, b, a, a + 12)):
                    bow(t * 0.5, 0.46, p, v - 0.025 * (t % 3))
            else:
                bow(0, 1.45, a, v)
                bow(1.5, 0.46, b, v - 0.08)
                bow(2, 0.96, c, v - 0.04)
        if track == 4 and 16 <= i < 31:
            a, b, c = [
                (62, 65, 69),
                (64, 69, 72),
                (67, 71, 74),
                (67, 72, 76),
                (65, 69, 72),
                (69, 74, 77),
                (68, 71, 76),
                (64, 68, 71),
            ][i % 8]
            for j, (t, p) in enumerate(
                zip((0, 1.25, 2.5), (a, b, c) if i < 24 else (c, b, a), strict=False)
            ):
                v = 0.56 + 0.014 * (i - 16)
                bow(t, 0.43 if j < 2 else 1.28, p, v)
                if i >= 24 and j < 2:
                    bow(t + 0.75, 0.32, p, v - 0.15)
        return
    root = {"C": 60, "D": 62, "E": 64, "F": 65, "F#": 66, "G": 67, "A": 69, "Bb": 70, "B": 71}[
        chord.rstrip("maj7")
    ]
    third = root + (3 if chord.endswith("m7") else 4)
    if section == "End" and i == n - 1:
        bow(0, meter * 0.83, root + 7, 0.35)
    elif section == "C":
        if i % 4 == 0:
            bow(0.5, meter - 1, third, 0.29)
    elif section in ("Start", "End"):
        if i % 4 == 2 and i < n - 2:
            bow(1, meter - 1.25, root + 7, 0.37)
    elif i % 4 == 1:
        for t in ((1.5, 3), (0.5, 1, 2.5), (1,), (1.25, 2.5), (1,), (1, 3))[track - 1]:
            bow(t, 1.67 if track == 3 else 0.34, third, 0.39 if section != "A2" else 0.31)
    elif track == 5 and i % 4 == 0:
        for t in (0, 2):
            bow(t, 0.61, root + 7, 0.38)
