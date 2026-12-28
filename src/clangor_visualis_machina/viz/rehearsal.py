"""Private visual rehearsals with real lane names and local music clocks."""

from __future__ import annotations

import math
import os
import re
import subprocess
import sys
import tempfile
from collections import Counter
from collections.abc import Mapping
from copy import copy
from dataclasses import replace
from difflib import get_close_matches
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from . import PLAYBACK_FPS


def _names(events, field, table):
    return sorted({table[i] for i in np.unique(events[field]) if i < len(table) and table[i]})


def _message(score, key):
    owners = [
        name for name, notes in score.notes.items() if key in _names(notes, "voice", score.voices)
    ]
    if owners:
        return f"{key!r} is a voice in {owners!r}. Try score.level({owners[0]!r}, t, voice={key!r})"
    near = get_close_matches(key, score.notes, n=1)
    hint = f" Try {near[0]!r}." if near else ""
    return f"Unknown score lane {key!r}.{hint} Available lanes: {list(score.notes)!r}"


def require(score, keys):
    """Fail an explicit preflight without changing playback's silent fallback."""
    for key in keys:
        if key not in score.notes:
            raise ValueError(_message(score, key))
        if not len(score.notes[key]):
            raise ValueError(f"Score lane {key!r} has no events")


class _Observed(Mapping):
    """Record optional lane lookups during the intact full-motion probe only."""

    def __init__(self, notes, missing):
        self.notes = notes
        self.missing = missing

    def __getitem__(self, key):
        if key not in self.notes and isinstance(key, str):
            self.missing.add(key)
        return self.notes[key]

    def __iter__(self):
        return iter(self.notes)

    def __len__(self):
        return len(self.notes)


def report(source, args):
    """Describe actual events and optionally compare a score with each lane emptied."""
    from . import preview

    score = source.score
    lanes = {}
    for key, notes in score.notes.items():
        lanes[key] = dict(
            events=len(notes),
            voices=_names(notes, "voice", score.voices),
            kinds=_names(notes, "kind", score.kinds),
            first_s=float(notes["onset"][0]) if len(notes) else None,
            example=f"score.level({key!r}, t)",
        )
    data = dict(
        duration_s=source.movement.duration_s,
        bpm=score.bpm,
        lanes=lanes,
        sections=[dict(name=s.name, start_s=s.start_s, end_s=s.end_s) for s in score.sections],
    )
    if not args.probe_lanes:
        return data

    times = args.at or []
    if any(t >= source.movement.duration_s for t in times):
        raise ValueError("probe times must be inside the movement")
    if not times:
        times = [source.movement.duration_s * (i + 0.5) / 24 for i in range(24)]

    def pictures(notes):
        src = replace(source, score=replace(score, notes=notes))
        view = preview._stage(src, args)
        for time in times:
            view.seek()
            view.frame(time, time * preview._RATES[args.motion], motion=args.motion)
            yield preview._raster(view, safety=True).copy()

    missing = set()
    try:
        reference = list(pictures(_Observed(score.notes, missing)))
    except KeyError as error:
        if error.args and error.args[0] in missing:
            raise ValueError(_message(score, error.args[0])) from error
        raise
    sheet = None
    if args.lane_sheet:
        if args.lane_sheet.suffix.lower() != ".png" or args.lane_sheet.exists():
            raise ValueError("choose a new --lane-sheet FILE.png")
        if not lanes:
            raise ValueError("no score lanes to draw")
        sheet = _LaneSheet(args.size, len(lanes))
    for row, (key, notes) in enumerate(score.notes.items()):
        variants = pictures({**score.notes, key: notes[:0]})
        count, peak, best = 0, -1.0, 0
        for i, (original, variant) in enumerate(zip(reference, variants, strict=True)):
            mask = np.any(original != variant, axis=-1)
            fraction = float(mask.mean())
            count += int(fraction > 0)
            if fraction > peak:
                peak, best = fraction, i
                if sheet:
                    pair = (variant, mask)
        lanes[key].update(
            changed_frames=count, peak_fraction=peak, peak_s=times[best] if peak else None
        )
        if sheet:
            sheet.row(row, key, times[best], peak, reference[best], *pair)
    if sheet:
        with args.lane_sheet.open("xb") as stream:
            sheet.image.save(stream, format="PNG")
    data.update(sample_times_s=times, missing_lookups=sorted(missing))
    for key in sorted(missing):
        print("warning:", _message(score, key), file=sys.stderr)
    return data


class _LaneSheet:
    """Show both native pictures and the exact mask used for each peak."""

    def __init__(self, size, rows):
        w, h = size
        self.width = min(640, max(320, w * 6))
        self.height = max(1, round(self.width * 2 * h / w))
        self.image = Image.new(
            "RGB", (3 * self.width + 64, 64 + rows * (self.height + 60)), "#10121e"
        )
        self.pen = ImageDraw.Draw(self.image)
        self.font = ImageFont.load_default(size=19)
        for i, label in enumerate(("Full score", "Lane removed", "Changed pixels")):
            self.pen.text((16 + i * (self.width + 16), 17), label, font=self.font, fill="#ebedf4")
        self.pen.line((16, 51, self.image.width - 16, 51), fill="#414454")

    def row(self, index, key, time, peak, original, variant, mask):
        y = 64 + index * (self.height + 60)
        label = f"{key}     /     {time:.2f} s     /     {peak:.2%} affected"
        self.pen.text((16, y), label, font=self.font, fill="#87edce")
        diff = np.full_like(original, (20, 24, 40))
        diff[mask] = (255, 185, 80)
        for i, pixels in enumerate((original, variant, diff)):
            panel = Image.fromarray(pixels).resize(
                (self.width, self.height), Image.Resampling.NEAREST
            )
            self.image.paste(panel, (16 + i * (self.width + 16), y + 32))


def arc_times(duration, args):
    """Pick three complete windows, leaving the opening and closing tails in view."""
    if args.seconds is None:
        args.seconds = min(5, math.floor(duration * PLAYBACK_FPS / 3) / PLAYBACK_FPS)
    if not math.isfinite(args.seconds) or args.seconds <= 0:
        raise ValueError("choose a positive finite --seconds for --arc")
    length = round(args.seconds * PLAYBACK_FPS) / PLAYBACK_FPS
    if not length or 3 * length > duration + 1e-9:
        raise ValueError("leave room for three complete passages with --arc")
    last = duration - length
    if args.at is not None:
        if (
            len(args.at) != 3
            or any(not math.isfinite(t) or t < 0 or t > last for t in args.at)
            or not args.at[0] < args.at[1] < args.at[2]
        ):
            raise ValueError("--arc needs three increasing --at times that fit the track")
        return args.at
    inset = min(0.05 * duration, max(0, (duration - 3 * length) / 2))
    return [inset, last / 2, last - inset]


def _panels(source, args, frames):
    from . import preview

    w, h = args.size
    panel = max(w * 8, 320)
    font = ImageFont.load_default(size=17)
    count = len(args.rehearse)
    for active in range(count):
        stages = [preview._warm(source, args, t) for t in args.rehearse]
        for i in range(frames):
            board = Image.new("RGB", (panel * count + 4 * (count - 1), h * 16 + 40), "#161426")
            pen = ImageDraw.Draw(board)
            for index, view in enumerate(stages):
                t = args.rehearse[index] + i / PLAYBACK_FPS
                if i:
                    view.frame(t, t * preview._RATES[args.motion], motion=args.motion)
                x = index * (panel + 4)
                color = "#87edce" if index == active else "#aaa8c1"
                label = f"{'ABC'[index]}    {t:07.2f} s"
                pen.text((x + 12, 8), label, fill=color, font=font)
                if index == active:
                    pen.text((x + panel - 82, 8), "AUDIO", fill=color, font=font)
                    pen.line((x, 37, x + panel - 1, 37), fill=color, width=2)
                board.paste(Image.fromarray(preview._raster(view)), (x + (panel - w * 8) // 2, 40))
            yield board


def movie(source, args):
    """Replay the moving excerpts together with each passage audible in turn."""
    duration = 5 if args.seconds is None else args.seconds
    if not math.isfinite(duration) or duration <= 0 or duration > source.movement.duration_s:
        raise ValueError("choose a positive finite passage length within the track")
    frames = round(duration * PLAYBACK_FPS)
    length = frames / PLAYBACK_FPS
    if frames < 1 or any(
        not math.isfinite(t) or t < 0 or t + length > source.movement.duration_s
        for t in args.rehearse
    ):
        raise ValueError("all complete passages must fit inside the movement")
    if args.out.suffix.lower() != ".mp4" or args.out.exists():
        raise ValueError("choose a new --out FILE.mp4")
    if source.audio is None:
        raise ValueError("rehearsal needs the master audio")
    w, h = args.size
    count = len(args.rehearse)
    size = f"{count * max(320, 8 * w) + 4 * (count - 1)}x{16 * h + 40}"
    cmd = [
        "ffmpeg",
        "-nostdin",
        "-v",
        "error",
        "-n",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        size,
        "-r",
        str(PLAYBACK_FPS),
        "-i",
        "-",
    ]
    filters = []
    fade = min(0.025, length / 4)
    for i, t in enumerate(args.rehearse):
        cmd += [
            "-ss",
            str(source.offset_s + t),
            "-t",
            str(length),
            "-i",
            str(source.audio.resolve()),
        ]
        filters.append(
            f"[{i + 1}:a]asetpts=PTS-STARTPTS,afade=t=in:d={fade},"
            f"afade=t=out:st={length - fade}:d={fade}[a{i}]"
        )
    inputs = "".join(f"[a{i}]" for i in range(count))
    filters.append(f"{inputs}concat=n={count}:v=0:a=1[a]")
    cmd += [
        "-filter_complex",
        ";".join(filters),
        "-map",
        "0:v",
        "-map",
        "[a]",
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "16",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-movflags",
        "+faststart",
    ]
    # Expose only complete renders and never replace a concurrent artist's take.
    with tempfile.TemporaryDirectory(dir=args.out.parent) as temp:
        path = Path(temp) / "rehearsal.mp4"
        with subprocess.Popen([*cmd, str(path)], stdin=subprocess.PIPE) as proc:
            try:
                for image in _panels(source, args, frames):
                    proc.stdin.write(image.tobytes())
                proc.stdin.close()
            except BrokenPipeError as error:
                raise ValueError("FFmpeg stopped while writing the rehearsal") from error
            if proc.wait():
                raise ValueError("FFmpeg failed to encode the rehearsal")
        os.link(path, args.out)
    order = " then ".join("ABC"[:count])
    print(f"{args.out}  {frames} frames per pass at {PLAYBACK_FPS} fps. Audio {order}.")


def return_pair(source, args):
    """Prefer named reprises, then search for similar attacks on the beat grid."""
    score = source.score
    length = 5 if args.seconds is None else args.seconds
    duration = source.movement.duration_s
    if (
        not math.isfinite(length)
        or length <= 0
        or length > duration
        or round(length * PLAYBACK_FPS) < 1
    ):
        raise ValueError("choose a positive passage length of at least one frame within the track")
    length = round(length * PLAYBACK_FPS) / PLAYBACK_FPS
    start = args.start
    if start + 2 * length > duration:
        raise ValueError("leave room for two complete passages after --from")

    def key(name):
        return re.sub(
            r"[\s_-]*(?:\d+|reprise|return|[\u2032']+)$", "", name.strip().casefold()
        ).strip()

    sections = [
        s
        for s in score.sections
        if s.start_s >= start and s.start_s + length <= min(s.end_s, duration) and key(s.name)
    ]
    for a in sections:
        for b in reversed(sections):
            if b.start_s >= a.start_s + length and key(a.name) == key(b.name):
                return a.start_s, b.start_s, f"Section labels {a.name} / {b.name}"
    bpm = score.bpm or source.movement.bpm
    if not bpm or not math.isfinite(bpm) or not 1 <= bpm <= 1000:
        raise ValueError("no matching sections or usable tempo. Choose --rehearse A B")
    beat = 60 / bpm
    # A sparse multiset retains simultaneous notes and ignores dynamics. Round
    # from one shared origin so tiny float errors do not drop downbeat notes.
    bins = Counter()
    width = max(1, round(length * 8 / beat))
    for lane, notes in score.notes.items():
        for n in notes:
            tick = round((float(n["onset"]) - start) * 8 / beat)
            if tick >= 0:
                bins[tick, lane, round(float(n["midi"]))] += 1
    counts = Counter()
    for (tick, _, _), v in bins.items():
        counts[tick] += v
    last = math.floor((duration - start - length) / beat)
    # Without a cue, try up to nine places across the first third. Prefer
    # distant matches rather than the immediately following loop.
    stride = max(1, math.ceil(last / 24))
    anchors = [0] if start else range(0, last // 3 + 1, stride)
    best = None
    for origin in anchors:
        left = origin * 8
        anchor = {k: v for k, v in bins.items() if left <= k[0] < left + width}
        total = sum(anchor.values())
        if total < 3:
            continue
        for i in range(origin + math.ceil(length / beat), last + 1):
            offset = (i - origin) * 8
            shared = sum(
                min(v, bins[offset + t, lane, note]) for (t, lane, note), v in anchor.items()
            )
            if shared < 3:
                continue
            other = sum(counts[t] for t in range(i * 8, i * 8 + width))
            ratio = 2 * shared / (total + other)
            if ratio < 0.5:
                continue
            candidate = ((i - origin) * beat >= duration / 3, ratio, i - origin, -origin)
            if best is None or candidate > best:
                best = candidate
    if best:
        _, ratio, gap, negative_origin = best
        first = start - negative_origin * beat
        return first, first + gap * beat, f"Possible return ({ratio:.0%} score overlap)"
    raise ValueError("no clear return here. Try another --from time or choose --rehearse A B")


def flash_check(source, args):
    """Spot-check displayed pixels with independent meters per window and tier."""
    from . import preview
    from .safety import FlashMeter

    if source.features is None:
        raise ValueError("--flash-check requires real audio analysis")
    duration = source.movement.duration_s
    length = min(3, duration) if args.seconds is None else args.seconds
    if not math.isfinite(length) or length < 1 or length > duration:
        raise ValueError("choose a flash window of at least one second within the movement")
    if args.at and args.start:
        raise ValueError("choose --at or --from for flash checks")
    last = duration - length
    starts = args.at or ([args.start] if args.start else [0, last / 2, last])
    if any(t > last for t in starts):
        raise ValueError("every flash window must fit inside the movement")
    results = []
    for start in dict.fromkeys(starts):
        for tier in ("half", "octant"):
            for fps in (PLAYBACK_FPS, preview._SAFETY_FPS):
                options = copy(args)
                options.tier = tier
                view = preview._warm(source, options, start)
                if view.tier != tier:
                    raise ValueError("smaller --size needed to check both tiers. Try 80x24")
                meter = FlashMeter()
                for i in range(math.ceil(length * fps) + 1):
                    t = start + min(i / fps, length)
                    if i:
                        view.frame(t, t * preview._RATES[args.motion], motion=args.motion)
                    meter.push(t, preview._raster(view, safety=True))
                report = meter.report()
                for hit in report["violations"]:
                    hit["start_s"] = max(start, hit["start_s"])
                results.append(
                    dict(start_s=start, end_s=start + length, tier=tier, fps=fps, **report)
                )
    return dict(
        warning=any(not r["passed"] for r in results),
        scope="Sampled windows only. Run full --audit and --safety separately.",
        windows=results,
    )
