"""Render an album directory of performance scores and audit the results."""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from dataclasses import asdict
from pathlib import Path

import numpy as np

from ..viz.score import normalize_track
from .instruments import RATE
from .mix import decoded_audio, master, mix
from .rig import BandRig
from .score import PerformanceScore


def score_payload(score: PerformanceScore) -> dict:
    """Export the normalized JSON-safe score consumed by the native stage."""
    events = []
    for note in score.notes:
        keys = note.line.steps if note.line else ()
        contacts = (
            tuple(
                (
                    note.onset + at,
                    note.line.velocities[j] if note.line.velocities else note.velocity,
                )
                for j, (at, _) in enumerate(keys)
            )
            if keys
            else note.contacts
        )
        for i, (at, velocity) in enumerate(contacts):
            end = contacts[i + 1][0] if i + 1 < len(contacts) else note.onset + note.gate
            events.append(
                {
                    "part": "drums" if note.instrument == "drums" else note.member,
                    "voice": note.voice or note.member,
                    "kind": note.instrument,
                    "time": at,
                    "duration": note.gate if len(contacts) == 1 else min(note.gate, end - at),
                    "midi": keys[i][1] if keys else note.sounding_midi,
                    "velocity": velocity,
                    "pan": note.pan,
                }
            )
    track = {"events": events, "bpm": score.tempo, "duration": score.duration}
    if score.key:
        track["key"] = score.key
    payload = {**normalize_track("studio", track), "title": score.title, "scene": score.scene}
    if score.pedals:
        # A key release and the end of audible sustain are different events.
        payload["pedals"] = score.pedals
    return payload


def _audit_audio(audio: np.ndarray, member_rms: dict[str, float]) -> float:
    """Measure the longest quiet gap using non-overlapping 100 ms RMS windows."""
    window = RATE // 10
    blocks = audio[: len(audio) // window * window].reshape(-1, window, 2)
    quiet = np.flatnonzero(np.sqrt(np.mean(blocks**2, axis=(1, 2))) < 0.0005)
    if any(value < 0.0005 for value in member_rms.values()):
        missing = ", ".join(member for member, value in member_rms.items() if value < 0.0005)
        raise ValueError(f"inaudible members: {missing}")
    runs = np.split(quiet, np.flatnonzero(np.diff(quiet) != 1) + 1)
    return max(map(len, runs)) * 0.1


def _intro(score: PerformanceScore) -> tuple:
    """Describe the opening by instrument, pitch, gate, and performed timing."""
    first = min(note.onset for note in score.notes)
    return tuple(
        sorted(
            (
                note.instrument,
                round(note.onset - first, 2),
                round(note.sounding_midi, 1),
                round(note.gate, 2),
                note.articulation,
                note.openness if note.openness is not None else -1,
                note.pedal_pressure if note.pedal_pressure is not None else -1,
                note.stroke_rate or 0,
                note.line.steps if note.line else (),
            )
            for note in score.notes
            if note.onset < first + 4
        )
    )


def render_album(album: Path, output: Path, rig: BandRig | None = None) -> list[dict]:
    """Render sorted performance/*.toml to a new directory after all tracks pass QA."""
    paths = sorted((album / "performance").glob("*.toml"))
    if not paths:
        raise ValueError(f"{album}: expected at least one performance/*.toml score")
    scores = [(path.stem, PerformanceScore.load(path, rig)) for path in paths]
    intros = [_intro(score) for _, score in scores]
    if len(set(intros)) != len(intros):
        raise ValueError("two tracks share the same opening performance")
    if output.exists():
        raise FileExistsError(f"render output already exists: {output}")

    report = []
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".studio-", dir=output.parent) as temporary:
        staging = Path(temporary) / "render"
        staging.mkdir()
        for stem, score in scores:
            try:
                audio, member_rms = mix(score)
                mp3, loudness, gain = master(audio)
                # Use the net loudness gain for stem estimates and actual encoded samples
                # for the gap check, which also accounts for the limiter and codec.
                member_rms = {member: rms * gain for member, rms in member_rms.items()}
                gap = _audit_audio(decoded_audio(mp3), member_rms)
                if gap > 4.0:
                    raise ValueError(f"{gap:.1f} seconds of continuous silence")
            except ValueError as error:
                raise ValueError(f"{stem}: {error}") from error
            (staging / f"{stem}.mp3").write_bytes(mp3)
            (staging / f"{stem}.score.json").write_text(
                json.dumps(score_payload(score), sort_keys=True) + "\n", encoding="utf-8"
            )
            report.append(
                {"track": stem, **asdict(loudness), "member_rms": member_rms, "quiet_gap_s": gap}
            )
        (staging / "audio-qa.json").write_text(
            json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
        staging.rename(output)
    return report


def command(argv: list[str]) -> int:
    """Run the Studio render command and print the measured audio audit."""
    parser = argparse.ArgumentParser(prog="cvm render", description=render_album.__doc__)
    parser.add_argument("album", type=Path)
    parser.add_argument("--output", type=Path, help="output directory, default: ALBUM/rendered")
    parser.add_argument("--rig", type=Path, help="apply a locked band rig to all scores")
    args = parser.parse_args(argv)
    try:
        rig = BandRig.load(args.rig) if args.rig else None
        report = render_album(args.album, args.output or args.album / "rendered", rig)
    except (OSError, ValueError) as error:
        print(f"cvm render: {error}", file=sys.stderr)
        return 2
    for track in report:
        print(f"{track['track']}: {track['lufs']:.2f} LUFS, {track['true_peak']:.2f} dBTP")
    return 0
