"""The Spare Keys. All event offsets and lengths in quarter notes."""

import json
import re
from math import ceil
from pathlib import Path

ROOT = Path(__file__).parent
titles = [
    "Ticket Stub",
    "Running Upstairs",
    "One Umbrella",
    "Wrong Platform",
    "Spare Change",
    "Everybody Gets a Key",
]
plans = [
    (
        128,
        4,
        "G",
        "Start8 A32 B24 C16 A2:24 Open32 B2:24 A3:24 End16",
        "G D Em7 C G Am7 D G",
        "C G D Em7 C Am7 D D",
        "Em7 Bm7 C G Am7 Em7 C D",
    ),
    (
        152,
        4,
        "Dm",
        "A32 C24 B32 Open48 A2:32 B2:32 A3:24 End16",
        "Dm7 Bb F C Dm7 Gm7 A7 Dm7",
        "F C Bb F Gm7 Dm7 A7 A7",
        "Bb C Dm7 Dm7 Gm7 Bb A7 A7",
    ),
    (
        96,
        3,
        "F",
        "Start16 A24 B24 A2:24 C16 Open32 B2:24 A3:24 End8",
        "Fmaj7 C Dm7 Am7 Bb F Gm7 C",
        "Dm7 Gm7 C F Bb Gm7 C C",
        "Bb Am7 Gm7 F Dm7 Bb Gm7 C",
    ),
    (
        112,
        4,
        "Am",
        "Start8 B24 A24 Open32 C16 A2:24 B2:16 A3:24 End8",
        "Am7 G F E7 Am7 Dm7 E7 Am7",
        "C G Am7 Em7 F C Dm7 E7",
        "Dm7 Am7 G C F Dm7 E7 E7",
    ),
    (
        144,
        3,
        "D",
        "Start16 A40 B32 C32 Open48 A2:40 B2:40 A3:40 End16",
        "D G A D Bm7 G A D",
        "G D Em7 A G Bm7 Em7 A",
        "Bm7 F#m7 G D Em7 G A A",
    ),
    (
        136,
        4,
        "C",
        "Start8 A32 B24 A2:32 C24 Open32 B2:24 A3:24 End16",
        "C G Am7 F C Dm7 G C",
        "Am7 F C G Am7 Em7 F G",
        "F C G Am7 Dm7 F G G",
    ),
]
orders = [
    "Iris Vera Olin Rook Mira Calder",
    "Rook Calder Vera Mira Iris Olin",
    "Mira Olin Iris Vera Calder Rook",
    "Calder Rook Mira Iris Vera Olin",
    "Olin Vera Calder Mira Rook Iris",
    "Vera Iris Rook Olin Calder Mira",
]


def chart(track):
    """Yield the section names and chord for each bar of the selected track."""
    form, a, b, c = plans[track - 1][3:]
    for tag in form.split():
        section, num = re.fullmatch(r"(\w+?):?(\d+)", tag).groups()
        changes = (b if section.startswith("B") else c if section in ("C", "Open") else a).split()
        chords = changes * (int(num) // 8)
        if section == "End":
            chords[-1] = a.split()[0]
        yield section, chords


heads = [
    (
        "B3 d3 g2 | f2 e d3 z2 | B3 d3 e2 | c2 B A G2 z2 |"
        " B3 d3 g2 | a2 g e3 c2 | d A A2 F2 A2 | G4 z4",
        "e4 g2 e2 | d2 B A G4 | A3 B d2 f2 | e4 B2 z2 |"
        " c2 e2 g2 a2 | g e3 c2 A2 | d4 A2 F2 | A6 z2",
    ),
    (
        "d d z A z2 c2 | B2 A F3 z2 | c c z A z2 G2 | E2 G c3 z2 |"
        " d d z A z2 f2 | g2 f d3 B2 | ^c2 A2 e2 ^c2 | d4 z4",
        "A2 c2 f4 | e d c2 G4 | F3 G B2 d2 | c4 A2 z2 |"
        " B A G2 d4 | f2 e d A4 | e2 ^c2 A B ^c2 | A6 z2",
    ),
    (
        "A c3 A2 | G2 E2 C2 | D F3 A2 | E4 z2 | F B3 d2 | c2 A2 F2 | G A B2 G2 | E4 z2",
        "d4 c2 | B2 G A B2 | c4 B2 | A2 G F A2 | d c B2 F2 | G2 B2 d2 | e2 d2 G2 | c4 z2",
    ),
    (
        "A5/2 c5/2 e3 | d2 B G2 z3 | A5/2 c5/2 f3 | e2 B ^G2 z3 |"
        " A5/2 c5/2 e3 | f2 e d2 A3 | B2 ^G2 E2 ^G2 | A5 z3",
        "G c2 e3 d2 | B d2 G3 z2 | A c2 e3 g2 | e d2 B3 z2 |"
        " c2 A2 F4 | E G2 c3 B2 | A2 F2 D2 F2 | ^G5 z3",
    ),
    (
        "F4 A2 | B2 G4 | A4 c2 | d2 A4 | B4 d2 | g2 d4 | e2 c2 A2 | d4 z2",
        "d B2 G2 A | F A2 d2 z | e G2 B2 d | c A2 E2 z | G A B d3 | B A F B3 | G2 B2 d2 | c4 z2",
    ),
    (
        "z2 E G c2 G2 | z2 D G B2 G2 | z2 E A c2 e2 | d c3 A2 z2 |"
        " z2 E G c2 G2 | z2 F A d2 c2 | B2 G A B2 D2 | C4 z4",
        "c3 e3 a2 | g2 f e3 c2 | G3 c3 e2 | d4 B2 z2 |"
        " A c e2 c2 A2 | G B e2 B2 G2 | A3 c3 f2 | d6 z2",
    ),
]


def melody(track, theme):
    """Decode a written theme into eight bars of timed notes."""
    for measure in heads[track - 1][theme].split("|"):
        events = []
        beat = 0
        for accidental, n, k, half in re.findall(r"([\^]?)([a-gA-Gz])(\d*)(/2)?", measure):
            length = int(k or 1) / (4 if half else 2)
            if n != "z":
                degree = n.upper()
                sharps = ["F", "", "", "", "FC", ""][track - 1]
                midi = (
                    60
                    + dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)[degree]
                    + 12 * n.islower()
                    + (degree in sharps or accidental == "^")
                    - (track in (2, 3) and degree == "B")
                )
                events.append((beat, length, midi))
            beat += length
            # Count rests in the written length as well.
        assert beat == plans[track - 1][1], measure
        yield events


def generate(track, players, title, scene="", limit=None):
    """Realize six players and their shared head as a Studio score."""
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
        shift = {"A": 0, "A2": 1, "A3": 4, "B": 2, "B2": 3}.get(section)
        lead = [] if shift is None else list(melody(track, int(section.startswith("B"))))[i % 8]
        speaker = orders[track - 1].split()[((shift or 0) + i // 4) % 6]
        for member, player in players:

            def hit(
                offset,
                duration,
                midi,
                velocity,
                *,
                member=member,
                lead=lead,
                section=section,
                bar=bar,
                **kwargs,
            ):
                if member == "Vera Rosin" and (lead or section == "Open"):
                    velocity = max(0.21, velocity * 0.62)
                if member == "Rook Halliday" and (lead or section == "Open"):
                    velocity = min(0.70, velocity * 1.29)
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
                lead if member.split()[0] == speaker else [],
            )
    key = key[0] + (" minor" if key.endswith("m") else " major")
    info = dict(
        title=title,
        key=key,
        tempo=bpm,
        beats_per_bar=meter,
        duration=duration,
        seed=7700 + track,
        scene=scene,
    )

    def table(data):
        return "".join(f"{k} = {json.dumps(v)}\n" for k, v in data.items())

    return table(info) + "".join("\n[[notes]]\n" + table(note) for note in notes)


if __name__ == "__main__":
    import calder
    import iris
    import mira
    import olin
    import rook
    import vera

    players = [
        (name, module.part)
        for name, module in zip(
            [
                "Iris Current",
                "Vera Rosin",
                "Mira Fern",
                "Calder Mallet",
                "Olin Reed",
                "Rook Halliday",
            ],
            [iris, vera, mira, calder, olin, rook],
            strict=False,
        )
    ]
    target = ROOT
    for track, title in enumerate(titles, 1):
        score = generate(track, players, title, title.lower().replace(" ", "-"))
        print(title, score.count("[[notes]]"))
        (target / f"{track:02}.toml").write_text(score)
