#!/usr/bin/env python3
"""Deterministic performance-score generator for Velvet Acacia A-02.

Writes 01.toml / 02.toml / 03.toml beside itself. Every note is placed in
seconds ([[notes]]), matching the band rig's locked instruments. Olin Reed
opts into the respiratory player in each score; his phrases are written in
breath groups of at most two bars with a real refill gap after each group.
Run: python3 generate.py
"""

import math
import random
from pathlib import Path

HERE = Path(__file__).resolve().parent

# chord name -> (bass root midi, guitar upper voicing, theremin tone)
CHORDS = {
    "Ebmaj9": (39, [62, 65, 70], 82),
    "Cm9": (36, [60, 63, 70], 79),
    "Fm9": (41, [60, 63, 68], 80),
    "Bb13": (46, [62, 65, 68], 77),
    "Abmaj9": (44, [60, 63, 67], 79),
    "Gm7": (43, [62, 65, 70], 82),
    "Gbmaj9": (42, [61, 65, 70], 82),
    "Dbmaj9": (37, [60, 65, 68], 80),
    "Bbm9": (46, [61, 65, 68], 77),
    "Ebm9": (39, [61, 63, 70], 78),
    "Bbmaj9": (46, [62, 65, 69], 81),
    "Eb maj9": (39, [62, 65, 70], 82),
    "Gm9": (43, [62, 65, 69], 81),
    "Cm7": (36, [60, 63, 67], 79),
    "F13": (41, [61, 65, 67], 79),
    "Dm7": (38, [60, 64, 67], 81),
    "G13": (43, [61, 64, 67], 79),
    "Am7": (45, [60, 64, 67], 79),
    "Em9": (40, [62, 64, 71], 83),
    "C maj9": (36, [59, 62, 64], 79),
    "Bm7b5": (47, [62, 65, 69], 81),
    "E13": (40, [61, 64, 68], 80),
}


class Score:
    """Collect notes for one track and write its performance TOML."""

    def __init__(self, title, tempo, beats_per_bar, seed, scene, key, body, fill, extra=()):
        self.title, self.tempo, self.bpb = title, tempo, beats_per_bar
        self.seed, self.scene, self.key = seed, scene, key
        self.body, self.fill, self.extra = body, fill, list(extra)
        self.notes = []
        self.rng = random.Random(seed)

    def add(self, member, time, dur, midi, vel, voice=None):
        """Add one note, clamping velocity to the rig range."""
        vel = max(0.05, min(0.9, vel))
        self.notes.append((round(time, 6), member, round(dur, 6), int(midi), round(vel, 5), voice))

    def write(self, path, duration):
        """Write the score TOML to path."""
        out = [
            f'title = "{self.title}"',
            f"duration = {duration}",
            f"tempo = {self.tempo}",
            f"beats_per_bar = {self.bpb}",
            f"seed = {self.seed}",
            f'scene = "{self.scene}"',
            f'key = "{self.key}"',
            "",
            '[players."Olin Reed"]',
            f'body = "{self.body}"',
            f"fill = {self.fill}",
            "inhale_sound = 0.55",
            *self.extra,
            "",
        ]
        for time, member, dur, midi, vel, voice in sorted(self.notes):
            out += [
                "[[notes]]",
                f'member = "{member}"',
                f"time = {time}",
                f"duration = {dur}",
                f"midi = {midi}",
                f"velocity = {vel}",
            ]
            if voice:
                out.append(f'voice = "{voice}"')
            out.append("")
        Path(path).write_text("\n".join(out))
        return len(self.notes)


def drums(sc, t0, bar, meter, inten, variant, drop_hat=False):
    """Bram: backbeat grammar. meter 4, 12 (eighths) or 7 (eighths)."""
    rng = sc.rng
    if meter == 4:
        steps = [(i * 0.5, "hat", 42, 0.30) for i in range(8)]
        steps += [
            (0, "kick", 36, 0.62),
            (2.75, "kick", 36, 0.45),
            (1, "snare", 38, 0.66),
            (3, "snare", 38, 0.66),
            (3.5, "conga", 63, 0.30),
        ]
        if variant % 4 == 3:
            steps.append((3.75, "conga", 63, 0.38))  # timbale-ish answer
        unit = bar / 4
    elif meter == 12:
        steps = [(i, "hat", 42, 0.26) for i in range(12) if i % 3 != 2 or variant % 2]
        steps += [
            (0, "kick", 36, 0.60),
            (6, "kick", 36, 0.48),
            (3, "snare", 38, 0.60),
            (9, "snare", 38, 0.60),
            (10, "conga", 63, 0.28),
        ]
        unit = bar / 12
    else:  # 7/8 = 2+2+3
        steps = [(i, "hat", 42, 0.28) for i in range(7)]
        steps += [
            (0, "kick", 36, 0.62),
            (4, "kick", 36, 0.50),
            (2, "snare", 38, 0.62),
            (5, "snare", 38, 0.55),
            (6, "conga", 63, 0.30),
        ]
        unit = bar / 7
    for off, voice, midi, vel in steps:
        if drop_hat and voice == "hat" and off not in (0,):
            continue
        late = 0.012 if voice == "snare" else 0.0
        sc.add(
            "Bram Moss",
            t0 + off * unit + late,
            unit * 0.45,
            midi,
            vel * inten * rng.uniform(0.92, 1.05),
            voice,
        )


def bass(sc, t0, bar, meter, chord, inten, variant, pickup_to=None):
    """Write one bar of upright bass."""
    root = CHORDS[chord][0] + 12
    if meter == 4:
        pat = [(0, root, 0.9), (1.5, root + 7, 0.45), (2, root, 0.8), (3.5, root + 10, 0.4)]
        unit = bar / 4
    elif meter == 12:
        pat = [(0, root, 2.4), (3, root + 7, 1.2), (6, root, 2.4), (10, root + 10, 1.0)]
        unit = bar / 12
    else:
        pat = [(0, root, 1.6), (2, root + 7, 1.2), (4, root, 1.8), (6, root + 10, 0.8)]
        unit = bar / 7
    for off, midi, dur in pat:
        if variant % 8 == 7 and off == pat[-1][0] and pickup_to:
            midi = CHORDS[pickup_to][0] + 19  # eighth-bar pickup into return
        sc.add("Tavi Root", t0 + off * unit, dur * unit * 0.92, midi, 0.62 * inten, "pocket")


def guitar(sc, t0, bar, meter, chord, inten, variant, sparse=False):
    """Write one bar of clean guitar."""
    voicing = CHORDS[chord][1]
    if meter == 4:
        hits = [0.5, 2.5] if sparse else [0.5, 1.75, 2.5, 3.5]
        unit = bar / 4
    elif meter == 12:
        hits = [3, 9] if sparse else [1.5, 4.5, 7.5, 10.5]
        unit = bar / 12
    else:
        hits = [1, 5] if sparse else [1, 3, 5]
        unit = bar / 7
    for h in hits:
        for i, midi in enumerate(voicing):
            sc.add("Neri Coil", t0 + h * unit + i * 0.008, unit * 0.7, midi, 0.34 * inten, "comp")


def theremin(sc, t0, bar, chord, inten):
    """Write one bar of restrained theremin."""
    sc.add("Suri Halo", t0, bar * 1.7, CHORDS[chord][2], 0.20 * inten, "halo")


def olin_phrase(sc, t0, notes, unit, inten, voice="head"):
    """notes: [(offset_units, midi, dur_units)]; caller guarantees breath gap after."""
    for off, midi, dur in notes:
        sc.add("Olin Reed", t0 + off * unit, dur * unit * 0.94, midi, 0.58 * inten, voice)


def build(track):
    """Build one track score from its section table."""
    sc = Score(
        track["title"],
        track["tempo"],
        track["bpb"],
        track["seed"],
        track["scene"],
        track["key"],
        track["body"],
        track["fill"],
        track.get("extra", ()),
    )
    bar = track["bar_seconds"]
    meter = track["meter"]
    unit = bar / (4 if meter == 4 else meter)
    t = 0.0
    bar_no = 0
    for sec in track["sections"]:
        _name, bars, chords, inten, mode = sec
        for b in range(bars):
            chord = chords[b % len(chords)]
            nxt = chords[(b + 1) % len(chords)]
            variant = bar_no
            breath_bar = b % 8 in (6, 7)  # last two bars of each 8: air runs low
            if mode != "olin-solo":
                drums(sc, t, bar, meter, inten, variant, drop_hat=(mode == "sparse"))
                bass(sc, t, bar, meter, chord, inten, variant, pickup_to=nxt)
            if mode not in ("no-guitar", "olin-solo"):
                guitar(
                    sc,
                    t,
                    bar,
                    meter,
                    chord,
                    inten,
                    variant,
                    sparse=(mode == "sparse" or breath_bar),
                )
            if b % 4 == 0 and mode in ("full", "feature-guitar", "return"):
                theremin(sc, t, bar, chord, inten)
            # Olin: head in head sections, breath-group feature lines elsewhere
            if mode in ("head", "return"):
                head = track["head"][b % 8]
                olin_phrase(sc, t, head, unit, inten)
            elif mode in ("feature-olin", "olin-solo", "full"):
                if b % 2 == 0:  # two-bar breath group, then two bars of refill/answer
                    scale = track["scale"]
                    base = CHORDS[chord][0] + (12 if CHORDS[chord][0] >= 44 else 24)
                    steps = [0, 2, 3, 5, 3, 2] if meter != 7 else [0, 2, 3, 2]
                    notes = []
                    off = 0.0
                    span = 8 if meter == 4 else meter * 2
                    for i, s in enumerate(steps):
                        dur = span / len(steps) * (0.95 if i == len(steps) - 1 else 0.8)
                        notes.append((off, base + scale[s % len(scale)], dur * 0.82))
                        off += span / len(steps)
                    olin_phrase(sc, t, notes, unit, inten * 0.95, "feature")
                elif mode == "full" and b % 4 == 3:
                    # guitar answers in Olin's refill gap
                    for i, midi in enumerate(CHORDS[chord][1]):
                        sc.add(
                            "Neri Coil",
                            t + i * unit * 0.5,
                            unit * 0.8,
                            midi + 12,
                            0.36 * inten,
                            "answer",
                        )
            elif mode == "feature-guitar" and b % 2 == 1:
                # Olin answers guitar, short breath
                base = CHORDS[chord][0] + (12 if CHORDS[chord][0] >= 44 else 24)
                olin_phrase(
                    sc, t, [(0, base + 7, 1.5), (2, base + 3, 1.5)], unit, inten * 0.8, "answer"
                )
            t += bar
            bar_no += 1
    # release: final chord ring
    last = track["sections"][-1][2][-1]
    for midi in CHORDS[last][1]:
        sc.add("Neri Coil", t, 3.6, midi, 0.30, "release")
    sc.add("Tavi Root", t, 3.8, CHORDS[last][0] + 12, 0.5, "release")
    sc.add("Suri Halo", t, 3.9, CHORDS[last][2], 0.18, "release")
    duration = math.ceil(t + 4)
    n = sc.write(HERE / track["file"], duration)
    print(track["file"], track["title"], f"{duration}s", n, "notes")
    return duration


# Heads: 8 bars, [(offset, midi, dur)] in section units (quarters / eighths)
HEAD1 = [  # Eb major, quarters
    [(0, 63, 1.5), (2, 67, 1), (3, 65, 0.9)],
    [(0, 63, 2), (3, 60, 0.9)],
    [(0, 62, 1), (1, 65, 1), (2, 68, 1.8)],
    [(0, 67, 2.5)],
    [(0, 63, 1.5), (2, 70, 1), (3, 67, 0.9)],
    [(0, 65, 1), (1, 63, 1), (2, 60, 1.8)],
    [(0, 62, 1), (1, 65, 1), (2, 63, 1.8)],
    [(0, 63, 3.2)],
]
HEAD2 = [  # Bb major, eighths (12/8)
    [(0, 62, 3), (4, 65, 2), (7, 63, 2), (10, 62, 1.8)],
    [(0, 58, 5), (6, 62, 3), (10, 60, 1.8)],
    [(0, 65, 3), (4, 69, 2), (7, 67, 2), (10, 65, 1.8)],
    [(0, 63, 8)],
    [(0, 62, 3), (4, 70, 2), (7, 69, 2), (10, 67, 1.8)],
    [(0, 65, 3), (4, 63, 2), (7, 62, 2), (10, 60, 1.8)],
    [(0, 62, 3), (4, 65, 2), (7, 63, 2), (10, 65, 1.8)],
    [(0, 62, 9)],
]
HEAD3 = [  # G dorian, eighths (7/8)
    [(0, 62, 2), (2, 65, 2), (4, 63, 2.6)],
    [(0, 62, 3), (4, 58, 2.6)],
    [(0, 60, 2), (2, 63, 2), (4, 67, 2.6)],
    [(0, 65, 5.5)],
    [(0, 62, 2), (2, 70, 2), (4, 67, 2.6)],
    [(0, 65, 2), (2, 63, 2), (4, 62, 2.6)],
    [(0, 60, 2), (2, 63, 2), (4, 65, 2.6)],
    [(0, 62, 6)],
]

A1 = ["Ebmaj9", "Cm9", "Fm9", "Bb13", "Abmaj9", "Gm7", "Cm9", "Bb13"]
B1 = ["Gbmaj9", "Dbmaj9", "Bbm9", "Ebm9", "Gbmaj9", "Dbmaj9", "Cm9", "Bb13"]
A2 = ["Bbmaj9", "Gm9", "Cm7", "F13", "Ebmaj9", "Dm7", "Gm9", "F13"]
B2 = ["Ebmaj9", "Cm9", "Bbmaj9", "Gm9", "Cm7", "F13", "Bbmaj9", "F13"]
A3 = ["Gm9", "Cm9", "Dm7", "G13", "Am7", "Dm7", "Gm9", "G13"]
B3 = ["Em9", "Am7", "Dm7", "G13", "Cm9", "F13", "Bbmaj9", "G13"]

TRACKS = [
    dict(
        file="01.toml",
        title="Breath Before the Gate",
        tempo=88,
        bpb=4,
        seed=5021,
        scene="breath-before-the-gate",
        key="Eb major",
        body="tidal",
        fill=0.85,
        meter=4,
        bar_seconds=240 / 88,
        head=HEAD1,
        scale=[0, 3, 5, 7, 10, 12],
        sections=[
            ("Intro", 8, A1, 0.55, "sparse"),
            ("A1", 16, A1, 0.8, "head"),
            ("B1", 16, B1, 0.85, "full"),
            ("A2", 16, A1, 0.9, "head"),
            ("Feature", 32, A1, 0.85, "feature-olin"),
            ("Bridge", 16, B1, 0.7, "sparse"),
            ("Return", 16, A1, 1.0, "return"),
            ("Coda", 16, A1, 0.6, "sparse"),
            ("Last breath", 8, A1, 0.5, "olin-solo"),
        ],
    ),
    dict(
        file="02.toml",
        title="Low Water, Full Lungs",
        tempo=72,
        bpb=4,
        seed=5022,
        scene="low-water-full-lungs",
        key="Bb major",
        body="deep-diver",
        fill=0.95,
        meter=12,
        bar_seconds=60 / 72 * 4,
        head=HEAD2,
        scale=[0, 4, 7, 9, 12, 14],
        sections=[
            ("Intro", 8, A2, 0.5, "sparse"),
            ("A1", 16, A2, 0.78, "head"),
            ("B1", 16, B2, 0.82, "full"),
            ("A2", 16, A2, 0.88, "head"),
            ("Feature", 24, A2, 0.8, "feature-guitar"),
            ("Bridge", 16, B2, 0.68, "sparse"),
            ("Return", 16, A2, 0.98, "return"),
            ("Coda", 12, A2, 0.58, "sparse"),
        ],
    ),
    dict(
        file="03.toml",
        title="Switchback Air",
        tempo=196,
        bpb=7,
        seed=5023,
        scene="switchback-air",
        key="G dorian",
        body="thin-air",
        fill=0.55,
        extra=["smoke = [[0, 0.0], [400, 0.45], [800, 0.8]]"],
        meter=7,
        bar_seconds=60 / 196 * 7,
        head=HEAD3,
        scale=[0, 3, 5, 7, 9, 12],
        sections=[
            ("Intro", 14, A3, 0.6, "sparse"),
            ("A1", 28, A3, 0.85, "head"),
            ("B1", 28, B3, 0.9, "full"),
            ("A2", 28, A3, 0.92, "head"),
            ("Feature", 42, A3, 0.88, "feature-olin"),
            ("Bridge", 14, B3, 0.72, "sparse"),
            ("Return", 28, A3, 1.0, "return"),
            ("Coda", 14, A3, 0.62, "sparse"),
        ],
    ),
]

if __name__ == "__main__":
    total = sum(build(t) for t in TRACKS)
    print("total", total, "seconds =", f"{total // 60}:{total % 60:02d}")
