"""Play the bass clarinet part on Someone Else Knows the Words."""


def part(track, bar, section, i, n, chord, next_chord, bpm, meter, hit, lead):
    """Emit one bar in quarter beats, taking the head when lead contains a phrase."""
    root = (
        {"C": 48, "D": 50, "E": 52, "F": 53, "G": 43, "A": 45, "B": 47}[chord[0]]
        + ("#" in chord)
        - ("b" in chord)
    )
    third = 3 if "m" in chord and "maj" not in chord else 4
    j = i % 8

    def play(at, length, pitch, v):
        hit(at, length, pitch, v, pressure=round(0.32 + 0.41 * v, 3))

    if lead:
        gate = [0.83, 0.62, 0.96, 0.74, 0.86, 0.7][track - 1]
        strength = {"A": 0.61, "A2": 0.49, "A3": 0.7, "B": 0.66, "B2": 0.74}[section]
        for k, (at, length, p) in enumerate(lead):
            play(at, min(meter - at, length) * gate, p - 12, round(strength * (0.9 if k else 1), 3))
        return
    if section == "Open":
        if not ((track == 1 and i < n // 2) or (track == 6 and i >= n // 2)):
            return
        second = i % (n // 2) >= 8
        pitches = [root, root + third, root + 7, root + 12, root + 12 + third]
        if track == 1:
            rhythm = [(0, 1.1), (1.5, 0.69), (3, 0.46)]
            line = [[1, 2, 3], [2, 1, 0], [0, 1, 2], [2, 1], [1, 2, 1], [3, 2, 1], [2, 3, 2], [1]]
            if second:
                line = [
                    [3, 4, 3],
                    [2, 3, 1],
                    [3, 2, 1],
                    [2],
                    [0, 2, 3],
                    [4, 3, 2],
                    [1, 2, 3],
                    [2, 1],
                ]
        else:
            rhythm = [(1, 0.43), (1.5, 1.19), (3, 0.73)]
            line = [[3, 2, 1], [2, 1, 0], [3, 1, 0], [2], [3, 2, 1], [4, 3, 2], [3, 2, 1], [0, 1]]
            if second:
                line = [[0, 1, 2], [1, 2, 3], [2, 3, 4], [3], [2, 1, 0], [0, 1, 2], [1, 2, 3], [2]]
        for k, index in enumerate(line[j]):
            at, d = rhythm[k]
            play(
                at, d, pitches[index], round(0.53 + 0.12 * second + 0.023 * (j % 4) - 0.035 * k, 3)
            )
        return
    if section == "End" and i == n - 1:
        play(0, 1.6, root, 0.32)
        return
    if section in ("Start", "End") and i < n // 2:
        return
    if section == "C":
        if j in (1, 5):
            play(0.5, meter - 1, root + third, 0.29)
        return
    if j not in (2, 6) and not (track == 5 and j in (3, 7)):
        return
    notes = [
        [(1.5, 0.94, 7)],
        [(2.5, 0.26, 0), (3, 0.29, 7)],
        [(1, 1.66, third)],
        [(1.25, 0.46, 7), (2.5, 0.55, third)],
        [(0, 0.51, 0), (2, 0.49, 7)] if j % 2 == 0 else [(1, 0.73, third)],
        [(3, 0.42, 7)],
    ]
    for at, d, step in notes[track - 1]:
        play(at, d, root + step, 0.35 if section != "B2" else 0.43)
