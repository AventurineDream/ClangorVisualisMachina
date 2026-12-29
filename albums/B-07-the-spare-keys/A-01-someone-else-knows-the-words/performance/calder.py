"""Play the marimba part on Someone Else Knows the Words."""


def part(track, bar, section, i, n, chord, next_chord, bpm, meter, hit, lead):
    """Emit one bar in quarter beats, taking the head when lead contains a phrase."""
    root = 48 + dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)[chord[0]] + ("#" in chord) - ("b" in chord)
    third = 3 if "m" in chord and "maj" not in chord else 4
    tones = [root + x for x in (0, third, 7, 12, 12 + third, 19, 24)]
    level = dict(Start=0.41, A=0.72, B=0.8, C=0.36, A2=0.57, B2=0.86, A3=0.79, End=0.47, Open=0.68)[
        section
    ]
    if lead:
        for j, (t, d, p) in enumerate(lead):
            hit(
                t,
                min(0.78, d * (0.88 if track == 3 else 0.68)),
                p,
                level * (1 if not j else 0.88 + 0.09 * (j % 2)),
            )
        return
    if section == "End" and i == n - 1:
        hit(0, 0.9, root + 12, 0.36)
        return
    if section == "Open":
        if track == 2 and i >= 24:
            k = i - 24
            pattern = [(0, 2), (0.5, 2), (1.5, 3), (2.5, 4), (3.5, 5)]
            if k % 4 == 3:
                pattern = [(0, 4), (1.5, 2)]
            elif k % 2:
                pattern = [(0.5, 5), (1, 4), (2.5, 3), (3, 2)]
            for t, x in pattern:
                hit(t, 0.31, tones[x + (8 <= k < 16)], 0.58 + 0.011 * k - 0.06 * (t % 1))
        if track == 4 and i < 16:
            for j, t in enumerate([0, 1.25, 2.5, 3.25, 3.75]):
                if j >= (1 if i == 15 else 3 if i < 8 else 5):
                    break
                hit(
                    t,
                    0.21,
                    tones[([1, 2, 4, 3, 2] if i % 2 == 0 else [5, 3, 2, 1, 0])[j]],
                    0.6 + i * 0.014 - j * 0.025,
                )
        return
    if section in ("Start", "C", "End") and i % 4 != 2:
        return
    if i % 4 == 3 or (track != 5 and i % 4 == 1):
        return
    patterns = {
        1: [(1.5, 1), (3, 2)],
        2: [(0.5, 2), (0.75, 2), (2.5, 1)],
        3: [(2.5, 4)],
        4: [(1.25, 2), (2.5, 1)],
        5: [(0, 0), (2, 2)] if i % 2 == 0 else [(1, 3)],
        6: [(1, 2), (3, 3)],
    }
    for j, (t, x) in enumerate(patterns[track]):
        if section == "C" and j:
            break
        hit(
            t,
            0.39 if track == 3 else 0.2,
            tones[x + (i % 8 >= 4)],
            max(0.21, level * 0.63 - j * 0.035),
        )
