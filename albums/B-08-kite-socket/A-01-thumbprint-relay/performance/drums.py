"""Kite Socket drums performance."""


def part(track, bar, section, i, n, chord, next_chord, bpm, meter, hit):
    """Play one bar of the chosen take against the common chart."""
    t, s, j = track, section, i % 8
    if t == 3 and s == "Start":
        return
    v = dict(
        Start=0.58,
        A=0.74,
        B=0.82,
        C=0.48,
        A2=0.79,
        B2=0.89,
        A3=0.91,
        Bridge=0.43,
        Bass=0.5,
        Break=0.34,
        Solo=0.66,
        Drums=0.91,
        Recall=0.52,
        End=0.9,
    )[s]
    if t == 3:
        if s == "Solo":
            v = 0.42 + i * 0.011
        if s in ("A", "A2", "End"):
            v -= 0.19 if s != "End" else 0.5
    if t == 1 and s == "End":
        v -= i * 0.026
    if t == 2 and s == "A":
        v = 0.86

    def d(at, k, f=1):
        length = 3 if k in (49, 57) else 1 if k in (51, 46, 59) else 0.45
        hit(at, length, k, v * f, preset="Snap")

    if s == "End" and i == n - 1:
        d(0, 36)
        d(0, 59 if t == 3 else 49, 0.72)
        return
    if s == "Break":
        if i >= 4:
            d(2, 44, 0.83)
        return
    if s == "Drums":
        if t == 2:
            # Pass the five attacks down the shells, then fill their gaps.
            for a, k in zip(
                [0, 0.5, 1.75, 2.5, 3],
                [
                    [50, 47, 38, 45, 41],
                    [38, 40, 50, 47, 43],
                    [41, 43, 45, 47, 50],
                    [50, 38, 47, 38, 41],
                ][j % 4],
                strict=False,
            ):
                if j != 7 or a <= 1.75:
                    d(a, k, 0.95 if a in (0, 3) else 0.8)
            for a in [0, 2.5] if j < 7 else [0]:
                d(a, 36)
            if j in (2, 5, 6) or (i >= 8 and j < 7):
                for a in [0.75, 1.25, 2, 3.25, 3.5, 3.75]:
                    d(a, 38 if a < 3 else 43, 0.4 + 0.11 * (a % 1))
            if j == 7:
                for q in range(4 if i == 7 else 6):
                    d(2 + q * 0.25, [38, 40, 50, 47, 45, 41][q], 0.58 + q * 0.074)
        else:
            for a in range(4):
                d(a, 36, 0.92)
            for q in range(8):
                pos = i * 8 + q
                if j == 7 and q >= 4:
                    continue
                if pos % 5 == 0:
                    d(q / 2, [50, 47, 45, 41][pos // 5 % 4])
                elif pos % 5 == 3 and i >= 4:
                    d(q / 2, 38, 0.68)
                elif i >= 8:
                    d(q / 2, 37, 0.45)
                if i >= 12 and q % 2:
                    d(q / 2 + 0.25, 40, 0.45)
        return
    soft = v < 0.6
    fill = j == 7 and not soft and s not in ("Solo", "Bass")
    crash = i == 0 and not soft and s != "Solo"
    if crash:
        d(0, 49 if s.startswith("A") else 57, 0.55)
    if t == 3:
        d(i % 2, 35, 0.91)
        if s == "Bridge" and i < 8:
            return
        d(1.5 if i % 2 else 2, 37 if v < 0.74 else 38, 0.79)
        for a in [0.5, 2] if i % 2 else [0, 1.5]:
            if not (crash and a == 0):
                d(a, 51 if j < 6 else 59, 0.54 if a < 1 else 0.38)
        if fill:
            d(2.5, 45, 0.66)
        return
    if t == 1 or s == "Recall":
        for a in [0, 1.5, 3] if not soft or s == "Recall" else [0, 3] if j % 2 else [0]:
            d(a, 36, 1 if not a else 0.86)
        d(2, 37 if soft else 38)
        if not soft and j % 2 == 0:
            d(1.75, 38, 0.27)
        if (s == "Bridge" and i < 8) or (s == "End" and i > 15):
            return
    elif t == 2:
        for a in [0, 1.75, 2.5] if not soft else [0, 2.5]:
            d(a, 36, 0.93)
        for a in [1, 3]:
            d(a, 37 if soft else 38)
    else:
        for a in range(4):
            d(a, 36, 1 if not a else 0.89)
        if s != "Bass":
            for a in [1, 3]:
                d(a, 37 if soft else 38, 0.9)
    for q in range(8):
        if (crash and not q) or (fill and q >= 6):
            continue
        if (soft and q % 2 == 0) or (t == 2 and q in (2, 3, 6)):
            continue
        if t == 4 and s != "Recall" and (i * 8 + q) % 5 == 0:
            d(q / 2, 46, 0.65)
        elif t == 1 and q == 7 and not soft:
            d(3.5, 46, 0.49)
        else:
            d(q / 2, 42, 0.31 if q % 2 else 0.46)
    if fill:
        for q, k in enumerate(([50, 47, 43], [38, 45, 41], [40, 47, 41])[(bar // 8) % 3]):
            d(3.25 + 0.25 * q, k, 0.53 + 0.13 * q)
