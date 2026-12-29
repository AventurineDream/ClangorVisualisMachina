"""Kite Socket bass performance."""

import re


def root(c):
    """Place the root in the first octave above low E."""
    notes = ["E", "F", "F#", "G", "G#", "A", "Bb", "B", "C", "C#", "D", "D#"]
    return 28 + notes.index(re.match("[A-G][#b]?", c)[0])


def part(track, bar, section, i, n, chord, next_chord, bpm, meter, hit):
    """Play one bar of the chosen take against the common chart."""
    t, s, j = track, section, i % 8
    r = root(chord)
    th = 3 if chord.endswith("m7") else 4
    approach = root(next_chord) - 1
    if approach < 28:
        approach += 12
    v = [0.78, 0.87, 0.67, 0.82][t - 1]
    if s in ["A3", "B2"]:
        v *= 1.09
    if s in ["Start", "C", "Break", "Recall"] or (s == "Bridge" and t == 1):
        v *= 0.62
    if s == "Solo" and t != 2:
        v *= 0.84
    if s == "End" and t in [1, 3]:
        v *= 1 - 0.54 * i / n
    if s == "End" and i == n - 1:
        hit(0, meter, r, v)
        return
    if (t == 3 and s == "Start") or (t == 2 and s == "Drums" and i < 8):
        return

    def play(seq, gate=0.83, slide=False):
        for k, (a, p) in enumerate(seq):
            gap = (seq[k + 1][0] if k < len(seq) - 1 else meter) - a
            opts = {}
            if slide and p in [th, th + 12]:
                opts = dict(glide_from=r + p - 1, glide_seconds=0.046, articulation="slide")
            hit(a, gap * gate, r + p, v * (1 if not k else 0.91 if p > 6 else 0.82), **opts)

    if t == 1:
        if s == "Bass":
            v = 0.74 + 0.008 * i
            line = [0, th, 7, 12, th + 12] if i < 8 else [0, 7, 12, th + 12, 19]
            if i % 2:
                line = [12, 7, th, 0, approach - r]
            play(list(zip([0, 0.75, 1.5, 2.5, 3.5], line, strict=False)), 0.89, True)
        elif s == "Bridge" or (s == "End" and i >= 12):
            play([(0, 0)], 0.74)
        elif i % 2:
            play([(0, 0), (1.5, 7), (2.5, 12)] + ([(3.5, approach - r)] if j == 7 else []))
        else:
            play([(0, 0), (1.5, th if i >= 8 else 0), (3, 7)])
    elif t == 2:
        if s == "Solo":
            v = 0.79 + 0.005 * i
            line = [
                [0, th, 7, 12, 7],
                [12, th + 12, 12, 7, th],
                [0, 7, th + 12, 12, 7],
                [7, th, 0, 7, approach - r],
            ][j % 4]
            seq = list(
                zip(
                    [[0, 0.5, 1.75, 2.5, 3], [0, 0.75, 1.5, 2.25, 3.5], [0, 0.5, 1.25, 2.5, 3]][
                        i // 8
                    ],
                    line,
                    strict=False,
                )
            )
            if j == 7:
                seq = [(0, 12), (1, 7), (1.75, th), (2.5, 0)]
            play(seq, 0.93, True)
        elif s in ["C", "Break", "Drums"]:
            play([(0, 0)], 0.46 if s != "C" else 0.88)
        elif s in ["B", "B2"]:
            play([(0, 0), (1.75, 7), (2.5, 12), (3, th)], 0.83)
        else:
            play(
                [
                    (0, 0),
                    (0.5, 0),
                    (1.75, 7),
                    (2.5, 12 if i % 2 else th),
                    (3, approach - r if j == 7 else 0),
                ],
                0.62,
            )
    elif t == 3:
        if s == "Bridge":
            v = 0.69 + 0.009 * i
            play(
                [(0, 12 + th), (1 if i % 2 else 1.5, 7)]
                + ([(2.5, approach - r)] if i >= 8 else []),
                0.94,
            )
        elif i % 2:
            play([(0, 0), (1, 7)] + ([(2.5, approach - r)] if j == 7 and s != "End" else []), 0.9)
        else:
            play([(0, 0)], 0.94)
    else:
        if s == "Bass":
            v = 0.63 + 0.012 * i
            seq = [
                (k / 2, [0, 7, 12, th, 7][(8 * i + k) % 5])
                for k in range(8)
                if (8 * i + k) % 5 in [0, 2, 3]
            ]
            play(seq, 0.81)
        elif s == "Drums":
            play([(0, 0)], 0.65)
        elif s == "Recall":
            play([(0, 0), (1.5, 0), (3, 7)])
        else:
            seq = [(0, 0), (1, 0), (2, 7 if s.startswith("B") else 0), (3, 0)]
            if i % 2 or s in ["End", "B2"]:
                seq.append((3.5, 12))
            play(seq, 0.68)
