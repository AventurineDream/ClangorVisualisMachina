"""Play the banjo part on Someone Else Knows the Words."""


def part(track, bar, section, i, n, chord, next_chord, bpm, meter, hit, lead):
    """Emit one bar in quarter beats, taking the head when lead contains a phrase."""
    root = 60 + dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)[chord[0]] + ("#" in chord) - ("b" in chord)
    if root >= 68:
        root -= 12
    third = root + (3 if chord.endswith("m7") else 4)
    fifth = root + 7
    drone = 69 if track in (2, 5) else 67
    if section == "End" and i == n - 1:
        hit(0, 2, fifth, 0.24)
        return
    if lead:
        v = dict(A=0.54, B=0.59, A2=0.44, B2=0.65, A3=0.60)[section]
        for t, d, p in lead:
            hit(t, min(1.75, d * (0.92 if track == 3 else 0.64)), p, v - (0.05 if t % 1 else 0))
            if track == 1 and d >= 1.5 and i % 4 < 3 and chord != "D" and p != 67:
                hit(t + 1, 0.34, 67, 0.23)
        return
    if section == "Open":
        if track == 2 and i < 24:
            turns = [root, root, fifth, third, root + 12, drone, third, fifth]
            if i >= 8:
                turns = [third, third, drone, root + 12, fifth, third, drone, root]
            if i >= 16:
                turns = [root + 12, fifth, third, drone, root, fifth, third, root + 12]
            for j, p in enumerate(turns):
                if (i < 16 and j in (2, 5)) or (i % 8 == 7 and j >= 6 - i // 8):
                    continue
                hit(j / 2, 0.36, p, 0.44 + 0.006 * i + (0.10 if j in (0, 3, 6) else -0.08))
        if track == 5 and i >= 24:
            k = i - 24
            for j, p in enumerate(
                [root, drone, third, fifth, root + 12, drone]
                if k < 12
                else [root + 12, fifth, drone, third, root, fifth]
            ):
                accent = (6 * k + j) % 4 == 0
                if (k < 8 and not accent) or (k >= 20 and j >= 25 - k):
                    continue
                hit(j / 2, 0.72 if k < 8 else 0.4, p, 0.46 + 0.005 * k if accent else 0.29)
        return
    if section == "C" or i % 4 not in (1, 2):
        return
    v = 0.19 if section in ("Start", "End", "A2") else 0.28
    for t in [(1.5, 3), (0.5, 1.5), (2,), (1.25, 2.5), ((1,) if i % 2 else (0, 2)), (1, 3)][
        track - 1
    ]:
        hit(t, 0.68 if track == 3 else 0.23, third, v)
        if track in (2, 6):
            hit(t, 0.19, fifth, v - 0.04)
