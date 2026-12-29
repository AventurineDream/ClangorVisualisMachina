"""Play the piano part on Someone Else Knows the Words."""


def part(track, bar, section, i, n, chord, next_chord, bpm, meter, hit, lead):
    """Emit one bar in quarter beats, taking the head when lead contains a phrase."""
    root = 36 + dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)[chord[0]] + ("#" in chord) - ("b" in chord)
    third = 3 if "m" in chord and "maj" not in chord else 4
    notes = [root + x for x in (0, 7, 12, 12 + third, 19, 24, 24 + third, 31, 36, 36 + third)]
    j = i % 8
    level = dict(
        Start=0.39, A=0.71, B=0.77, A2=0.51, B2=0.86, A3=0.78, Open=0.64, End=0.52, C=0.27
    )[section]

    def key(at, length, k, v):
        hit(at, length, notes[k], max(0.18, v))

    if section == "End" and i == n - 1:
        for idx in (0, 2, 6, 7):
            key(0, meter * 0.91, idx, 0.31)
        return
    if section == "Open":
        if (track == 3 and i >= 16) or (track == 6 and i < 16):
            high = i % 16 >= 8
            level = 0.5 + 0.018 * (i % 16)
            if track == 3:
                if j % 2:
                    key(0, 2.76, 3, level * 0.84)
                    for k, index in enumerate((7, 6, 5, 4) if j < 7 else (6, 5)):
                        key(0.5 + k * 0.5, 0.47, index + high, level - k * 0.037)
                else:
                    key(0, 2.85, 7 + high, level)
                    for k, index in enumerate((0, 2, 3)):
                        key(k, 0.89, index, level * 0.74)
            else:
                for k, index in enumerate(([2, 3, 4], [6, 5, 4], [3, 4, 5], [7, 6])[i % 4]):
                    key((0, 1.5, 3)[k], (0.96, 0.72, 0.52)[k], index + 2 * high, level - 0.035 * k)
                if high and j % 2 == 0:
                    key(0.5, 2, 0, 0.48)
        elif not (track == 2 and i < 24) and i % 4 == 0:
            key(0, 1.28, 0, 0.31)
        return
    if section in ("Start", "End", "C"):
        if section == "C":
            if j in (0, 3, 4, 7):
                key(0, meter * 0.85, 0, 0.29)
                key(0.5, meter - 0.73, 5 + (j % 3), 0.26)
            elif i >= 8:
                key(meter - 1, 0.8, 3, 0.25)
            return
        rise = (i + 1) / n if section == "Start" else (n - i) / n
        v = 0.26 + 0.28 * rise
        key(0, 1.56, 0, v * 0.78)
        if track == 6 and section == "End" and j in (0, 4):
            for at, p in ((0, 64), (1.5, 67), (3, 72)):
                hit(at, 0.84, p, v)
        else:
            grid = [
                (0, 1.5, 3),
                (0, 0.5, 1.5),
                (0, 0.5, 2),
                (0, 1.25, 2.5),
                (0, 2) if i % 2 == 0 else (1,),
                (1, 1.5, 2, 3),
            ][track - 1]
            for k, at in enumerate(grid):
                if rise < 0.35 and k:
                    break
                key(
                    at,
                    0.33 if track in (2, 4) else 0.87,
                    ([5, 6, 7, 8] if j % 2 == 0 else [7, 5, 4, 3])[k],
                    v - 0.035 * k,
                )
        return
    if lead:
        for k, (at, length, p) in enumerate(lead):
            accent = 0.065 if track == 4 and p % 12 == 8 else 0
            shift = -12 if track == 1 and section == "A2" else 0
            hit(
                at,
                length * [0.83, 0.54, 0.97, 0.62, 0.8, 0.77][track - 1],
                p + shift,
                min(0.87, level - k * 0.035 + accent),
            )
        if track == 3 and j % 2 == 0:
            for k in range(3):
                key(k, 0.8, [0, 2, 3][k], 0.34)
        elif j % 2 == 0:
            key(0, 1.13, 0, level * 0.65)
        return
    if track == 3 and section == "A" and i < 4:
        return
    if section == "A2" and i % 2:
        return
    if track == 5:
        for at in (0, 2) if i % 2 == 0 else (1,):
            key(at, 0.62, 0 if at == 0 else 1, level * 0.64)
    elif i % 4 != 3:
        key(
            1.25 if track == 4 else 0,
            0.44 if track in (2, 4) else 1.45,
            0 if i % 4 != 1 else 1,
            level * 0.67,
        )
        if section in ("B2", "A3") or i % 4 == 0:
            key([3, 2.5, 1, 2.5, 1, 3][track - 1], 0.51, 3 if track != 2 else 1, level * 0.52)
