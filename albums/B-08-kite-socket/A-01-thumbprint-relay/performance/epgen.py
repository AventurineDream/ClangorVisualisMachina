"""Kite Socket session score. Unit is a quarter note."""

import json
import re
from math import ceil
from pathlib import Path

ROOT = Path(__file__).parent
plans = [
    (
        144,
        4,
        "D",
        "Start8 A24 B16 A2:24 Bass16 Bridge16 B2:16 Solo16 A3:24 End20",
        "D Gmaj7 Bm7 A D Gmaj7 Em7 A",
        "Bm7 F#m7 Gmaj7 D Em7 F#m7 Gmaj7 A",
        "Em7 Bm7 Gmaj7 D Em7 Bm7 Gmaj7 A",
    ),
    (
        160,
        4,
        "Em",
        "A32 B24 Break8 C24 A2:32 Solo24 Drums16 B2:24 End24",
        "Em7 Cmaj7 D B7 Em7 Cmaj7 Am7 B7",
        "G D Am7 Em7 Cmaj7 G Am7 B7",
        "Am7 Cmaj7 Em7 D Am7 Cmaj7 B7 B7",
    ),
    (
        120,
        3,
        "F",
        "Start8 A24 B24 C16 A2:24 Solo32 B2:24 Bridge16 A3:24 End8",
        "Fmaj7 Am7 Bbmaj7 C Dm7 Am7 Gm7 C",
        "Dm7 Bbmaj7 Fmaj7 C Dm7 Bbmaj7 Gm7 A7",
        "Gm7 C Am7 Dm7 Gm7 C Bbmaj7 C",
    ),
    (
        180,
        4,
        "A",
        "Start8 A32 B24 C24 Bass16 A2:32 Drums16 Solo24 B2:24 Recall16 End16",
        "A E F#m7 D A E D E",
        "D E C#m7 F#m7 Bm7 C#m7 D E",
        "F#m7 A D C#m7 F#m7 A Bm7 E",
    ),
]


def chart(track):
    """Expand section lengths and turnaround substitutions."""
    _bpm, _meter, _key, form, a, b, c = plans[track - 1]
    for tag in form.split():
        section, num = re.fullmatch(r"(\w+?):?(\d+)", tag).groups()
        changes = {
            "B": b,
            "B2": b,
            "C": c,
            "Bridge": c if track == 1 else b,
            "Solo": b if track in [1, 4] else c,
            "Drums": "Em7" if track == 2 else c,
        }.get(section, a).split()
        chords = [changes[i % len(changes)] for i in range(int(num))]
        if section == "End":
            if track == 1:
                chords[-4:] = ["D", "Gmaj7", "A", "D"]
            chords[-1] = a.split()[0]
        yield section, chords


# One line per cycle. Accidentals implied by the signature.
heads = [
    (
        "A3 d3 f2 | e2 d B3 A2 | F3 A3 d2 | c3 B A2 z2 | A3 d3 a2 | "
        "g2 f e d2 B2 | e2 F G B2 A2 | c2 e2 A3 z",
        "f4 e2 d2 | c2 A2 F2 z A | B4 A2 G2 | F2 E D F2 A2 | G4 B3 e | "
        "c4 A3 F | G B d e g3 f | e4 z2 c2",
    ),
    (
        "e e z2 z B d2 | e2 G2 A B c2 | d d z2 z A F2 | ^D2 F B2 z3 | "
        "e e z2 z B g2 | e2 d2 c B G2 | A c e2 c B A2 | B3 ^d e2 z2",
        "B4 d3 B | A2 F A d4 | c3 B A2 c2 | B2 G2 E4 | G4 c3 e | "
        "d2 B2 G2 A2 | c2 B A c2 e2 | ^d4 B2 z2",
    ),
    (
        "A2 c3 A | G2 E2 C2 | D3 F2 A | G4 z G | F2 A3 d | c2 B2 A2 | G A B2 d2 | c4 z2",
        "d3 e f2 | d2 B3 A | c3 d c2 | G4 E2 | F G A2 d2 | B3 A G2 | D2 F2 G2 | ^c4 z2",
    ),
    (
        "e2 c B A2 E2 | B2 c2 B E z2 | c2 A G F2 A2 | d3 c B2 z2 | "
        "e2 c B A2 c2 | B2 e2 g2 e2 | f2 e d A2 B2 | e4 z2 E2",
        "F2 A2 d4 | B2 e2 g4 | e3 c B2 G2 | A4 F4 | F2 B2 d4 | G2 c2 e4 | a2 f2 e2 d2 | B4 z2 G2",
    ),
]


def melody(track, theme):
    """Read the head in eighths and yield timed notes per bar."""
    for measure in heads[track - 1][theme].split("|"):
        events = []
        beat = 0
        for accidental, n, k in re.findall(r"([\^]?)([a-gA-Gz])(\d*)", measure):
            length = int(k or 1) / 2
            if n != "z":
                degree = n.upper()
                sharps = ["FC", "F", "", "FCG"][track - 1]
                midi = (
                    60
                    + dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)[degree]
                    + 12 * n.islower()
                    + (degree in sharps or accidental == "^")
                    - (track == 3 and degree == "B")
                )
                events.append((beat, length, midi))
            beat += length
        assert beat == plans[track - 1][1], measure
        yield events


def generate(track, players, title, scene="", limit=None):
    """Collect the three performances into a Studio score."""
    bpm, meter, key = plans[track - 1][:3]
    bars = [
        (section, i, len(chords), chord)
        for section, chords in chart(track)
        for i, chord in enumerate(chords)
    ]
    duration = ceil(len(bars) * meter * 60 / bpm) + 2
    notes = []
    for bar, (section, i, n, chord) in enumerate(bars):
        if limit and bar >= limit:
            break
        for member, player in players:

            def hit(offset, duration, midi, velocity, *, member=member, bar=bar, **kwargs):
                notes.append(
                    dict(
                        member=member,
                        time=round((bar * meter + offset) * 60 / bpm, 6),
                        duration=round(duration * 60 / bpm, 6),
                        midi=midi,
                        velocity=round(velocity, 5),
                        **kwargs,
                    )
                )

            player(
                track,
                bar,
                section,
                i,
                n,
                chord,
                bars[min(bar + 1, len(bars) - 1)][3],
                bpm,
                meter,
                hit,
            )
    key = "E minor" if track == 2 else key + " major"
    info = dict(
        title=title,
        key=key,
        tempo=bpm,
        beats_per_bar=meter,
        duration=duration,
        seed=8800 + track,
        scene=scene,
    )

    def table(data):
        return "".join(f"{k} = {json.dumps(v)}\n" for k, v in data.items())

    return table(info) + "".join("\n[[notes]]\n" + table(note) for note in notes)


def tones(chord):
    """Stack chord members in the keyboard range."""
    root, remainder = re.fullmatch(r"([A-G][#b]?)(.*)", chord).groups()
    base = 48 + ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "Bb", "B"].index(root)
    third = 3 if remainder == "m7" else 4
    top = 11 if remainder == "maj7" else 10 if remainder else 12
    return [base + o + v for o in [0, 12, 24] for v in [0, third, 7, top] if v != 12]


def lead(t, bar, s, i, n, chord, next_chord, bpm, m, hit):
    """Play one bar of the selected synthesizer take."""
    j = i % 8
    lap = i // 8
    scale = tones(chord)
    patch = ["Lacquer", "Carbon", "Kelp", "Lacquer"][t - 1]
    gain = [0.82, 0.87, 0.72, 0.84][t - 1]
    if s == "Start":
        gain *= 0.7 + 0.04 * i
    if s in ["Bridge", "C", "Break", "Recall"]:
        gain *= 0.59
    if s in ["B2", "A3"]:
        gain *= 1.07
    if s == "End" and t in (1, 3):
        gain *= 1 - 0.58 * i / n

    def sing(pos, length, note, strength=1, preset=patch, **opts):
        if length >= 1.35:
            opts.update(vibrato_delay=0.16, vibrato_depth=0.12, vibrato_rate=5.4)
        hit(pos, length, note, gain * strength, preset=preset, **opts)

    if s == "End" and i == n - 1:
        for k, p in enumerate([scale[1], scale[2], scale[0] + 24]):
            sing(0, m - 0.3, p, [0.37, 0.44, 1][k])
        return
    if s == "Drums" and i < 8:
        return
    # Feature accompaniment. Give bass the middle of the phrase.
    shell = [next(p for p in scale if p >= 54 and p % 12 == pc % 12) for pc in [scale[1], scale[2]]]

    def comp(at, duration=0.45, level=0.35, sound="Dimple"):
        for k, p in enumerate(shell):
            sing(at, duration, p, level, sound, pan=[-0.38, 0.34][k])

    if s == "Solo" and t != 2:
        feature(t, i, n, m, scale, sing)
        if i >= n // 2 and j not in [3, 7]:
            comp(0.5 if t != 3 else 0, 0.8, 0.33, "Kelp")
        return
    if s == "Bass" or s == "Solo" or (s == "Bridge" and t == 3):
        if j in [0, 2, 4, 6]:
            comp(0, 1.75, 0.36, "Kelp")
        if lap and j % 2:
            for idx, off in enumerate([m - 1, m - 0.5]):
                sing(off, 0.29, scale[5 - idx], 0.5, "Dimple", pan=-0.27)
        return
    if s == "Drums":
        if j % 2 == 0:
            comp(0, 1.5, 0.32, "Kelp")
        else:
            comp(m - 0.5, 0.32, 0.5, "Carbon")
        return
    if s == "Break":
        if j in [0, 1, 4, 5]:
            sing(0, 0.42, 64 if not j % 2 else 60, 0.93, "Dimple")
        if j == 7:
            sing(2, 1.8, 71, 0.87, "Kelp", glide_from=59, glide_seconds=0.57)
        return
    if s in ["C", "Bridge"]:
        # A narrow cantus behind a moving broken chord.
        cantus = {
            1: [71, 74, 71, 69, 67, 66, 67, 69],
            2: [69, 67, 64, 66, 69, 72, 71, 63],
            3: [70, 72, 76, 77, 79, 76, 74, 72],
            4: [73, 76, 78, 76, 73, 69, 71, 76],
        }[t]
        sing(0, m - 0.35, cantus[j], 1, "Kelp", pan=-0.17)
        if lap or s == "Bridge":
            for q, idx in enumerate([1, 2, 3, 2, 4, 3, 2, 1][: 2 * m]):
                if t == 2 and q % 2 == 0 and lap == 1:
                    continue
                sing(q * 0.5, 0.31, scale[idx], 0.5 + 0.12 * (q % 3 == 0), "Dimple", pan=0.36)
        return
    if s in ["A", "A2", "A3", "B", "B2", "End", "Recall", "Start"]:
        head = 1 if s == "Recall" else t
        entries = list(melody(head, int(s in ["B", "B2"])))[j]
        # Set a different register, countermotion or decay on each pass.
        final = s in ["A3", "B2"] or (s == "End" and t in [2, 4])
        invert = lap == 1 and s not in ["Recall", "End"]
        if s == "A2" and lap == 0:
            invert = True
        if s == "Start" and t == 3:
            comp(0, 1.4, 0.28, "Kelp")
        if s in ["B", "B2"]:
            comp(0, m - 0.4, 0.33, "Kelp")
        elif s == "A2" and not lap:
            comp(m - 0.5, 0.31, 0.44, "Carbon")
        elif (lap or final) and s != "Recall":
            for at in {1: [0.5, 2.5], 2: [1.75, 3], 3: [1, 2], 4: [0.5, 2.5]}[t]:
                comp(at, 0.4, 0.31)
        if t == 4 and (lap >= 2 or s == "B2") and s != "End":
            for q in range(8):
                if (8 * i + q) % 5 == 0:
                    sing(q * 0.5, 0.28, scale[3] + 12, 0.51, "Dimple", pan=-0.45)
        if s == "End" and t == 1 and i >= 16:
            entries = [(0, 1.5, p) for p in [69, 71, 73][i - 16 : i - 15]]
        for k, (at, length, pitch) in enumerate(entries):
            if s == "Recall":
                pitch -= 5
            if s == "Start" and t != 3 and j < 4 and k > 0:
                continue
            if s == "Start" or s == "Recall":
                sound = "Dimple"
            elif invert:
                sound = ["Dimple", "Lacquer", "Dimple", "Carbon"][t - 1]
            elif s in ["B", "B2"]:
                sound = ["Lacquer", "Kelp", "Kelp", "Lacquer"][t - 1]
            else:
                sound = patch
            gate = [0.81, 0.59, 0.97, 0.72][t - 1]
            if sound == "Kelp":
                gate = 0.97
            if invert and t != 3:
                pitch -= 12 if pitch >= 67 and s == "A2" else 0
            if (final or lap == 2) and length >= 1 and pitch >= 67:
                sing(at, length * 0.68, pitch - 12, 0.44, "Lacquer", pan=-0.24)
            if lap >= 2 and k == len(entries) - 1 and j in [1, 3, 5] and length >= 1:
                sing(at, 0.22, pitch, 0.9, sound)
                at += 0.25
                length -= 0.25
                opts = dict(glide_from=pitch - 2, glide_seconds=0.058)
            elif length >= 1.5 and j % 2 and k:
                opts = dict(glide_from=pitch - 1, glide_seconds=0.046)
            else:
                opts = {}
            strength = (1 if not k else 0.87) * (0.86 if j == 7 else 1)
            sing(at, length * gate, pitch, strength, sound, **opts)


def feature(t, i, n, m, scale, sing):
    """Four improvisation contours, with rests at the ends of clauses."""
    j = i % 8
    lap = i // 8
    if t == 1:
        # Alternating three-note pickup and widening leap.
        rhythm = [[0.5, 1, 1.5, 2.5], [0, 0.75, 1.5, 2, 3.5], [0, 1.5, 2, 2.5, 3], [0.5, 1, 1.5]][
            j % 4
        ]
        line = [[0, 1, 2, 4], [3, 1, 2, 0, -1], [0, 2, 1, 3, 4], [3, 2, 0]][j % 4]
    elif t == 3:
        # Four increasingly close crossings of the barline.
        rhythm = [[0, 1.5], [0.5, 1, 2], [0, 0.5, 1, 1.5, 2], [0, 1 / 3, 2 / 3, 1, 1.5, 2, 2.5]][
            lap
        ]
        line = [[1, 0], [0, 1, 3], [4, 3, 1, 2, 0], [0, 1, 2, 3, 2, 1, 0]][lap]
    else:
        # The five-eighth grouping runs through the bar.
        rhythm = [
            0.5 * k
            for k in range(8)
            if (i * 8 + k) % 5 in [[0, 2], [0, 2, 3], [0, 1, 2, 3, 4]][lap]
        ]
        line = [(q if q < 4 else 7 - q) for k in rhythm for q in [int(i * 8 + k * 2) % 8]]
    if j in [3, 7]:
        rhythm = [r for r in rhythm if r < (2 if j == 3 else 1.5)]
    home = min(
        range(len(scale)),
        key=lambda k: abs(scale[k] - (62 + lap * 2 + [0, 2, 5, 1, 4, 7, 5, -1][j])),
    )
    for q, at in enumerate(rhythm):
        delta = line[q] * (-1 if (j in [2, 5, 6] and t != 1) else 1)
        note = scale[min(len(scale) - 1, max(0, home + delta))]
        gap = (rhythm[q + 1] if q + 1 < len(rhythm) else m) - at
        opts = {}
        if gap >= 1 and q:
            opts = dict(glide_from=note - 2, glide_seconds=0.075)
        sing(
            at,
            gap * (0.55 if t == 4 else 0.91),
            note,
            0.8 + 0.05 * lap if q else 1,
            ["Lacquer", "Carbon", "Dimple", "Carbon"][t - 1],
            **opts,
        )


if __name__ == "__main__":
    import bass
    import drums

    players = [("Pip Orra", drums.part), ("Nico Rill", bass.part), ("Lumi Vale", lead)]
    for t, title in enumerate(
        ["The Long Button", "Rabbit Brake", "A Pond in the Lift", "Both Thumbs Home"], 1
    ):
        (ROOT / f"{t:02d}.toml").write_text(
            generate(t, players, title, title.lower().replace(" ", "-"))
        )
