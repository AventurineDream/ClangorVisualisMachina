"""Render the V1 trailer: both masters, captions, the read sheet and a QA report.

Every picture is the real player, driven through a pseudo-terminal on a
virtual clock (`capture.py`); every sound is the albums themselves and the
player's own play-along synth. Counts come from the live catalog on the day of
the render, and the edit, the read and the end card come from `trailer.toml`.
Captures are cached by their spec and the player's source, so a re-render
after a config change only captures what changed.

Usage::

    uv run python tools/trailer/render.py                # both formats, placeholder read
    uv run python tools/trailer/render.py --takes DIR    # Aven's takes, one <line id>.wav each
    uv run python tools/trailer/render.py --format vertical

Nothing is uploaded or published: the masters are written under ``--out``.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

import audio
import overlay
import picture
from plan import (
    CONFIG,
    ROOT,
    Plan,
    Shot,
    build,
    live_catalog,
    load_config,
    read_head,
    shot_span,
    span,
)

HERE = Path(__file__).resolve().parent
FORMATS = ("landscape", "vertical")
PREROLL_S = 4.2  # past the player's four-second title card
STEM = "cvm-trailer-v1"


def _fingerprint() -> str:
    """Hash the player and capture sources, so a code change recaptures."""
    digest = hashlib.sha256()
    package = ROOT / "src" / "clangor_visualis_machina"
    for path in [*sorted(package.rglob("*.py")), HERE / "capture.py", HERE / "vt.py"]:
        digest.update(path.read_bytes())
    return digest.hexdigest()[:16]


def ui_state(root: Path = ROOT) -> str:
    """Digest what the library and the wizard paint besides the player's code.

    The library lists the published catalog and marks installed albums, and the
    wizard reads the band and visual group docs, so a change to any of them
    recaptures those shots while the scenes stay cached.

    Args:
        root: Repository root.

    Returns:
        A short hex digest.
    """
    from clangor_visualis_machina import releases

    digest = hashlib.sha256()
    catalog = releases.load_catalog()
    installed = releases.installed_catalog(releases.data_root())
    for name in sorted(catalog):
        digest.update(f"{name}\0{catalog[name]!r}\0{name in installed}\n".encode())
    for path in sorted([*root.glob("bands/*.md"), *root.glob("visual-groups/*.md")]):
        digest.update(path.name.encode() + b"\0" + path.read_bytes())
    return digest.hexdigest()[:16]


def capture_spec(
    plan: Plan, shot: Shot, geometry: dict[str, Any], state: str = ""
) -> tuple[dict[str, Any], float]:
    """Describe the capture one shot needs in one format.

    A synced shot captures its own track from just before the earliest
    media position its read-head reaches, long enough for the furthest.
    Captures record at the trailer's frame rate.

    Args:
        plan: The edit.
        shot: The shot.
        geometry: ``cols``, ``rows`` and ``cell`` for the format.
        state: `ui_state`, kept in library and wizard specs so their cache
            follows the catalog and the docs.

    Returns:
        The capture spec (without ``out``) and the trailer second of its first frame.
    """
    fps = int(plan.config["trailer"]["fps"])
    start, end = shot_span(plan, shot)
    base = {"cols": geometry["cols"], "rows": geometry["rows"], "cell": list(geometry["cell"])}
    base.update(theme=shot.theme, fps=fps)
    if not shot.synced:
        spec = dict(base, kind=shot.kind, preroll=0.5, duration=round(end - start + 0.2, 3))
        spec["keys"] = [list(key) for key in shot.keys]
        spec["state"] = state
        if shot.kind == "commission":
            spec["root"] = str(ROOT)
        return spec, start
    segment = plan.segment(shot.segment)
    media = read_head(segment, np.arange(start, end, 1 / (4 * fps)))
    media0 = round(float(media.min()) - 0.1, 4)
    lead = float(read_head(segment, np.array([shot.start]))[0]) - media0
    keys: list[list[Any]] = [] if shot.kind == "player" else [[-4.1, "f"]]
    keys += [[round(key[0] + lead, 4), *key[1:]] for key in shot.keys]
    spec = dict(base, kind="play", album=segment.album, track=segment.track, media=media0)
    spec.update(preroll=PREROLL_S, duration=round(float(media.max()) - media0 + 0.2, 3), keys=keys)
    return spec, shot.start - lead


def run_captures(
    specs: list[dict[str, Any]], work: Path, jobs: int, fingerprint: str
) -> list[tuple[Path, dict[str, Any]]]:
    """Capture every spec not already cached, `jobs` at a time.

    Returns:
        ``(video, sidecar)`` for each spec, in order.
    """
    folder = work / "captures"
    folder.mkdir(parents=True, exist_ok=True)

    def one(spec: dict[str, Any]) -> tuple[Path, dict[str, Any]]:
        key = hashlib.sha256((json.dumps(spec, sort_keys=True) + fingerprint).encode()).hexdigest()[
            :20
        ]
        video = folder / f"{key}.mkv"
        sidecar = video.with_suffix(".meta.json")
        if not (video.exists() and sidecar.exists()):
            spec_path = folder / f"{key}.spec.json"
            spec_path.write_text(json.dumps(dict(spec, out=str(video))), encoding="utf-8")
            done = subprocess.run(
                [sys.executable, str(HERE / "capture.py"), str(spec_path)],
                capture_output=True,
                text=True,
                timeout=1800,
            )
            if done.returncode != 0:
                raise RuntimeError(f"capture {spec_path.name} failed:\n{done.stderr[-2000:]}")
            if "no font glyph" in done.stderr:
                print(done.stderr.strip(), file=sys.stderr)
            print(f"  captured {spec['kind']:10s} {video.name}", flush=True)
        return video, json.loads(sidecar.read_text(encoding="utf-8"))

    with ThreadPoolExecutor(max_workers=jobs) as pool:
        return list(pool.map(one, specs))


def mix(
    plan: Plan,
    players: list[tuple[Shot, float, dict[str, Any]]],
    takes: Path | None,
    work: Path,
    out: Path,
) -> dict[str, Any]:
    """Mix and master the sound and write it beside the masters.

    Args:
        plan: The edit.
        players: Play-along shots with their capture's first-frame trailer
            second and sidecar.
        takes: Folder of Aven's takes, or None.
        work: Scratch folder.
        out: Output folder.

    Returns:
        Report entries: loudness, peaks, per-segment levels and line sources.
    """
    from clangor_visualis_machina.native import extract_album

    trailer = plan.config["trailer"]
    rate = int(trailer["rate"])
    total = round(float(trailer["duration"]) * rate)
    music = np.zeros((total, 2), np.float32)
    for segment in plan.segments:
        data = extract_album(segment.album).tracks[segment.track - 1]
        first, sound = audio.segment_audio(plan, segment, data.audio, data.offset_s, rate)
        sound = sound[: total - first]
        music[first : first + len(sound)] += sound
    for shot, origin, meta in players:
        _, end = shot_span(plan, shot)
        notes = audio.render_playalong(meta["playalong"], end - origin, rate)
        segment = plan.segment(shot.segment)
        level = audio.loudness(notes[np.abs(notes).max(axis=1) > 1e-4], rate)
        target = trailer["segment_loudness"] - audio.PLAYALONG_BELOW_DB
        if np.isfinite(level):
            notes *= 10 ** ((target - level) / 20)
        fade = np.clip((end - (origin + np.arange(len(notes)) / rate)) / 0.05, 0, 1)
        notes *= fade[:, None].astype(np.float32)
        first = round(origin * rate)
        music[first : first + len(notes)] += notes[: total - first]
        print(f"  play-along: {len(meta['playalong'])} events on {segment.id}", flush=True)
    voice, sources = audio.voice_track(plan, rate, takes)
    ducked = music * audio.duck(voice, rate, float(trailer["duck_db"]))[:, None]
    final = audio.master(
        ducked + voice[:, None], rate, trailer["loudness"], trailer["true_peak"], work
    )
    bed = audio.master(music, rate, trailer["loudness"], trailer["true_peak"], work)
    audio.write_wav(out / f"{STEM}-mix.wav", final, rate)
    audio.write_wav(out / f"{STEM}-music-bed.wav", bed, rate)
    audio.write_wav(out / f"{STEM}-read.wav", voice, rate)
    windows = [(segment.id, *span(plan, segment)) for segment in plan.segments]
    return {
        "mix": audio.measure(out / f"{STEM}-mix.wav"),
        "segments_in_mix": audio.windows(final, rate, windows),
        "segments_music_only": audio.windows(music, rate, windows),
        "lines": sources,
    }


_FEATURES = {
    "player": "player: theme flips, then play-along",
    "library": "the library",
    "commission": "the Commission wizard",
    "endcard": "end card",
}


def on_screen(plan: Plan, at: float) -> str:
    """Describe what the picture shows at trailer second `at`."""
    shot = next(shot for shot in plan.shots if shot.start <= at < shot.end)
    if shot.kind != "scene":
        return _FEATURES[shot.kind]
    stamp = next(
        (text for text in plan.texts if text.kind == "stamp" and text.start - 0.2 <= at < text.end),
        None,
    )
    return f"{stamp.lines[0]} — {stamp.lines[1]}" if stamp else shot.segment


def read_sheet(plan: Plan, sources: dict[str, str]) -> str:
    """Return the timed read as Markdown, for recording against the cut."""
    rows = [
        "# ClangorVisualisMachina V1 trailer — read",
        "",
        f"Counts read live from the catalog: {plan.counts.bands} bands, {plan.counts.albums} "
        f"albums, {plan.counts.tracks} tracks, {plan.counts.visual_groups} visual groups, "
        f"{plan.counts.themes} themes.",
        "",
        "Record each line as its own file named `<id>.wav` (any rate; leading and trailing",
        "silence is trimmed) and render with `--takes <folder>`. Each take starts at its",
        "start time; takes are never stretched, so a take longer than its slot is reported.",
        "Lines without a take keep the placeholder read.",
        "",
        "| # | id | start | slot | line | on screen | note |",
        "|---|---|---|---|---|---|---|",
    ]
    for number, line in enumerate(plan.lines, start=1):
        seen = on_screen(plan, line.start)
        minutes, seconds = divmod(line.start, 60)
        rows.append(
            f"| {number} | `{line.id}` | {int(minutes)}:{seconds:05.2f} | {line.target:.1f} s | "
            f"{line.spoken} | {seen} | {line.flag or 'as briefed'}"
            f"{' (placeholder)' if sources.get(line.id) == 'placeholder' else ''} |"
        )
    return "\n".join(rows) + "\n"


def contact_sheet(video: Path, out: Path, portrait: bool) -> None:
    """Tile one frame every two seconds of a master into a PNG."""
    tile, scale = ("10x3", "192:-1") if portrait else ("6x5", "320:-1")
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-i",
            str(video),
            "-vf",
            f"fps=0.5,scale={scale},tile={tile}",
            "-frames:v",
            "1",
            str(out),
        ],
        check=True,
    )


def main(argv: list[str] | None = None) -> int:
    """Render the trailer; return a shell status."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--format", choices=(*FORMATS, "both"), default="both")
    parser.add_argument("--takes", type=Path, help="folder of <line id>.wav takes")
    parser.add_argument("--config", type=Path, default=CONFIG)
    parser.add_argument("--out", type=Path, default=ROOT / "build" / "trailer")
    parser.add_argument("--work", type=Path, default=None)
    parser.add_argument("--jobs", type=int, default=max(1, (os.cpu_count() or 2)))
    args = parser.parse_args(argv)
    out: Path = args.out
    work: Path = args.work or out / "work"
    out.mkdir(parents=True, exist_ok=True)
    work.mkdir(parents=True, exist_ok=True)
    formats = FORMATS if args.format == "both" else (args.format,)

    catalog = live_catalog()
    plan = build(load_config(args.config), catalog)
    print(f"live catalog: {plan.counts}", flush=True)
    print(f"edit: {plan.length:.3f} s of {plan.config['trailer']['duration']:.0f} s", flush=True)

    fingerprint = _fingerprint()
    state = ui_state()
    specs: list[dict[str, Any]] = []
    slots: list[tuple[str, int, float]] = []
    for name in formats:
        geometry = plan.config["formats"][name]
        for index, shot in enumerate(plan.shots):
            kind = "scene" if shot.kind in ("scene", "endcard") else "ui"
            spec, origin = capture_spec(plan, shot, geometry[kind], state)
            specs.append(spec)
            slots.append((name, index, origin))
    print(f"capturing {len(specs)} shots ({args.jobs} at a time)", flush=True)
    results = run_captures(specs, work, args.jobs, fingerprint)
    captured: dict[str, dict[int, tuple[Path, float]]] = {name: {} for name in formats}
    players = []
    for (name, index, origin), spec, (video, meta) in zip(slots, specs, results, strict=True):
        captured[name][index] = (video, float(spec.get("media", 0.0)))
        if name == formats[0] and meta.get("playalong"):
            players.append((plan.shots[index], origin, meta))

    print("mixing", flush=True)
    report: dict[str, Any] = {"counts": plan.counts.__dict__, "edit_s": round(plan.length, 3)}
    report["audio"] = mix(plan, players, args.takes, work, out)
    (out / f"{STEM}-read.md").write_text(
        read_sheet(plan, report["audio"]["lines"]), encoding="utf-8"
    )

    for name in formats:
        geometry = plan.config["formats"][name]
        width, height = geometry["size"]
        sizes = {
            kind: (
                geometry[kind]["cols"] * geometry[kind]["cell"][0],
                geometry[kind]["rows"] * geometry[kind]["cell"][1],
            )
            for kind in ("scene", "ui")
        }
        stem = f"{STEM}-{name}"
        texts = overlay.write(plan, overlay.Layout(width, height), out, stem)
        placed = picture.placements(plan, captured[name], sizes)
        video = out / f"{stem}.mp4"
        print(f"encoding {video.name}", flush=True)
        picture.encode(
            plan,
            placed,
            (width, height),
            tuple(geometry["ui_at"]),
            texts["ass"],
            out / f"{STEM}-mix.wav",
            video,
        )
        contact_sheet(video, out / f"{stem}-sheet.png", height > width)
        report[name] = {
            "file": video.name,
            "duration_s": round(audio.media_duration(video), 3),
            "loudness": audio.measure(video),
            "captions": [texts["srt"].name, texts["vtt"].name],
        }
    (out / f"{STEM}-report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    cap = float(plan.config["trailer"]["duration"])
    over = [name for name in formats if report[name]["duration_s"] > cap + 1e-3]
    if over:
        print(f"over the {cap:.0f} s cap: {', '.join(over)}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
