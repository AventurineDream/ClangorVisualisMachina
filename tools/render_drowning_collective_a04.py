#!/usr/bin/env python3
"""Render Drowning Collective A-04 (Lanterns Under Load).

Parses the album's authored track docs under ``albums/`` (shared house parsing,
timeline, mastering and archive code from ``render_nurse_log_a04``), realizes the
form, harmony, core rhythms and ABC heads into movement-local score events for
Iris Current's two piano hands (``piano`` part, ``right``/``left`` voices), Mica
Low's pitched electronic bass and Pax Lilt's drum kit, synthesizes stereo
procedural audio at 44.1 kHz without samples, masters each track to -16 LUFS
integrated (<= -1.2 dBTP true peak) into 192 kbps MP3, writes the gzip'd
offline HTML player archive, and renders a deterministic 1024x1024 JPEG cover
from the album's chosen Cover A.

The commission asks for chill-to-energetic fluctuation, wilder drums, and trap
and reggae inspiration inside Drowning Collective: reggae one-drop/skank rows
stay as written, while high-intensity sections add bounded trap hat triplets and
kick doubles that always end inside the bar. Visuals are V-03 (Nurse Log House
Visuals): the pocket family's festival painters, one scene per track doc.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import math
import random
import re
import shutil
import sys
import tempfile
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import render_nurse_log_a04 as house  # shared parsing, timeline, mastering, archive

SAMPLE_RATE = house.SAMPLE_RATE
GAP_S = house.GAP_S
_ALBUM_REL = "albums/B-02-drowning-collective/A-04-lanterns-under-load"
_ARCHIVE_REL = "src/clangor_visualis_machina/albums/drowning-collective-lanterns-under-load.html.gz"
_COVER_REL = "src/clangor_visualis_machina/artwork/drowning-collective-lanterns-under-load.jpg"
_VARIABLE = "DC4_ALBUM"

# Drum kind -> (GM midi, pan). Kinds are recovered from midi by score normalization.
_DRUMS = {
    "kick": (36, 0.0),
    "rim": (37, 0.08),
    "snare": (38, -0.05),
    "hat": (42, 0.14),
    "ride": (51, 0.18),
    "tom": (45, -0.12),
    "crash": (49, -0.1),
}
_RHYTHM_DRUM = {
    "kick": "kick",
    "rim": "rim",
    "snare": "snare",
    "hat": "hat",
    "closed hat": "hat",
    "ride": "ride",
}
_RHYTHM_SKANK = {"up", "pulse", "offbeat"}


def _full_palette(path: Path) -> tuple[str, ...]:
    """Return all six authored palette roles from a track doc's Scene card."""
    text = path.read_text(encoding="utf-8")
    line = re.search(r"\*\*Palette:\*\*(.+)", text).group(1)
    return tuple(re.findall(r"#[0-9a-fA-F]{6}", line))


def _feature(open_space: str, texture: str) -> str | None:
    """Name the featured part from a section's open-space/texture text, if any."""
    text = f"{open_space} {texture}".lower()
    if "kit feature" in text or ("drum" in text and "feature" in text):
        return "drums"
    if "bass feature" in text or "bass improvisation" in text or "bass head" in text:
        return "bass"
    if "piano feature" in text or "piano improvisation" in text:
        return "piano"
    return None


def realize_track(doc: house.TrackDoc) -> tuple[list[house.Span], list[house.Ev]]:
    """Realize one Lanterns Under Load TrackDoc into movement-local events.

    Piano heads (RH/LH) and the bass-answer head cycle through metered sections,
    thinning in quiet spans and opening into improvised lines where the form
    table names a feature. Harmony falls back to the last stated chord where a
    return section restates none. Free-time codas (Drift, Last Water) decay on
    spaced piano/bass answers. Every event stays inside the card length.
    """
    bars, spans = house.build_timeline(doc)
    events: list[house.Ev] = []
    rng = random.Random(f"dc4:{doc.number}:{doc.title}")
    _tonic, scale, _sig = house.parse_key(doc.key)

    def add(part, kind, t, dur, midi, vel, pan=0.0, voice=""):
        if t < 0 or t >= doc.card_s or dur <= 0:
            return
        end = min(t + dur, float(doc.card_s) - 0.02)
        if end <= t:
            return
        events.append(
            house.Ev(
                part,
                kind,
                round(t, 4),
                round(end - t, 4),
                float(midi),
                min(0.95, max(0.08, vel)),
                pan,
                voice,
            )
        )

    def emit_head(sec_bars, notes_by_bar, part, voice, pan, vel):
        if not notes_by_bar:
            return
        for idx, bar in enumerate(sec_bars):
            cursor = bar.start
            for midi, eighths in notes_by_bar[idx % len(notes_by_bar)]:
                dur = eighths * bar.unit
                if midi is not None:
                    add(part, "note", cursor, dur * 0.92, midi, vel, pan, voice)
                cursor += dur

    def improv(sec_bars, part, voice, lo, hi, vel, pan, density=3):
        degree = rng.randrange(len(scale))
        for bar in sec_bars:
            if bar.local % 4 == 3:
                continue
            for hit in range(density):
                degree = (degree + rng.choice((-2, -1, 1, 2, 3))) % len(scale)
                midi = house._near_midi(scale[degree], lo, hi)
                t = bar.start + (hit * bar.eighths / density) * bar.unit
                add(part, "note", t, bar.unit * 1.6, midi, vel, pan, voice)

    by_sec: dict[str, list[house.Bar]] = {}
    for bar in bars:
        by_sec.setdefault(bar.section, []).append(bar)
    rh = doc.heads[0].get("RH", []) if doc.heads else []
    lh = doc.heads[0].get("LH", []) if doc.heads else []
    bass_head = doc.heads[1].get("main", []) if len(doc.heads) > 1 else []
    last_chord = None

    for span in spans:
        s_bars = by_sec.get(span.name, [])
        marks = re.findall(r"\b(pp|mp|mf|ff|p|f)\b", span.texture)
        gain = house._DYNAMIC_GAIN.get(marks[-1], 0.72) if marks else 0.72
        feature = _feature(span.open_space, span.texture)
        quiet = span.intensity < 0.35
        if not s_bars:  # Free-time coda: spaced answers, final low tones.
            steps = max(4, int((span.end - span.start) / 2.0))
            dt = (span.end - span.start) / steps
            for k in range(steps):
                pc = scale[(k * 2) % len(scale)]
                add(
                    "piano",
                    "note",
                    span.start + k * dt,
                    dt * 1.3,
                    house._near_midi(pc, 64, 81),
                    0.36 * gain,
                    0.2,
                    "right",
                )
                if k % 2 == 0:
                    add(
                        "bass",
                        "note",
                        span.start + k * dt + dt * 0.4,
                        dt * 1.1,
                        house._near_midi(pc, 31, 45),
                        0.4 * gain,
                        0.0,
                        "answer",
                    )
            continue
        # Piano: heads, or an improvised feature line with sparse comping.
        if feature == "piano":
            improv(s_bars, "piano", "right", 62, 84, 0.55 * gain, 0.22)
            emit_head(s_bars[::2], lh, "piano", "left", -0.22, 0.34 * gain)
        elif feature == "bass":
            emit_head(s_bars[::2], rh, "piano", "right", 0.22, 0.4 * gain)
            emit_head(s_bars[::2], lh, "piano", "left", -0.22, 0.36 * gain)
        else:
            thin = 2 if quiet else 1
            emit_head(s_bars[::thin], rh, "piano", "right", 0.22, 0.56 * gain)
            emit_head(s_bars[::thin], lh, "piano", "left", -0.22, 0.5 * gain)
        # Bass: answer head, feature line, or chord-root floor.
        if feature == "bass":
            improv(s_bars, "bass", "feature", 33, 57, 0.6 * gain, 0.0, density=2)
        elif bass_head and not quiet:
            emit_head(s_bars, bass_head, "bass", "answer", 0.0, 0.58 * gain)
        # Kit + skank from the written rhythm rows; trap bursts at high intensity.
        slot_dur = s_bars[0].unit * 8.0 / doc.rhythm_step
        for bar in s_bars:
            chord = bar.primary_chord or last_chord
            if bar.primary_chord is not None:
                last_chord = bar.primary_chord
            if feature != "bass" and (quiet or not bass_head) and chord is not None:
                root = house._near_midi(chord.bass, 31, 45)
                add("bass", "note", bar.start, bar.dur * 0.8, root, 0.5 * gain, 0.0, "floor")
            slots = max(1, round(bar.eighths * doc.rhythm_step / 8.0))
            for slot in range(slots):
                t = bar.start + slot * slot_dur
                for row_name, row in doc.rhythm_rows.items():
                    if not row or row[slot % len(row)] not in "Xxo":
                        continue
                    accent = row[slot % len(row)] == "X"
                    vel = (0.68 if accent else 0.42) * gain
                    if row_name in _RHYTHM_SKANK:
                        if chord is not None:
                            for interval in (7, 12, 16):
                                midi = house._near_midi((chord.root + interval) % 12, 62, 79)
                                add(
                                    "piano",
                                    "note",
                                    t,
                                    slot_dur * 1.4,
                                    midi,
                                    0.4 * gain,
                                    0.18,
                                    "right",
                                )
                    elif row_name in _RHYTHM_DRUM:
                        kind = _RHYTHM_DRUM[row_name]
                        if row_name in ("rim", "snare") and row[slot % len(row)] == "o":
                            kind = "rim"
                        midi, pan = _DRUMS[kind]
                        add("drums", kind, t, min(0.3, slot_dur * 1.5), midi, vel, pan, kind)
            if span.intensity >= 0.65 and bar.local % 2 == 1:
                # Trap burst: hat triplets over the half-time floor, ending in-bar.
                base = bar.start + bar.dur * 0.5
                for k in range(6):
                    midi, pan = _DRUMS["hat"]
                    add(
                        "drums",
                        "hat",
                        base + k * bar.unit / 3,
                        0.05,
                        midi,
                        0.34 * gain,
                        pan,
                        "hat-triplet",
                    )
                midi, pan = _DRUMS["kick"]
                add(
                    "drums",
                    "kick",
                    bar.start + bar.dur - bar.unit / 2,
                    0.15,
                    midi,
                    0.55 * gain,
                    pan,
                    "kick-double",
                )
            if feature == "drums" and bar.local % 4 == 3:
                for k in range(4):
                    midi, pan = _DRUMS["tom"]
                    add(
                        "drums",
                        "tom",
                        bar.start + k * bar.unit,
                        0.18,
                        midi + k * 2,
                        0.5 * gain,
                        pan,
                        "tom-fill",
                    )
        if span.intensity >= 0.8:
            midi, pan = _DRUMS["crash"]
            add("drums", "crash", span.start, 1.4, midi, 0.55 * gain, pan, "crash")
    events.sort(key=lambda e: (e.time, e.part))
    return spans, events


def _hz(midi: float) -> float:
    return 440.0 * (2.0 ** ((midi - 69.0) / 12.0))


def synthesize_track(
    events: list[house.Ev], card_s: int, has_gap: bool, track_num: int
) -> np.ndarray:
    """Synthesize piano, pitched sub bass and kit into a stereo float32 buffer."""
    music_n = round(card_s * SAMPLE_RATE)
    total_n = music_n + (round(GAP_S * SAMPLE_RATE) if has_gap else 0)
    buf = np.zeros((total_n, 2), dtype=np.float32)
    rng = np.random.default_rng(20261205 + track_num * 101)

    def noise_wave(seconds, tau, gain):
        t = np.arange(int(seconds * SAMPLE_RATE), dtype=np.float32) / SAMPLE_RATE
        raw = rng.standard_normal(len(t)).astype(np.float32)
        return (np.diff(raw, prepend=np.float32(0.0)) * np.exp(-t / tau) * gain).astype(np.float32)

    t_kick = np.arange(int(0.26 * SAMPLE_RATE), dtype=np.float32) / SAMPLE_RATE
    f_kick = 44.0 + 105.0 * np.exp(-t_kick / 0.026)
    kick = (np.sin(2 * np.pi * np.cumsum(f_kick) / SAMPLE_RATE) * np.exp(-t_kick / 0.10)).astype(
        np.float32
    )
    t_rim = np.arange(int(0.08 * SAMPLE_RATE), dtype=np.float32) / SAMPLE_RATE
    rim = (
        np.sin(2 * np.pi * 840.0 * t_rim) * np.exp(-t_rim / 0.012)
        + 0.4 * np.sin(2 * np.pi * 1520.0 * t_rim) * np.exp(-t_rim / 0.008)
    ).astype(np.float32)
    t_snare = np.arange(int(0.18 * SAMPLE_RATE), dtype=np.float32) / SAMPLE_RATE
    snare = (
        0.45 * np.sin(2 * np.pi * 190.0 * t_snare) * np.exp(-t_snare / 0.035)
        + noise_wave(0.18, 0.055, 0.5)
    ).astype(np.float32)
    kit = {
        "kick": kick,
        "rim": rim,
        "snare": snare,
        "hat": noise_wave(0.09, 0.022, 0.4),
        "ride": noise_wave(1.0, 0.28, 0.26),
        "crash": noise_wave(2.0, 0.7, 0.42),
    }
    kit_gain = {"kick": 0.9, "rim": 0.55, "snare": 0.65, "hat": 0.45, "ride": 0.5, "crash": 0.6}
    tone_cache: dict[tuple[str, int, int], np.ndarray] = {}

    def tone(part: str, midi: float, seconds: float) -> np.ndarray:
        key = (part, round(midi), max(1, round(seconds * 4)))
        if key in tone_cache:
            return tone_cache[key]
        n = min(music_n, int((seconds + 1.2) * SAMPLE_RATE))
        t = np.arange(n, dtype=np.float32) / SAMPLE_RATE
        freq = _hz(midi)
        if part == "bass":  # Pitched electronic sub: fundamental, soft octave, glide-free.
            wave = (
                np.sin(2 * np.pi * freq * t)
                + 0.28 * np.sin(2 * np.pi * freq * 2 * t) * np.exp(-t / 0.5)
                + 0.10 * np.sin(2 * np.pi * freq * 3 * t) * np.exp(-t / 0.22)
            )
            env = np.minimum(1.0, t / 0.008) * np.exp(-t / max(0.35, seconds * 0.9))
            wave = (wave * env * 0.62).astype(np.float32)
        elif part == "tom":
            f = freq * (1.0 + 0.5 * np.exp(-t / 0.03))
            wave = (
                np.sin(2 * np.pi * np.cumsum(f) / SAMPLE_RATE) * np.exp(-t / 0.16) * 0.7
            ).astype(np.float32)
        else:  # Acoustic piano: inharmonic decaying partials, brighter when higher.
            wave = np.zeros(n, dtype=np.float32)
            for k in range(1, 7):
                amp = k**-1.25 * math.exp(-(k - 1) / 3.0)
                wave += (
                    amp
                    * np.sin(2 * np.pi * freq * k * (1 + 0.0004 * k * k) * t)
                    * np.exp(-t / (2.6 / k))
                )
            env = np.minimum(1.0, t / 0.004)
            wave = (wave * env * 0.34).astype(np.float32)
        tone_cache[key] = wave
        return wave

    for ev in events:
        start = round(ev.time * SAMPLE_RATE)
        if start >= music_n:
            continue
        if ev.part == "drums" and ev.kind in kit:
            mono = kit[ev.kind] * (ev.velocity * kit_gain[ev.kind])
        elif ev.part == "drums":  # tom
            mono = tone("tom", ev.midi, ev.duration) * ev.velocity
        else:
            mono = tone(ev.part, ev.midi, ev.duration) * ev.velocity
        count = min(len(mono), music_n - start)
        if count <= 0:
            continue
        left = math.sqrt((1 - ev.pan) / 2)
        right = math.sqrt((1 + ev.pan) / 2)
        buf[start : start + count, 0] += mono[:count] * left
        buf[start : start + count, 1] += mono[:count] * right
    return buf


def build_track_record(doc, spans, events, mp3_bytes, palette) -> dict[str, object]:
    """Build one track JSON object for window.DC4_ALBUM with the full palette."""
    return {
        "number": doc.number,
        "title": doc.title,
        "scene": doc.scene,
        "scene_label": doc.label,
        "key": doc.key,
        "bpm": round(doc.quarter_bpm, 2),
        "meter": doc.meter,
        "color": list(palette),
        "duration": doc.card_s,
        "sections": [
            {
                "name": s.name,
                "start": round(s.start, 4),
                "end": round(s.end, 4),
                "mode": s.mode,
                "intensity": round(s.intensity, 3),
            }
            for s in spans
        ],
        "events": [
            {
                "part": e.part,
                "kind": e.kind,
                "time": e.time,
                "duration": e.duration,
                "midi": e.midi,
                "velocity": round(e.velocity, 3),
                "pan": round(e.pan, 3),
                "voice": e.voice,
            }
            for e in events
        ],
        "audio": "data:audio/mpeg;base64," + base64.b64encode(mp3_bytes).decode("ascii"),
    }


def render_cover(path: Path) -> None:
    """Draw chosen Cover A as a deterministic 1024x1024 JPEG.

    Overhead violet starfield around a ring-shaped root dock where orange
    hook-armed toy monkeys and squared, helmeted green toy soldiers pass an
    amber lantern across a narrow landing above a dark pool. No text.
    """
    from PIL import Image, ImageDraw

    size, scale = 1024, 2
    px = size * scale
    img = Image.new("RGB", (px, px), (18, 14, 48))
    draw = ImageDraw.Draw(img)
    rng = random.Random(20261205)
    for _ in range(420):
        x, y = rng.randrange(px), rng.randrange(px)
        r = rng.choice((2, 2, 3, 4))
        color = rng.choice(((255, 240, 200), (140, 230, 255), (255, 170, 210), (190, 170, 255)))
        draw.ellipse([x - r, y - r, x + r, y + r], fill=color)
    cx = cy = px // 2
    # Dark pool in the open center.
    draw.ellipse([cx - px * 0.24, cy - px * 0.24, cx + px * 0.24, cy + px * 0.24], fill=(8, 24, 52))
    for _i in range(36):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(0.03, 0.21) * px
        x, y = cx + r * math.cos(a), cy + r * math.sin(a)
        draw.line([(x, y), (x + rng.uniform(14, 52), y)], fill=(70, 170, 220), width=4)
    # Ring-shaped root dock: layered ochre/violet arcs with root spokes.
    for radius, color, width in (
        (0.40, (112, 72, 160), 46),
        (0.375, (196, 128, 64), 34),
        (0.345, (240, 176, 92), 16),
        (0.285, (90, 60, 130), 22),
    ):
        r = radius * px
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=color, width=width)
    for i in range(16):
        a = i * 2 * math.pi / 16
        x0, y0 = cx + 0.27 * px * math.cos(a), cy + 0.27 * px * math.sin(a)
        x1, y1 = cx + 0.43 * px * math.cos(a), cy + 0.43 * px * math.sin(a)
        draw.line([(x0, y0), (x1, y1)], fill=(150, 96, 58), width=12)
    # Garland lanterns around the dock.
    garland = (
        (255, 209, 102),
        (255, 107, 157),
        (77, 216, 230),
        (179, 136, 255),
        (139, 226, 107),
        (255, 158, 87),
    )
    for i in range(24):
        a = i * 2 * math.pi / 24
        x, y = cx + 0.44 * px * math.cos(a), cy + 0.44 * px * math.sin(a)
        r = int(0.016 * px)
        draw.ellipse([x - r, y - r, x + r, y + r], fill=garland[i % len(garland)])
    # Narrow landing across the pool with the shared amber lantern.
    draw.rectangle(
        [cx - px * 0.30, cy - px * 0.035, cx + px * 0.30, cy + px * 0.035], fill=(214, 150, 80)
    )
    draw.ellipse(
        [cx - px * 0.045, cy - px * 0.045, cx + px * 0.045, cy + px * 0.045],
        fill=(255, 196, 86),
        outline=(255, 240, 190),
        width=8,
    )

    def monkey(x, y, s):
        draw.ellipse(
            [x - s * 0.42, y - s * 0.42, x + s * 0.42, y + s * 0.42],
            outline=(255, 138, 60),
            width=int(s * 0.16),
        )
        draw.ellipse(
            [x - s * 0.2, y - s * 0.82, x + s * 0.2, y - s * 0.42],
            outline=(255, 138, 60),
            width=int(s * 0.13),
        )
        for side in (-1, 1):
            draw.arc(
                [
                    x + side * s * 0.42 - s * 0.34,
                    y - s * 0.6,
                    x + side * s * 0.42 + s * 0.34,
                    y + s * 0.1,
                ],
                start=300 if side > 0 else 120,
                end=140 if side > 0 else 320,
                fill=(255, 138, 60),
                width=int(s * 0.13),
            )
        draw.arc(
            [x - s * 0.95, y + s * 0.1, x - s * 0.35, y + s * 0.75],
            start=200,
            end=520,
            fill=(255, 138, 60),
            width=int(s * 0.11),
        )

    def soldier(x, y, s):
        draw.pieslice(
            [x - s * 0.32, y - s * 0.85, x + s * 0.32, y - s * 0.2],
            start=180,
            end=360,
            fill=(88, 201, 107),
        )
        draw.rectangle(
            [x - s * 0.44, y - s * 0.55, x + s * 0.44, y - s * 0.42], fill=(88, 201, 107)
        )
        draw.rectangle(
            [x - s * 0.27, y - s * 0.42, x + s * 0.27, y + s * 0.3],
            outline=(88, 201, 107),
            width=int(s * 0.14),
        )
        draw.line(
            [(x - s * 0.16, y + s * 0.3), (x - s * 0.16, y + s * 0.62)],
            fill=(88, 201, 107),
            width=int(s * 0.13),
        )
        draw.line(
            [(x + s * 0.16, y + s * 0.3), (x + s * 0.16, y + s * 0.62)],
            fill=(88, 201, 107),
            width=int(s * 0.13),
        )
        draw.rectangle(
            [x - s * 0.48, y + s * 0.62, x + s * 0.48, y + s * 0.76], fill=(88, 201, 107)
        )

    for i in range(12):
        a = i * 2 * math.pi / 12 + 0.13
        x, y = cx + 0.36 * px * math.cos(a), cy + 0.36 * px * math.sin(a)
        (monkey if i % 2 == 0 else soldier)(x, y, px * 0.052)
    monkey(cx - px * 0.13, cy - px * 0.02, px * 0.062)
    soldier(cx + px * 0.13, cy - px * 0.02, px * 0.062)
    img = img.resize((size, size), Image.Resampling.LANCZOS)
    img.info.clear()
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path, format="JPEG", quality=92, optimize=True, subsampling=0)


def main() -> int:
    """Render Lanterns Under Load archive and cover; print a JSON receipt."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    repo = args.repo_root
    track_paths = sorted((repo / _ALBUM_REL / "tracks").glob("*.md"))
    docs = [house.load_track_doc(p) for p in track_paths]
    work = Path(tempfile.mkdtemp(prefix="dc4-render-"))
    records, starts, offset = [], [], 0
    try:
        for path, doc in zip(track_paths, docs, strict=True):
            starts.append((offset, doc.title))
            has_gap = doc.number < len(docs)
            spans, events = realize_track(doc)
            buf = synthesize_track(events, doc.card_s, has_gap, doc.number)
            mp3 = house.master_and_encode_mp3(buf, work, f"t{doc.number:02d}")
            records.append(build_track_record(doc, spans, events, mp3, _full_palette(path)))
            print(f"track {doc.number} {doc.title}: {len(events)} events", file=sys.stderr)
            offset += doc.card_s + (int(GAP_S) if has_gap else 0)
        archive = house.build_html_archive(
            band="Drowning Collective",
            title="Lanterns Under Load",
            album_id="A-04",
            duration_s=offset,
            variable=_VARIABLE,
            footer_text=(
                "Drowning Collective: Iris Current (acoustic piano), Mica Low "
                "(pitched electronic bass), Pax Lilt (drum kit). Visuals: Cedar Loom "
                "and Spore Atlas (Nurse Log House Visuals). Mastering: The Night Operator."
            ),
            records=records,
        )
        archive_path = repo / _ARCHIVE_REL
        archive_path.parent.mkdir(parents=True, exist_ok=True)
        archive_path.write_bytes(archive)
        cover_path = repo / _COVER_REL
        render_cover(cover_path)
        report = {
            "band": "Drowning Collective",
            "title": "Lanterns Under Load",
            "duration_s": offset,
            "starts": starts,
            "archive_path": _ARCHIVE_REL,
            "archive_bytes": len(archive),
            "archive_sha256": hashlib.sha256(archive).hexdigest(),
            "cover_path": _COVER_REL,
            "cover_bytes": cover_path.stat().st_size,
            "cover_sha256": hashlib.sha256(cover_path.read_bytes()).hexdigest(),
        }
        print(json.dumps({"lanterns_under_load": report}, indent=2))
        return 0
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
