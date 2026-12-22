"""Play the harp part on Someone Else Knows the Words."""


def part(track, bar, section, i, n, chord, next_chord, bpm, meter, hit, lead):
    """Emit one bar in quarter beats, taking the head when lead contains a phrase."""
    if lead:
        for index, (t, d, p) in enumerate(lead):
            v = {"A": 0.72, "A2": 0.60, "A3": 0.78, "B": 0.77, "B2": 0.82}[section]
            hit(t, d * 0.96, p, v - (0.05 if index % 2 else 0))
        return
    root = (
        60
        + {"C": 0, "D": 2, "E": 4, "F": 5, "F#": 6, "G": 7, "A": 9, "Bb": 10, "B": 11}[
            chord.rstrip("maj7")
        ]
    )
    if root >= 68:
        root -= 12
    tones = [
        root - 5,
        root,
        root + (3 if "m" in chord and "maj" not in chord else 4),
        root + 7,
        root + 12,
        root + (15 if "m" in chord and "maj" not in chord else 16),
        root + 19,
    ]

    def sound(t, k, v, d=1.35):
        hit(t, min(d, meter - t), tones[k], round(v, 3))

    if section == "End" and i == n - 1:
        sound(0, 4, 0.36, meter)
        return
    if section == "Open":
        if track == 1 and i >= n // 2:
            j = i - n // 2
            line = [[1, 2, 3, 4], [5, 4, 2], [2, 3, 5, 6], [4, 3]][j % 4]
            if j >= 8:
                line = line[::-1]
            if j == 15:
                line = [3, 2, 1]
            for a, k in enumerate(line):
                sound([0.5, 1.5, 2, 3][a], k, 0.58 + 0.01 * j + 0.04 * (a == 1))
        elif track == 5 and i < n // 2:
            j = i % 8
            for t in [0, 2] if i % 2 == 0 else [1]:
                k = [1, 3, 2, 4, 3, 5, 4, 2, 1, 3, 5, 4][3 * (j // 2) + (2 if i % 2 else t // 2)]
                if i >= 8:
                    sound(t, k - 1, 0.46, 0.72)
                if i >= 16:
                    sound(t + 0.166667, k, 0.55, 0.72)
                sound(
                    t + (0.333333 if i >= 16 else 0.25 if i >= 8 else 0),
                    k + int(i >= 8),
                    0.57 + 0.009 * i,
                    1.65,
                )
        elif i % 8 == 5:
            sound(meter - 1.5, 2, 0.27)
        return
    if section == "C":
        if i % 8 in (2, 6):
            sound(meter - 1, 5, 0.24)
        return
    if section == "End" and i >= n - 4:
        return
    if i % 4 == 0 or i % 8 == 7 or (section in ("Start", "End", "A2") and i % 2 == 0):
        return
    motifs = {
        1: [(0.5, 2), (2.5, 4)],
        2: [(0.5, 3), (0.75, 2), (2.5, 1)],
        3: [(1.5, 1), (2, 3)],
        4: [(1.25, 4), (2.5, 2)],
        5: [(1, 3)] if i % 2 else [(0, 1), (2, 2)],
        6: [(1.5, 2), (3.5, 4)],
    }
    for a, (t, k) in enumerate(motifs[track]):
        if a and i % 4 == 1:
            break
        sound(
            t,
            k + int(i % 4 == 2),
            0.32 + 0.08 * (section in ("B", "B2", "A3")) + 0.03 * a,
            0.23 if track == 2 else 1.35,
        )
