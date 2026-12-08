"""Paint V-01's pictures for the mosaic Stage: Coupon A-02/A-03 and Quiet Machinery A-04.

A-02 shares one orbit throughline: rings whose register follows the bass, keys as points by
pitch class, a bowed violin memory line, the theremin ghost line and price-gun blips. Each
chapter adds its own structure: a perihelion sun, a ghost outline, a perspective aisle with
ceiling tubes, a coin return, a layaway rail around a dying star, and an orbit that reopens
into a spray of change. A-03 gives each orbital diagram a material architecture: laminated
portals, a double orrery, suspended landings, an open iris, pleated memory silk and a receding
horizon. Engraved rims and woven bowed ribbons add depth without filling the negative space.
Score-driven positions glide rather than step. Note events place marks at one fixed gain from
their onset until they are removed, so a mark has no attack or decay ramp; decay that wears
memory away is drawn as shortening geometry. Velocity and audio levels never set a room's
brightness. A-02 keeps its smoothed envelope terms, which A-03 does not use. Zero energy
silences A-02's score-driven terms. A-03's Still picture is the section-entry instant, so
marks present at entry stay drawn at fixed gain and nothing later moves.
Held pictures repeat exactly when picture dt is zero. No state is global. Quiet Machinery
A-04 (B-04 with V-01 house visuals) adds twelve saturated microorganism slides, one large
event per scene, painted from each track's six-colour palette; geometry moves rapidly and
brightness never follows velocity or audio level, so nothing flashes.
"""

from __future__ import annotations

import math
import re
from dataclasses import replace

import numpy as np

from ..color import linear
from ..draw import disc, ease_in_out, lines, points, ring, segments, smoothstep
from ..scene import Frame, Movement, Scene
from ..score import NOTE
from ..surface import Surface

_TAU = 2 * math.pi
# Perihelion's page colors (background, warm, cool); used when a track carries no palette.
_DEFAULT_PALETTE = ("#120d24", "#f0b45a", "#7fd8e6")
# Scene-unit height is 2 (v runs -1..1); the orbit centre sits just below mid-height.
_CY = 0.04
_SMOOTH_S = 0.65
_MARK_WINDOW_S = 2.2
_BASS, _VIOLIN, _HUM, _SECTION = range(4)
_CHANNELS = 4
# Seconds over which a keys point or a bass ring swell reaches full size, so an onset
# never steps a mark from dark to full light within one frame.
_ATTACK_S = 0.12
_S9 = np.linspace(0, 1, 9, dtype=np.float32)
_ELLIPSE_T = np.linspace(0, 1, 129, dtype=np.float32)
_GRID_ROWS = ((np.arange(8, dtype=np.float32) + 1) / 8) ** 1.6
_GRID_SLANT = (np.arange(8, dtype=np.float32) - 3.5) * 0.012
_GRID_WOBBLE = 0.01 * np.sin(np.arange(8, dtype=np.float32))
_DOME = np.linspace(0, math.pi, 33, dtype=np.float32)
_TAPER = np.linspace(0, 1, 5, dtype=np.float32)[1:-1]
_HEM = np.linspace(-0.8, 0.8, 17, dtype=np.float32)
_SCALLOP = np.abs(np.sin(np.linspace(0, 4 * math.pi, 17, dtype=np.float32)))
_NO_NOTES = np.empty(0, dtype=NOTE)
_NO_NOTES.flags.writeable = False


def _recent(frame: Frame, part: str, window: float) -> np.ndarray:
    """Return the score notes of one part that started in the last window seconds.

    Args:
        frame: Current frame; a missing score yields no notes.
        part: Score part name, such as bass or violin.
        window: Look-back in movement seconds.

    Returns:
        A read-only NOTE array, possibly empty.
    """
    if frame.score is None:
        return _NO_NOTES
    return frame.score.recent(part, frame.t, window)


def _is_voice(frame: Frame, notes: np.ndarray, name: str) -> np.ndarray:
    """Return a mask of notes whose score voice is name; a missing name matches nothing.

    Args:
        frame: Current frame, supplying the score's voice table.
        notes: NOTE rows to test.
        name: Voice name such as blip or side-slip.

    Returns:
        A boolean array with one entry per note.
    """
    voices = frame.score.voices if frame.score is not None else ()
    if name not in voices or not len(notes):
        return np.zeros(len(notes), dtype=bool)
    return notes["voice"] == voices.index(name)


def _ellipse(cx: float, cy: float, rx: float, ry: float, angle: float, start=0.0, stop=_TAU):
    """Return the vertices of a rotated, possibly partial, ellipse in scene units.

    Args:
        cx: Centre x in scene units.
        cy: Centre y in scene units, positive downward.
        rx: Horizontal semi-axis before rotation, in scene units.
        ry: Vertical semi-axis before rotation, in scene units.
        angle: Clockwise rotation in radians.
        start: First parameter angle in radians.
        stop: Last parameter angle in radians; equal to start+2*pi closes the ring.

    Returns:
        Two float32 arrays of 129 vertices each.
    """
    theta = start + (stop - start) * _ELLIPSE_T
    px, py = rx * np.cos(theta), ry * np.sin(theta)
    c, s = math.cos(angle), math.sin(angle)
    return (cx + px * c - py * s).astype(np.float32), (cy + px * s + py * c).astype(np.float32)


def _ribbon_xy(midi: np.ndarray, age: np.ndarray, side: float):
    """Return the scene position of a bowed or glided note's head after age seconds.

    Args:
        midi: Note numbers; pitch sets the height on the ribbon band.
        age: Seconds since onset; the head drifts toward the outer edge with age.
        side: +1 for the violin's right band, -1 for the theremin's left band.

    Returns:
        Two float32 arrays of scene coordinates.
    """
    x = side * 0.2 - side * 0.14 * age
    y = 0.72 - (midi - 52) / 40 * 1.44
    return x.astype(np.float32), y.astype(np.float32)


def _ghost_outline(cx: float, cy: float, r: float):
    """Return a sheet-ghost outline: a dome, tapered sides and a scalloped hem.

    Args:
        cx: Centre x in scene units.
        cy: Top of the dome's centre line in scene units, positive downward.
        r: Half-width and dome radius in scene units.

    Returns:
        Two float32 arrays of closed-path vertices.
    """
    body = 1.5 * r
    # The sheet tapers from its shoulders to a narrower hem, so it does not read as a box.
    left_x = cx - r + 0.2 * r * _TAPER
    left_y = cy + body * _TAPER
    hem_x = cx + r * _HEM
    hem_y = cy + body + 0.25 * r * _SCALLOP
    right_x = (2 * cx - left_x)[::-1]
    right_y = left_y[::-1]
    x = np.concatenate((cx + r * np.cos(_DOME), left_x, hem_x, right_x))
    y = np.concatenate((cy - r * np.sin(_DOME), left_y, hem_y, right_y))
    return x.astype(np.float32), y.astype(np.float32)


def _meter_cells(meter):
    """Return the column boundaries within one bar and the bar's column count.

    Args:
        meter: Beats and denominator, or None; 7/8 groups as 2+2+3 and 5/4 as 3+2.

    Returns:
        A tuple of boundary offsets and the bar's total column count.
    """
    if meter == (7, 8):
        return (0, 2, 4), 7
    if meter == (5, 4):
        return (0, 3), 5
    num = meter[0] if meter else 4
    return tuple(range(num)), num


# A-03 rooms: dash and dot counts per ring, dash and dot duty, and a mark's half-side in scene
# units. Every mark shares one gain (_MARK), so note velocity never sets brightness.
_DASHES = 28
_DOTS = 44
_DUTY = 0.56
_DOT_DUTY = 0.3
_SQUARE = 0.016
_MARK = 0.9
# Score-driven positions glide over these spans, so a note moves geometry instead of stepping it.
_REGISTER_RAMP_S = 0.5
_REGISTER_DECAY_S = 2.5
_REGISTER_EPS = 0.05
_LANDING_RAMP_S = 0.6
# Track 6's Coda is its last 18 s; travel stops at Coda second 17, leaving the final second still.
_CODA_S = 18.0
_CODA_TRAVEL_END_S = 17.0
# The Break gap is bars 3 and 4 of the section, as offsets in bars from its first bar.
_GAP_BARS = (2, 4)
_CURVE_S = np.linspace(0, 1, 33, dtype=np.float32)


def _register(frame: Frame) -> float:
    """Return the bass register in 0..1 across MIDI 36 to 52, moving continuously with notes.

    Each bass note in the last eight seconds adds its pitch with a weight that ramps in over
    _REGISTER_RAMP_S and decays over _REGISTER_DECAY_S, then fades to zero over the window's
    last second. A new note therefore pulls the register gradually, and an epsilon pulls the
    empty case toward 0.5 without a jump.

    Args:
        frame: Current frame; a missing score or no bass notes gives 0.5.

    Returns:
        A float in 0..1.
    """
    notes = _voiced(frame, "bass", 8.0)
    if not len(notes):
        return 0.5
    age = frame.t - notes["onset"]
    weight = (
        _ramp_in(age, _REGISTER_RAMP_S)
        * np.exp(-age / _REGISTER_DECAY_S)
        * (1.0 - smoothstep(7.0, 8.0, age))
    )
    pitch = np.clip((notes["midi"] - 36) / 16, 0, 1)
    total = float(np.sum(weight * pitch))
    return (total + 0.5 * _REGISTER_EPS) / (float(np.sum(weight)) + _REGISTER_EPS)


def _is_b_section(section) -> bool:
    """Return True for a B section (B, B1, B2...), the bridge the A-03 rooms key to by name.

    Args:
        section: A score section; only its name is read.

    Returns:
        Whether the name is B with an optional number.
    """
    return re.fullmatch(r"B\d*", section.name) is not None


def _form_position(frame: Frame, section) -> float:
    """Return a section's place in the score's form: 0 for the first section, 1 for the last.

    Only order is read. Stage scales section intensity by energy, but order is the same at Full,
    Reduced and Still, so the doorway that follows order does not change with energy.

    Args:
        frame: Current frame, supplying the score's section list.
        section: A section of that score; one missing from the list counts as the first.

    Returns:
        A float in 0..1.
    """
    sections = frame.score.sections
    index = next((i for i, item in enumerate(sections) if item == section), 0)
    return index / max(1, len(sections) - 1)


# Section blends and the Still entry both settle over this span after a boundary.
_BLEND_S = 2.0
# Reduced (0 < energy < 1) factors from the copy: quarter travel in track 1, half in tracks 2,
# 4 and 6.
_REDUCED_QUARTER = 0.25
_REDUCED_HALF = 0.5


def _reduced(frame: Frame) -> bool:
    """Return True at Reduced energy, the scene's reduced-motion setting (Stage passes 0.35).

    Args:
        frame: Current frame.

    Returns:
        Whether the frame's energy lies strictly between Still (0) and Full (1).
    """
    return 0.0 < frame.energy < 1.0


def _entry_time(frame: Frame) -> float:
    """Return the instant a Still picture holds: the current section's start plus the blend span.

    Args:
        frame: Current frame; without a section its own time is used.

    Returns:
        A movement second at which the blended section geometry has settled.
    """
    if frame.section is None:
        return frame.t
    return frame.section.start_s + _BLEND_S


def _scored_frame(frame: Frame, still_t: float) -> Frame:
    """Return the frame whose score time a room paints; zero energy paints at `still_t`.

    Full and Reduced paint at the frame's own time. Still paints at `still_t`, the instant its
    room holds (see `_Room._still_time`), so every mark and trace present then stays drawn at a
    fixed gain and nothing after it moves. Note velocity and audio levels never enter brightness.

    Args:
        frame: Current frame.
        still_t: Movement second that a Still picture holds, in seconds.

    Returns:
        The frame itself at nonzero energy, otherwise a copy timed at `still_t`.
    """
    if frame.energy:
        return frame
    return replace(frame, t=still_t)


def _quantized(frame: Frame, span: float) -> Frame:
    """Return the frame moved to the latest `span`-second boundary at Reduced energy.

    Reduced rooms change their layout, landings and Break gap only at boundaries (eight bars), so
    they paint from the boundary at or before the frame's time. Full and Still keep the frame.

    Args:
        frame: Current frame.
        span: Boundary spacing in seconds, such as eight bars.

    Returns:
        The same frame at Full and Still, or a copy timed at the boundary at Reduced energy.
    """
    if not _reduced(frame):
        return frame
    return replace(frame, t=math.floor(frame.t / span) * span)


def _latest_phrase_end(frame: Frame) -> float:
    """Return the latest violin phrase end (onset plus gate) at or before the frame's time.

    Args:
        frame: Current frame; a missing score or phrase voice gives no phrases.

    Returns:
        A movement second, or -inf when no phrase has ended yet.
    """
    rows = _phrase_rows(frame, frame.t)
    ends = rows["onset"] + rows["gate"]
    done = ends[ends <= frame.t]
    return float(done.max()) if len(done) else -math.inf


def _ellipse_reach(reg: float, door: float, scale: float) -> float:
    """Return track 1's open-ellipse offset from the centre, travelling `scale` of its Full range.

    Bass register and the section's place in the form move the pair from rest (register 0.5,
    doorway 0). `scale` is the travel fraction: 1 at Full and `_REDUCED_QUARTER` at Reduced, which
    scales both terms so Reduced covers a quarter of the Full distance from rest.

    Args:
        reg: Bass register in 0..1 (see `_register`).
        door: Doorway blend in 0..1 (see `_section_blend`).
        scale: Travel fraction; 1 is Full.

    Returns:
        The offset in scene units; 0.39 at rest.
    """
    reg_m = 0.5 + scale * (reg - 0.5)
    return 0.34 + 0.1 * reg_m + 0.06 * scale * door


# Track 2's two diameters; the moons trade these radii as their B-section exchange runs 0 to 1.
_MOON_BIG = 0.48
_MOON_SMALL = 0.13


def _moon_radii(exchange: float, scale: float) -> tuple[float, float]:
    """Return the two moon radii for a B-section exchange, with diameter travel scaled.

    The moons pivot about their mean radius as `exchange` runs 0 to 1. `scale` is the travel
    fraction (1 at Full, 0.5 at Reduced), so Reduced swaps less far around the same centre.

    Args:
        exchange: Swap progress in 0..1; 0 is the first diameter order, 1 the swapped order.
        scale: Diameter travel fraction; 1 is Full.

    Returns:
        (first radius, second radius) in scene units.
    """
    centre = (_MOON_BIG + _MOON_SMALL) / 2
    half = (_MOON_BIG - _MOON_SMALL) / 2 * (1.0 - 2.0 * exchange) * scale
    return centre + half, centre - half


def _ribbon_span(gates: np.ndarray, scale: float) -> np.ndarray:
    """Return track 4's ribbon arc spans in radians for note gates, shrunk by `scale`.

    Args:
        gates: Note gate lengths in seconds.
        scale: Span fraction; 1 is Full and `_REDUCED_HALF` at Reduced.

    Returns:
        Spans clipped to 0.2..1.2 radians before scaling.
    """
    return scale * np.clip(gates * 0.8, 0.2, 1.2)


def _coda_widen(frame: Frame, begin: float, stop: float) -> float:
    """Return how far track 6's ellipses have widened: 0 before `begin`, 1 from `stop` on.

    Full widens with a smoothstep from `begin` to `stop`, where Coda travel ends at second 17.
    Reduced widens half as far, per the scene's copy.

    Args:
        frame: Current frame.
        begin: Movement second where widening starts (the final section before the Coda).
        stop: Movement second where widening ends and the ellipses hold.

    Returns:
        A float in 0..1 at Full and 0..0.5 at Reduced.
    """
    widen = float(smoothstep(begin, stop, min(frame.t, stop)))
    return widen * _REDUCED_HALF if _reduced(frame) else widen


# Coda landmarks in seconds from Coda start, from the Round 2 Take 1 score card: the Bb onset at
# the start, the Ab resolution near second 16, and the release near second 17.
_CODA_LANDMARKS_S = (0.0, 16.0, _CODA_TRAVEL_END_S)
# The held bow arc is the latest completed violin feature, drawn from its left end to the arc's
# end at `_BOW_START`, where the Coda extension leaves it.
_FEATURE_START = (-0.6, 0.12)
_FEATURE_CTRL = (0.0, 0.3)
# The Coda extension curves from the arc's end to the tip the bow reaches at second 17.
_BOW_START = (0.6, 0.12)
_BOW_CTRL = (0.75, 0.3)
_BOW_TIP = (0.9, 0.2)


def _bow_progress(frame: Frame, coda: float) -> float:
    """Return how far the final bow has travelled along its Coda path, 0 to 1.

    Full moves the tip continuously: 0 at Coda start, 1 at second 17, and held after the release.
    Reduced moves it only at the Coda landmarks, so it steps at the Bb onset, the Ab resolution
    and the release. Still is timed at Coda entry, so it gives 0: no extension has begun.

    Args:
        frame: Current frame.
        coda: Movement second where the Coda starts.

    Returns:
        A float in 0..1; 0 before the Coda.
    """
    local = frame.t - coda
    if _reduced(frame):
        local = max((m for m in _CODA_LANDMARKS_S if m <= local), default=0.0)
    return float(np.clip(local / _CODA_TRAVEL_END_S, 0.0, 1.0))


def _completed_feature(frame: Frame) -> np.ndarray:
    """Return the violin feature notes that have ended by the frame's time.

    The track 6 bow arc is drawn only once a feature note has finished, so a Still picture
    timed at Coda start shows the last completed feature, not one still sounding. A note ends
    at onset plus gate; one ending exactly at the frame's time counts as complete.

    Args:
        frame: Current frame; a missing score yields no notes.

    Returns:
        A NOTE array, possibly empty.
    """
    notes = _recent(frame, "violin", frame.t + 1.0)
    done = notes[notes["onset"] + notes["gate"] <= frame.t]
    return done[_is_voice(frame, done, "feature")]


def _bow_extension(p: float) -> np.ndarray:
    """Return the Coda bow extension as quadratic control points, starting at the arc's end.

    The extension is the first `p` of the quadratic from `_BOW_START` through `_BOW_CTRL` to
    `_BOW_TIP`, split by de Casteljau's rule, so the tip runs along one fixed path as the note
    sounds and reaches `_BOW_TIP` at `p` = 1.

    Args:
        p: Travel fraction in 0..1 (see `_bow_progress`).

    Returns:
        A (3, 2) float array: the start, control and tip points of the partial curve.
    """
    p0, p1, p2 = (np.array(v, np.float64) for v in (_BOW_START, _BOW_CTRL, _BOW_TIP))
    control = (1.0 - p) * p0 + p * p1
    tip = (1.0 - p) ** 2 * p0 + 2.0 * (1.0 - p) * p * p1 + p * p * p2
    return np.stack((p0, control, tip))


def _seven_eight(section) -> float:
    """Return 7 for a 7/8 B section (track 4's B1 and B2), otherwise 4 for fourfold spacing."""
    return 7.0 if _is_b_section(section) else 4.0


def _section_blend(frame: Frame, value, default: float) -> float:
    """Blend a section value from the previous section over the first two seconds.

    A boundary changes the room as motion rather than a step. Without a score or a current
    section, `default` is used. Still paints the section-entry instant (see `_scored_frame`), so
    the blend is read at that instant; note velocity and audio levels never enter.

    Args:
        frame: Current frame.
        value: Callable mapping a Section to a float.
        default: Value used when there is no score or section.

    Returns:
        The blended float in the value's range.
    """
    section = frame.section
    if frame.score is None or section is None:
        return float(default)
    sections = frame.score.sections
    index = next((i for i, item in enumerate(sections) if item == section), None)
    current = float(value(section))
    if not index:
        return current
    previous = float(value(sections[index - 1]))
    ramp = float(smoothstep(section.start_s, section.start_s + _BLEND_S, frame.t))
    return previous + (current - previous) * ramp


def _section_named(frame: Frame, name: str):
    """Return the first score section with this label, or None without a score or match.

    Args:
        frame: Current frame.
        name: Section label as written in the score, such as "Break".

    Returns:
        The matching Section, or None.
    """
    if frame.score is None:
        return None
    return next((s for s in frame.score.sections if s.name == name), None)


def _final_section_start(frame: Frame, before: float) -> float:
    """Return the start of the last score section that begins before `before`.

    Track 6 widens over its final sections, which end where the Coda begins. Without a score
    there is no earlier section to widen across, so widening starts at `before`.

    Args:
        frame: Current frame.
        before: Movement seconds where the Coda begins.

    Returns:
        A start time in movement seconds, at most `before`.
    """
    if frame.score is None:
        return before
    starts = [s.start_s for s in frame.score.sections if s.start_s < before]
    return max(starts) if starts else before


def _landing(frame: Frame) -> float:
    """Return the staircase's continuous landing index from phrase bass onsets.

    Each phrase bass note adds a smoothstep from 0 to 1 over _LANDING_RAMP_S after its onset,
    so the index is continuous: a note slides the active landing down one step rather than
    jumping. No score or no phrase voice gives 0.0.

    Args:
        frame: Current frame.

    Returns:
        A float that grows by one per phrase bass note once its ramp completes.
    """
    if frame.score is None or "phrase" not in frame.score.voices:
        return 0.0
    bass = frame.score.notes.get("bass")
    if bass is None or not len(bass):
        return 0.0
    phrase = bass["voice"] == frame.score.voices.index("phrase")
    onsets = bass["onset"][phrase].astype(np.float64)
    u = np.clip((frame.t - onsets) / _LANDING_RAMP_S, 0.0, 1.0)
    return float(np.sum(u * u * (3.0 - 2.0 * u)))


def _break_gap(frame: Frame, bar_s: float):
    """Return the Break's two-bar gap as (start, stop) movement seconds, or None without a Break.

    The gap is bars 3 and 4 of the Break, measured from the section's start in bar lengths, so
    it follows score time rather than picture progress.

    Args:
        frame: Current frame.
        bar_s: One bar in seconds at the movement's prevailing meter.

    Returns:
        A (start, stop) pair, or None when the score has no Break section.
    """
    section = _section_named(frame, "Break")
    if section is None:
        return None
    return section.start_s + _GAP_BARS[0] * bar_s, section.start_s + _GAP_BARS[1] * bar_s


def _gap_weight(t: float, gap) -> float:
    """Return 1 inside the gap and 0 outside, with a half-second transition at each edge.

    The value shortens geometry such as a centre span or a ring's sweep; it never sets gain.

    Args:
        t: Movement seconds.
        gap: (start, stop) pair from `_break_gap`, or None.

    Returns:
        A float in 0..1.
    """
    if gap is None:
        return 0.0
    start, stop = gap
    return float(smoothstep(start, start + 0.5, t) - smoothstep(stop - 0.5, stop, t))


def _voiced(frame: Frame, part: str, window: float, *voices: str) -> np.ndarray:
    """Return recent notes of one part, keeping only the named voices when any are given.

    Notes are read at the frame's score time, so a Still frame reads the notes present at its
    section-entry instant (see `_scored_frame`); velocity and audio levels never set brightness.

    Args:
        frame: Current frame; a missing score yields no notes.
        part: Score part name, such as keys or violin.
        window: Look-back in movement seconds.
        *voices: Voice names to keep; none keeps every voice.

    Returns:
        A read-only NOTE array, possibly empty.
    """
    notes = _recent(frame, part, window)
    if not voices or not len(notes):
        return notes
    keep = np.zeros(len(notes), dtype=bool)
    for name in voices:
        keep |= _is_voice(frame, notes, name)
    return notes[keep]


def _ramp_in(age, span: float):
    """Return a 0-to-1 ramp over `span` seconds after onset; it weights positions, never gain.

    Args:
        age: Seconds since onset; scalar or array.
        span: Seconds the ramp takes to reach full weight.

    Returns:
        Weights in 0..1.
    """
    return smoothstep(0.0, span, age)


def _mark_weight(age, span: float) -> np.ndarray:
    """Return a mark's gain: the fixed _MARK while it is present, otherwise zero.

    A mark is present from its onset (age >= 0) until age reaches `span`, then it is removed.
    Gain never ramps in or out, and velocity never enters: the only time dependence is that
    delayed removal. Memory that wears away is drawn as shortening geometry at the call site.

    Args:
        age: Seconds since onset, as an array.
        span: Seconds the mark stays present after onset.

    Returns:
        Float32 weights, each exactly _MARK or 0.
    """
    age = np.asarray(age, dtype=np.float64)
    return np.where((age >= 0) & (age < span), _MARK, 0.0).astype(np.float32)


def _curves(p0: np.ndarray, control: np.ndarray, p1: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Return quadratic Bezier polylines, one row per stroke, each with 33 vertices.

    Args:
        p0: (n, 2) start points in scene units.
        control: (n, 2) control points that set how far each stroke bows.
        p1: (n, 2) end points in scene units.

    Returns:
        Two float32 (n, 33) arrays holding the x and y vertices.
    """
    s = _CURVE_S[None, :]
    a, b, c = (1 - s) ** 2, 2 * (1 - s) * s, s**2
    x = a * p0[:, :1] + b * control[:, :1] + c * p1[:, :1]
    y = a * p0[:, 1:] + b * control[:, 1:] + c * p1[:, 1:]
    return x.astype(np.float32), y.astype(np.float32)


class _Haunt(Scene):
    """Own the shared orbit, ribbon, blip and key machinery for the six haunted scenes.

    Subclasses set the TILT, OPEN, GRAVITY, GHOST and GRID constants that the album's
    visual spec gives each scene, then add structure in `_back` and `_front`. Score
    parts listed in MARKS receive a small point per recent note each frame.
    """

    MARKS: tuple[str, ...] = ("keys", "violin")
    TILT = 0.34
    OPEN = 0.0
    GRAVITY = 0.1
    GHOST = 0.3
    GRID = 0.0
    # Ring brightness is a per-scene knob so a strong grid can dominate the aisle.
    RING_GAIN = 1.0
    # A-03 rooms keep the score at zero energy: their Still picture is the section-entry instant
    # (see `_scored_frame`); A-02 drops the score there.
    KEEPS_SCORE_AT_ZERO_ENERGY = False

    def __init__(self, movement: Movement):
        super().__init__(movement)
        palette = (tuple(movement.palette) + _DEFAULT_PALETTE)[:3]
        self.bg, self.warm, self.cool = (linear(c) for c in palette)
        self.bpm = movement.bpm or 96.0
        rng = np.random.default_rng(movement.seed)
        self.coins = rng.uniform(0, 1, (6, 2)).astype(np.float32)
        self._shape = None
        self._held = None
        self._mod = np.zeros(_CHANNELS, dtype=np.float32)
        self._target = np.zeros_like(self._mod)

    def resize(self, surface: Surface) -> None:
        """Rebuild the background, vignette and scratch layers for a canvas.

        Args:
            surface: Target canvas; musical and picture clocks are not advanced.
        """
        self._shape = surface.rgb.shape
        self._half_w = surface.half_w
        self._layer = surface.layer()
        self._detail = surface.layer()
        self._held = None
        u = surface.u / surface.half_w
        v = surface.v
        texture = (
            1
            + 0.06 * np.sin(u * 41 + v * 23 + self.coins[0, 0] * _TAU)
            + 0.04 * np.sin(v * 57 - u * 19 + self.coins[1, 1] * _TAU)
        )
        self._background = (self.bg * texture[..., None]).astype(np.float32)
        self._vignette = np.clip(
            1.06 - 0.3 * (surface.v**2 + (surface.u / surface.half_w) ** 2), 0.2, 1
        ).astype(np.float32)

    def seek(self) -> None:
        """Drop the held picture and smoothed envelopes after a discontinuous clock jump."""
        self._held = None
        self._mod.fill(0)

    def _progress(self, frame: Frame) -> float:
        """Return the movement's eased picture progress, clamped to 0..1.

        Args:
            frame: Frame whose picture clock supplies tau.

        Returns:
            Eased fraction of the movement elapsed in picture time.
        """
        return float(ease_in_out(frame.tau / max(self.movement.duration_s, 1)))

    def _signals(self, frame: Frame) -> None:
        """Smooth this picture's musical targets into `self._mod`; zero energy clears them.

        Levels and score velocities arrive already scaled by energy from Stage, so this
        method only selects the channels and integrates them over picture time.

        Args:
            frame: Frame with calmed levels, optional score and section, and dt.
        """
        target = self._target
        target.fill(0)
        if frame.energy:
            level, score, t = frame.levels, frame.score, frame.t
            target[_BASS] = level.slow_bass
            target[_VIOLIN] = level.slow_loud
            target[_HUM] = level.hat
            if score is not None:
                target[_BASS] = max(target[_BASS], score.level("bass", t, decay_s=0.8))
                target[_VIOLIN] = max(target[_VIOLIN], score.level("violin", t, decay_s=1.2))
                # The tube's room-air noise is a single slow hum, not a per-beat cue.
                target[_HUM] = max(target[_HUM], score.level("tube", t, decay_s=2.0, kind="noise"))
            if frame.section is not None:
                target[_SECTION] = frame.section.intensity
        blend = -math.expm1(-max(frame.dt, 0) / _SMOOTH_S)
        self._mod += (target - self._mod) * blend
        if frame.energy == 0:
            self._mod.fill(0)

    def _stroke(self, surface, x, y, color, weight=1.0):
        """Add one scalar polyline layer tinted with color; weights follow `lines`.

        Args:
            surface: Canvas to accumulate into.
            x: Polyline x vertices in scene units, shape (..., n).
            y: Polyline y vertices in scene units, same shape.
            color: Linear RGB or hex tint.
            weight: Energy per sub-pixel of stroke length, scalar or per polyline.
        """
        self._layer.fill(0)
        lines(surface, self._layer, x, y, weight)
        surface.add(self._layer, color)

    def _glow(self, surface, color, gain, radius=0.75):
        """Add a warm or cool radial bloom centred on the orbit.

        Args:
            surface: Canvas to accumulate into.
            color: Linear RGB or hex tint.
            gain: Linear intensity multiplier.
            radius: Scene-unit e-folding radius of the bloom.
        """
        r2 = surface.u**2 + (surface.v - _CY) ** 2
        surface.add(np.exp(-r2 / (radius * radius)), color, gain)

    def _grid(self, surface, frame):
        """Draw the crooked, perspective grid that follows the bar's meter groupings.

        Column lean follows a continuous, alternating bar phase and the bass envelope
        pushes its amplitude; strength is the scene's GRID constant, so zero draws nothing.

        Args:
            surface: Canvas to accumulate into.
            frame: Frame whose picture clock sets the smooth bar phase and sway.
        """
        if self.GRID <= 0:
            return
        bounds, total = _meter_cells(self.movement.meter)
        push = float(self._mod[_BASS])
        # Tempo counts quarter notes, so a 7/8 bar lasts 3.5 beats, not its 7 columns.
        meter = self.movement.meter or (4, 4)
        bar_phase = frame.tau * self.bpm / 60 / (meter[0] * 4 / meter[1])
        lean = 0.07 * (1 + push) * math.cos(math.pi * bar_phase)
        k = np.arange(-6, 7, dtype=np.float32)[:, None]
        g = np.asarray(bounds, dtype=np.float32)[None, :]
        xb = ((k * total + g) / total * 0.42 + lean).reshape(-1)
        xb = xb + 0.01 * np.sin(frame.tau * 0.11 + k.reshape(-1).repeat(len(bounds)))
        x = (xb[:, None] * _S9[None, :]).astype(np.float32)
        y = (-0.2 + 1.2 * _S9[None, :]).astype(np.float32)
        weight = self.GRID * np.where(
            np.broadcast_to(g, (13, len(bounds))).reshape(-1) == 0, 0.2, 0.09
        )
        self._stroke(surface, x, np.broadcast_to(y, x.shape), self.cool, weight.astype(np.float32))
        v = -0.2 + 1.2 * _GRID_ROWS
        slope = _GRID_SLANT + push * _GRID_WOBBLE
        xs = np.broadcast_to(np.array([-self._half_w, self._half_w], np.float32), (8, 2))
        ys = (v[:, None] + slope[:, None] * xs / self._half_w).astype(np.float32)
        self._stroke(surface, xs, ys, self.cool, np.full(8, self.GRID * 0.09, np.float32))

    def _orbit(self, surface, frame, arc):
        """Draw seven flattened rings; the sounding bass register swells outward.

        Bass onsets move geometry only: the matching ring's radius eases out over
        `_ATTACK_S` and back after the gate. Ring brightness follows the smoothed bass
        envelope, so it never steps on a beat.

        Args:
            surface: Canvas to accumulate into.
            frame: Frame whose picture clock sets slow drift and whose score gives bass.
            arc: Eased picture progress in 0..1; it opens rings and pulls them inward.
        """
        opened = self.OPEN * min(1.0, arc * 1.3)
        start = 0.9 * opened
        angle = -0.18 + math.sin(frame.tau * 0.03) * 0.04
        bass = _recent(frame, "bass", 4)
        bass = bass[bass["onset"] + bass["gate"] + 0.25 >= frame.t]
        register = np.clip(np.floor((bass["midi"] - 28) / 4), 0, 6).astype(int)
        rise = np.clip((frame.t - bass["onset"]) / _ATTACK_S, 0, 1)
        fall = 1 - np.clip((frame.t - bass["onset"] - bass["gate"]) / 0.25, 0, 1)
        swell = bass["vel"] * rise * fall
        gain = (0.5 + 0.4 * float(self._mod[_BASS])) * self.RING_GAIN
        for r in range(7):
            base = 2 * (0.12 + r * 0.055) * (1 + opened * 0.6) * (1 - self.GRAVITY * 0.35 * arc)
            weight = float(swell[register == r].max()) if np.any(register == r) else 0.0
            base *= 1 + 0.06 * weight
            x, y = _ellipse(0.0, _CY, base, base * self.TILT, angle, start, _TAU - start * 0.5)
            self._stroke(surface, x, y, self.warm, gain)

    def _motif(self, surface, frame):
        """Draw one faint full orbit back over the scene in the score's final section.

        Args:
            surface: Canvas to accumulate into.
            frame: Frame whose section must be the score's last to show the motif.
        """
        score = frame.score
        if score is None or frame.section is None or not score.sections:
            return
        if frame.section != score.sections[-1]:
            return
        x, y = _ellipse(0.0, _CY, 0.92, 0.92 * self.TILT, -0.18)
        self._stroke(surface, x, y, self.cool, 0.25)

    def _key_xy(self, notes, age, frame):
        """Return scene positions of keys voicings; the default places them on the orbit.

        Args:
            notes: NOTE rows of the keys part.
            age: Seconds since each onset, same length as notes.
            frame: Frame supplying picture time and progress.

        Returns:
            Two float32 arrays of scene coordinates.
        """
        midi = notes["midi"]
        angle = (midi % 12) / 12 * _TAU + 0.015 * frame.tau
        opened = self.OPEN * min(1.0, self._progress(frame) * 1.3)
        radius = 2 * (0.14 + (midi - 48) * 0.0062) * (1 + opened * 0.6)
        return (
            (radius * np.cos(angle)).astype(np.float32),
            (_CY + radius * np.sin(angle) * self.TILT * 1.6).astype(np.float32),
        )

    def _ribbon(self, surface, notes, color, side, frame, memory, weight):
        """Draw bowed or glided lines whose recent past drifts outward and fades.

        Args:
            surface: Canvas to accumulate into.
            notes: NOTE rows whose onset lies in the memory window.
            color: Linear RGB or hex tint.
            side: +1 for the violin band, -1 for the theremin band.
            frame: Frame supplying the score clock and picture clock.
            memory: Fade length in seconds.
            weight: Overall energy scale for the ribbon.
        """
        t = frame.t
        end = np.minimum(t, notes["onset"] + notes["gate"])
        live = end >= notes["onset"]
        notes, end = notes[live], end[live]
        if not len(notes):
            return
        age = np.clip((t - end) / memory, 0, 1)
        shade = ((1 - age) * (0.25 + 0.6 * notes["vel"]) * weight).astype(np.float32)
        x0 = side * 0.2 - side * 0.14 * (t - notes["onset"])
        x1 = side * 0.2 - side * 0.14 * (t - end)
        x = x0[:, None] + (x1 - x0)[:, None] * _S9[None, :]
        y_base = 0.72 - (notes["midi"] - 52) / 40 * 1.44
        bend = 0.04 * (1 + self.GRAVITY) * np.sin(notes["onset"] * 1.3 + frame.tau * 0.2)
        y = y_base[:, None] - bend[:, None] * np.sin(np.pi * _S9)[None, :]
        self._stroke(surface, x.astype(np.float32), y.astype(np.float32), color, shade)

    def _keys(self, surface, frame):
        """Place the keys voicings as points; side-slips sit a step off and tint cool.

        Args:
            surface: Canvas to accumulate into.
            frame: Frame whose score supplies recent keys and voices.
        """
        keys = _recent(frame, "keys", 3)
        if not len(keys):
            return
        age = frame.t - keys["onset"]
        held = age <= keys["gate"]
        fade = np.clip(1 - (age - keys["gate"]) / 1.2, 0, 1)
        rise = np.clip(age / _ATTACK_S, 0, 1)
        strength = keys["vel"] * rise * np.where(held, 1.0, fade)
        live = strength > 0.01
        slip = _is_voice(frame, keys, "side-slip")
        x, y = self._key_xy(keys, age, frame)
        x = x + 0.024 * slip
        y = y - 0.024 * slip
        for mask, color, gain in ((live & ~slip, self.warm, 0.85), (live & slip, self.cool, 0.6)):
            if not np.any(mask):
                continue
            self._detail.fill(0)
            points(surface, self._detail, x[mask], y[mask], 0.3 * strength[mask])
            surface.add(self._detail, color, gain)

    def _blips(self, surface, frame):
        """Draw price-gun blips as sparks that spread from the orbit and fade in 1.2 s.

        Args:
            surface: Canvas to accumulate into.
            frame: Frame whose score supplies recent ether blips.
        """
        ether = _recent(frame, "ether", 1.2)
        blips = ether[_is_voice(frame, ether, "blip")]
        if not len(blips):
            return
        age = (frame.t - blips["onset"]) / 1.2
        live = (age >= 0) & (age < 1)
        blips, age = blips[live], age[live]
        if not len(blips):
            return
        angle = (blips["midi"] % 12) / 12 * _TAU - 0.02 * frame.tau
        radius = 2 * (0.42 + age * 0.08)
        self._detail.fill(0)
        points(
            surface,
            self._detail,
            (radius * np.cos(angle)).astype(np.float32),
            (_CY + radius * np.sin(angle)).astype(np.float32),
            ((1 - age) * 0.9 * blips["vel"] * 0.15).astype(np.float32),
        )
        surface.add(self._detail, self.cool, 0.9)

    def _strands(self, surface, frame):
        """Draw the shared violin memory line, theremin ghost line, keys and blips.

        Args:
            surface: Canvas to accumulate into.
            frame: Frame whose score supplies the parts and whose GHOST sets memory length.
        """
        memory = 4 + 6 * self.GHOST
        self._ribbon(surface, _recent(frame, "violin", memory), self.warm, 1, frame, memory, 1.2)
        ether = _recent(frame, "ether", memory)
        self._ribbon(
            surface,
            ether[~_is_voice(frame, ether, "blip")],
            self.cool,
            -1,
            frame,
            memory,
            0.7,
        )
        self._keys(surface, frame)
        self._blips(surface, frame)

    def _place(self, part, notes, age, frame: Frame):
        """Return scene coordinates of the marks for `notes`, dispatching on the part.

        Args:
            part: Score part whose recent notes are marked.
            notes: NOTE rows of that part.
            age: Seconds since each onset.
            frame: Current frame.

        Returns:
            Two float32 arrays of scene coordinates.
        """
        if part == "keys":
            return self._key_xy(notes, age, frame)
        if part == "violin":
            return _ribbon_xy(notes["midi"], age, 1)
        if part == "ether":
            return _ribbon_xy(notes["midi"], age, -1)
        return self._place_scene(part, notes, age, frame)

    def _place_scene(self, part, notes, age, frame: Frame):
        """Place bass marks on the ring of their register; scenes may override.

        Args:
            part: Score part name; only bass is used by default.
            notes: NOTE rows of that part.
            age: Seconds since each onset.
            frame: Current frame.

        Returns:
            Two float32 arrays of scene coordinates.
        """
        midi = notes["midi"]
        r = np.clip(np.floor((midi - 28) / 4), 0, 6)
        arc = self._progress(frame)
        base = 2 * (0.12 + r * 0.055) * (1 + self.OPEN * 0.6) * (1 - self.GRAVITY * 0.35 * arc)
        angle = (midi % 12) / 12 * _TAU
        return (
            (base * np.cos(angle)).astype(np.float32),
            (_CY + base * np.sin(angle) * self.TILT).astype(np.float32),
        )

    def _marks(self, surface: Surface, frame: Frame) -> None:
        """Place a point for each recent note of `MARKS`; silent or zero-energy frames skip.

        Args:
            surface: Canvas to accumulate into.
            frame: Current frame; zero energy or no score draws nothing.
        """
        if not frame.energy or frame.score is None:
            return
        for part in self.MARKS:
            notes = frame.score.recent(part, frame.t, _MARK_WINDOW_S)[-24:]
            if not len(notes):
                continue
            age = frame.t - notes["onset"]
            x, y = self._place(part, notes, age, frame)
            self._detail.fill(0)
            points(
                surface,
                self._detail,
                x,
                y,
                notes["vel"] * np.sin(np.pi * age / _MARK_WINDOW_S) * 0.6,
            )
            surface.add(self._detail, self.warm, 0.8)

    def _back(self, surface: Surface, frame: Frame, arc: float) -> None:
        """Paint what sits behind the orbit; scenes override this.

        Args:
            surface: Canvas to accumulate into.
            frame: Current frame.
            arc: Eased picture progress.
        """

    def _front(self, surface: Surface, frame: Frame, arc: float) -> None:
        """Paint structure in front of the orbit; scenes override this.

        Args:
            surface: Canvas to accumulate into.
            frame: Current frame.
            arc: Eased picture progress.
        """

    def _paint(self, surface: Surface, frame: Frame, arc: float) -> None:
        """Paint the chapter's full geometry in back-to-front order.

        Args:
            surface: Canvas to accumulate into.
            frame: Current frame.
            arc: Eased picture progress.
        """
        self._grid(surface, frame)
        self._back(surface, frame, arc)
        self._orbit(surface, frame, arc)
        self._strands(surface, frame)
        self._front(surface, frame, arc)
        self._motif(surface, frame)

    def render(self, surface: Surface, frame: Frame) -> None:
        """Paint one complete chapter, holding exactly when picture dt is zero.

        Args:
            surface: Linear-light output mutated in place.
            frame: Musical instant; tau and dt are picture seconds. Zero energy
                suppresses score, section, integrator and audio-clock influence.
        """
        if self._shape != surface.rgb.shape:
            self.resize(surface)
        if frame.dt == 0 and self._held is not None:
            surface.rgb[:] = self._held
            return
        if not frame.energy and not self.KEEPS_SCORE_AT_ZERO_ENERGY:
            frame = replace(frame, score=None, section=None)
        surface.rgb[:] = self._background
        self._signals(frame)
        self._paint(surface, frame, self._progress(frame))
        self._marks(surface, frame)
        surface.rgb *= self._vignette[..., None]
        if self._held is None:
            self._held = np.empty_like(surface.rgb)
        self._held[:] = surface.rgb


class _Perihelion(_Haunt):
    """Pass the sun at perihelion: a warm core inside flat rings, with the orbit at rest."""

    TILT = 0.34
    GRAVITY = 0.1
    GHOST = 0.3

    def _back(self, surface, frame, arc):
        self._glow(surface, self.warm, 0.07 + 0.1 * self._mod[_SECTION], radius=0.9)
        radius = 0.05 + 0.02 * self._mod[_BASS]
        surface.add(disc(surface, 0.0, _CY, radius, soft=0.02), self.warm, 0.5)


class _HauntFree(_Haunt):
    """A pale ghost drifts across the orbit and trails a second, dimmer copy of itself."""

    MARKS = ("violin", "ether")
    TILT = 0.5
    OPEN = 0.1
    GRAVITY = 0.15
    GHOST = 0.6

    def _front(self, surface, frame, arc):
        gx = 0.55 * math.sin(frame.tau * 0.05 + 0.8)
        gy = -0.25 + 0.04 * math.sin(frame.tau * 0.11)
        weight = 0.35 + 0.6 * self._mod[_VIOLIN] + 0.2 * self._mod[_SECTION]
        for lag, gain in ((0.0, 1.0), (0.35, 0.4)):
            x, y = _ghost_outline(gx - lag, gy, 0.26)
            self._stroke(surface, x, y, self.cool, weight * gain)
        self._detail.fill(0)
        eyes_x = np.array([gx - 0.08, gx + 0.08], np.float32)
        points(surface, self._detail, eyes_x, np.full(2, gy - 0.02, np.float32), 0.25)
        surface.add(self._detail, self.warm, 0.9)


class _Aisle(_Haunt):
    """A fluorescent aisle: perspective shelves and columns under ceiling tubes."""

    MARKS = ("keys", "bass")
    TILT = 0.22
    GRAVITY = 0.0
    GHOST = 0.2
    GRID = 1.0
    RING_GAIN = 0.45

    def _back(self, surface, frame, arc):
        hum = float(self._mod[_HUM])
        for i in range(3):
            v = -0.9 + 0.22 * i
            x = np.array([[-0.9, 0.9]], np.float32)
            y = np.full((1, 2), v, np.float32)
            self._stroke(surface, x, y, self.warm, 1.0 + 0.6 * hum)

    def _place_scene(self, part, notes, age, frame: Frame):
        if part != "bass":
            return super()._place_scene(part, notes, age, frame)
        bounds, total = _meter_cells(self.movement.meter)
        k = (notes["midi"].astype(int) % 13) - 6
        g = np.asarray(bounds)[(notes["midi"].astype(int) // 13) % len(bounds)]
        xb = (k * total + g) / total * 0.42
        row = ((np.arange(8, dtype=np.float32) + 1) / 8) ** 1.6
        s = row[notes["midi"].astype(int) % 8]
        return (xb * s).astype(np.float32), (-0.2 + 1.2 * s).astype(np.float32)


class _CoinReturn(_Haunt):
    """A tilted coin above a return slot, with coins falling back through the ghost trace."""

    TILT = 0.62
    GRAVITY = 0.25
    GHOST = 1.0

    def _back(self, surface, frame, arc):
        self._glow(surface, self.cool, 0.05, radius=0.8)
        x = np.array([[-0.32, 0.32]], np.float32)
        y = np.full((1, 2), 0.84, np.float32)
        self._stroke(surface, x, y, self.warm, 1.1)

    def _front(self, surface, frame, arc):
        tilt = -0.18 + 0.1 * math.sin(frame.tau * 0.05)
        face = ring(surface, 0.0, -0.1, 0.21, 0.42, squash=self.TILT, angle=tilt, soft=0.01)
        surface.add(face, self.warm, 0.12)
        rim = ring(surface, 0.0, -0.1, 0.42, 0.04, squash=self.TILT, angle=tilt, soft=0.01)
        surface.add(rim, self.warm, 0.9)
        for i in range(6):
            fall = (self.coins[i, 1] + frame.tau * 0.06 * (0.6 + self.coins[i, 0])) % 1.5
            cy = -0.95 + fall / 1.5 * 1.8
            cx = 0.45 * (2 * self.coins[i, 0] - 1)
            phase = fall / 1.5
            edge = min(phase, 1 - phase) / 0.12
            edge = min(1.0, max(0.0, edge))
            fade = edge * edge * (3 - 2 * edge)
            x, y = _ellipse(cx, cy, 0.07, 0.07 * self.TILT, tilt)
            self._stroke(surface, x, y, self.warm, float(0.5 * fade))


class _Layaway(_Haunt):
    """A dying star on a layaway rail: orbits contract toward it and its light dims."""

    MARKS = ("bass", "keys")
    TILT = 0.4
    GRAVITY = 0.9
    GHOST = 0.4
    GRID = 0.2

    def _back(self, surface, frame, arc):
        # Zero energy clears the section, so silence keeps the star at its lowest glow.
        intensity = frame.section.intensity if frame.section is not None else 0.0
        dim = 1 - 0.7 * arc
        r2 = surface.u**2 + (surface.v - _CY) ** 2
        surface.add(np.exp(-r2 / (2 * 0.09**2)), self.warm, 0.75 * dim * (0.6 + 0.4 * intensity))
        surface.add(
            disc(surface, 0.0, _CY, 0.05 * (1 - 0.6 * arc), soft=0.01), self.warm, 0.6 * dim
        )

    def _front(self, surface, frame, arc):
        rail_y = np.full((1, 2), 0.62, np.float32)
        self._stroke(surface, np.array([[-0.9, 0.9]], np.float32), rail_y, self.cool, 0.7)
        tags_x = np.linspace(-0.72, 0.72, 5, dtype=np.float32)
        sway = 0.01 * np.sin(frame.tau * 0.2 + np.arange(5, dtype=np.float32))
        tip = 0.74 + sway
        x = np.stack((tags_x, tags_x), axis=-1)
        y = np.stack((np.full(5, 0.62, np.float32), tip), axis=-1)
        self._stroke(surface, x, y, self.cool, np.full(5, 0.5, np.float32))
        self._detail.fill(0)
        points(surface, self._detail, tags_x, tip, 0.12)
        surface.add(self._detail, self.warm, 0.7)

    def _place_scene(self, part, notes, age, frame: Frame):
        if part != "bass":
            return super()._place_scene(part, notes, age, frame)
        index = notes["midi"].astype(int) % 5
        x = np.linspace(-0.72, 0.72, 5, dtype=np.float32)[index]
        return x, np.full(len(x), 0.74, np.float32)


class _Change(_Haunt):
    """An orbit that reopens into arcs, with the keys spraying out as change."""

    TILT = 0.3
    OPEN = 1.0
    GRAVITY = 0.05
    GHOST = 0.5
    GRID = 0.25

    def _key_xy(self, notes, age, frame):
        angle = (notes["midi"] % 12) / 12 * _TAU + 0.02 * frame.tau
        reach = 0.12 + 0.85 * np.clip(age / 3, 0, 1) ** 0.7
        return (
            (reach * np.cos(angle)).astype(np.float32),
            (_CY + reach * np.sin(angle) * 0.8).astype(np.float32),
        )


class _Room(_Haunt):
    """Own the A-03 room machinery; each subclass paints its room in `_paint`.

    A-03 rooms keep the A-02 palette, background, vignette and hold, and replace the orbit
    with dashed, solid and square geometry. Brightness is fixed: no audio level or note velocity
    reaches the picture, and every mark is drawn at one gain (_MARK) from its onset until it is
    removed. Decay that wears a mark away is drawn as shortening geometry, never as a gain ramp.
    Score-driven positions (register, landings, section blends and the Break gap) move
    continuously, so an onset never steps a shape. Still paints the room's held instant
    (`_still_time`: the section-entry instant, or Coda start in track 6), so marks and traces
    present then stay drawn and nothing later moves.
    Section geometry reads section order, names, start times and phrase gates, never section
    intensity (Stage scales it by energy) or note velocity. Reduced (0 < energy < 1) applies each
    room's copied rule: quarter travel (track 1), half diameter travel and phrase-end arcs
    (track 2), eight-bar boundary moves (tracks 3 and 4, with half-length ribbons in track 4),
    half fold depth with phrase-boundary updates (track 5), and half widening with the bow tip
    stepping at the Coda landmarks (track 6).
    """

    MARKS = ()
    KEEPS_SCORE_AT_ZERO_ENERGY = True

    def render(self, surface: Surface, frame: Frame) -> None:
        """Paint one A-03 room at its score time; zero energy paints the room's held instant.

        Args:
            surface: Linear-light surface, mutated in place.
            frame: Current frame; see `_still_time` for the Still time.
        """
        super().render(surface, _scored_frame(frame, self._still_time(frame)))

    def _still_time(self, frame: Frame) -> float:
        """Return the movement second a room's Still picture holds: its section-entry instant.

        Args:
            frame: Current frame.

        Returns:
            The entry second of the frame's section (see `_entry_time`).
        """
        return _entry_time(frame)

    def __init__(self, movement: Movement):
        super().__init__(movement)
        meter = movement.meter or (4, 4)
        # bpm counts quarter notes, so one bar lasts meter[0] * 4 / meter[1] quarter notes.
        self._bar_s = meter[0] * 4 / meter[1] * 60 / self.bpm
        self._eight_bars = 8 * self._bar_s
        self._mesh_t = np.linspace(0, 1, 65, dtype=np.float32)[None, :]
        self._strands_t = np.linspace(-1, 1, 7, dtype=np.float32)[:, None]
        self._dash_t = np.linspace(0, 1, 5, dtype=np.float32)[None, :]

    def resize(self, surface: Surface) -> None:
        """Cache the room's material grain at the new canvas resolution.

        Args:
            surface: Destination canvas; changing its size does not advance musical time.
        """
        super().resize(surface)
        self._material_grain = (
            0.88
            + 0.08 * np.sin(surface.u * 73 + surface.v * 31)
            + 0.04 * np.cos(surface.v * 97 - surface.u * 17)
        ).astype(np.float32)

    def _laminate(self, surface, cx, cy, rx, ry, tilt, start, stop, width=0.065):
        """Paint an open, shaded annular ribbon with an engraved lip.

        Dimensions are scene units except width, a fraction of the elliptical radius. Material
        shading is fixed in object space; score and time may move geometry but never its gain.
        The open sector is feathered spatially so tiny terminal tiers retain the silhouette.
        """
        c, s = math.cos(tilt), math.sin(tilt)
        edge = max(surface.dx / rx, surface.dy / ry) * 0.7
        # Rasterize only the ribbon's bounds: fifteen small landings must not each shade
        # the entire terminal. Five edge widths retain the Gaussian lip down to negligible ink.
        margin = 1 + width + 5 * edge
        hx, hy = math.hypot(rx * c, ry * s) * margin, math.hypot(rx * s, ry * c) * margin
        x0 = max(0, math.floor((cx - hx + surface.half_w) / surface.dx))
        x1 = min(surface.w, math.ceil((cx + hx + surface.half_w) / surface.dx))
        y0 = max(0, math.floor((cy - hy + 1) / surface.dy))
        y1 = min(surface.h, math.ceil((cy + hy + 1) / surface.dy))
        if x0 >= x1 or y0 >= y1:
            return
        region = np.s_[y0:y1, x0:x1]
        x, y = surface.u[region] - cx, surface.v[region] - cy
        u, v = (c * x + s * y) / rx, (-s * x + c * y) / ry
        radius = np.hypot(u, v)
        theta = np.arctan2(v, u)
        phase = (theta - start) % _TAU
        span = min(_TAU, stop - start)
        gate = smoothstep(0, 0.045, phase) * (1 - smoothstep(span - 0.045, span, phase))
        rgb = surface.rgb[region]
        body = (1 - smoothstep(width, width + edge, np.abs(radius - 1))) * gate
        shade = 0.055 + 0.075 * (0.5 + 0.5 * np.cos(theta + 1.1))
        body_light = body * shade * self._material_grain[region]
        rgb += body_light[..., None] * (self.cool * 0.6)
        lip = np.exp(-(((radius - 1 + width * 0.65) / max(edge, 0.012)) ** 2)) * gate
        rgb += lip[..., None] * (self.warm * 0.16)
        engraving = (0.5 + 0.5 * np.cos((radius - 1) * 210)) * body
        rgb += engraving[..., None] * (self.cool * 0.025)

    def _silk(self, surface, frame, x0, y0, x1, y1, bow, spread=0.05):
        """Weave seven bowed filaments between two musical anchors, leaving the ends open.

        Violin pitch bends the shared cloth continuously after each onset; duration controls
        its width. Missing score leaves a composed ribbon. No velocity or audio-level value
        changes a strand's brightness; Reduced halves only the reactive displacement.
        """
        bend = 0.0
        notes = _voiced(frame, "violin", self._eight_bars)
        if len(notes):
            latest = notes[-1]
            target = float(np.clip((latest["midi"] - 67) / 24, -0.5, 0.5))
            previous = (
                float(np.clip((notes[-2]["midi"] - 67) / 24, -0.5, 0.5)) if len(notes) > 1 else 0.0
            )
            blend = float(smoothstep(0, 0.8, frame.t - latest["onset"]))
            bend = previous + (target - previous) * blend
            previous_gate = float(notes[-2]["gate"]) if len(notes) > 1 else 1.0
            gate = previous_gate + (float(latest["gate"]) - previous_gate) * blend
            spread *= 0.8 + 0.2 * min(gate, 3.0)
        if _reduced(frame):
            bend *= 0.5
        q, strand = self._mesh_t, self._strands_t
        envelope = np.sin(math.pi * q)
        x = x0 + (x1 - x0) * q + np.zeros_like(strand)
        y = y0 + (y1 - y0) * q
        y = y + envelope * (bow + 0.09 * bend + spread * strand)
        self._stroke(surface, x, y, self.cool, 0.4)
        # Cross-threads stay tied to the same cloth rather than becoming unrelated particles.
        pick = np.arange(4, 62, 5)
        self._stroke(surface, x[[0, -1]][:, pick].T, y[[0, -1]][:, pick].T, self.warm, 0.4)

    def _paint(self, surface: Surface, frame: Frame, arc: float) -> None:
        """Paint one room; every subclass overrides this."""
        raise NotImplementedError

    def _dashes(
        self, surface, cx, cy, rx, ry, angle, start, stop, color, weight, count=_DASHES, duty=_DUTY
    ):
        """Stroke an ellipse arc from start to stop as evenly spaced dashes.

        Args:
            surface: Canvas to accumulate into.
            cx: Centre x in scene units.
            cy: Centre y in scene units, positive downward.
            rx: Horizontal semi-axis before rotation, in scene units.
            ry: Vertical semi-axis before rotation, in scene units.
            angle: Clockwise rotation in radians.
            start: First parameter angle of the dashed span, in radians.
            stop: Last parameter angle of the dashed span, in radians.
            color: Linear RGB tint.
            weight: Scalar energy per sub-pixel of stroke length.
            count: Number of dashes spread across the span.
            duty: Inked fraction of each dash period.

        Dash phase is fixed in parameter space, so the pattern never crawls with time.
        """
        span = (stop - start) / count
        begin = start + span * np.arange(count, dtype=np.float32)[:, None]
        # A short dash needs four segments, not the 128 used for a whole ellipse.
        # The subpixel curvature error stays negligible at the supported mosaic resolutions.
        theta = begin + span * duty * self._dash_t
        px, py = rx * np.cos(theta), ry * np.sin(theta)
        c, s = math.cos(angle), math.sin(angle)
        x, y = cx + px * c - py * s, cy + px * s + py * c
        self._stroke(surface, x, y, color, weight)

    def _arc(self, surface, cx, cy, rx, ry, angle, start, stop, color, weight) -> None:
        """Stroke one solid ellipse arc from start to stop; see `_dashes` for the arguments."""
        x, y = _ellipse(cx, cy, rx, ry, angle, start, stop)
        self._stroke(surface, x, y, color, weight)

    def _dash_line(self, surface, x0, y0, x1, y1, color, weight, count=22, duty=0.55) -> None:
        """Stroke the straight line from (x0, y0) to (x1, y1) as evenly spaced dashes."""
        span = 1 / count
        begin = span * np.arange(count, dtype=np.float32)[:, None]
        s = begin + np.array([0.0, span * duty], dtype=np.float32)[None, :]
        self._stroke(surface, x0 + (x1 - x0) * s, y0 + (y1 - y0) * s, color, weight)

    def _squares(self, surface, x, y, color, weight) -> None:
        """Stroke small axis-aligned squares centred on (x, y), with one weight per square.

        Args:
            surface: Canvas to accumulate into.
            x: Square centres x in scene units, shape (n,).
            y: Square centres y in scene units, shape (n,).
            color: Linear RGB tint.
            weight: Energy per sub-pixel of outline length, shape (n,).
        """
        if not len(x):
            return
        h = _SQUARE
        xs = np.stack((x - h, x + h, x + h, x - h), axis=-1).astype(np.float32)
        ys = np.stack((y - h, y - h, y + h, y + h), axis=-1).astype(np.float32)
        self._layer.fill(0)
        lines(surface, self._layer, xs, ys, weight, closed=True)
        surface.add(self._layer, color)

    def _head_squares(self, surface, frame: Frame, cx, cy, rx, ry) -> None:
        """Place head-voice keys as squares on an ellipse, one per pitch class, for 2.5 s."""
        keys = _voiced(frame, "keys", 2.5, "head")
        if not len(keys):
            return
        age = frame.t - keys["onset"]
        theta = (keys["midi"] % 12) / 12 * _TAU
        self._squares(
            surface,
            (cx + rx * np.cos(theta)).astype(np.float32),
            (cy + ry * np.sin(theta)).astype(np.float32),
            self.warm,
            _mark_weight(age, 2.5),
        )


class _OpenEllipse(_Room):
    """Track 1: two offset open ellipses around a doorway, with head squares and bow traces."""

    def _paint(self, surface, frame, arc):
        scale = _REDUCED_QUARTER if _reduced(frame) else 1.0
        door = _section_blend(frame, lambda s: _form_position(frame, s), arc)
        # Bass register sets the separation; the section's place in the form widens the doorway.
        # Reduced moves both at a quarter of their Full travel from rest.
        reach = _ellipse_reach(_register(frame), door, scale)
        # Three nested depths turn the two sparse head orbits into a pair of open portals.
        for depth in range(3):
            rx0, ry0 = 0.31 + depth * 0.052, 0.49 + depth * 0.07
            for side in (-1, 1):
                cx, cy = side * reach, _CY + side * 0.06
                begin = 0.9 if side < 0 else math.pi + 0.9
                self._laminate(surface, cx, cy, rx0, ry0, -0.2, begin, begin + _TAU - 1.8)
        q = self._mesh_t
        for side in (-1, 1):
            for rib in range(7):
                angle = 1.15 + rib * 0.48 + (math.pi if side > 0 else 0)
                xs = side * reach + (0.31 + 0.104 * q) * math.cos(angle)
                ys = _CY + side * 0.06 + (0.49 + 0.14 * q) * math.sin(angle)
                self._stroke(surface, xs, ys, self.cool, 0.4)
        self._silk(surface, frame, -0.83, 0.24, 0.83, -0.18, -0.17, 0.045)
        rx, ry, gap = 0.26, 0.42, 0.9
        left, right = (-reach, _CY - 0.06), (reach, _CY + 0.06)
        self._dashes(surface, *left, rx, ry, -0.2, gap, _TAU - gap, self.warm, 0.8)
        self._dashes(
            surface, *right, rx, ry, -0.2, math.pi + gap, math.pi + _TAU - gap, self.warm, 0.8
        )
        self._head_squares(surface, frame, left[0], left[1], rx, ry)
        doorway = reach - rx
        bows = _voiced(frame, "violin", self._eight_bars, "phrase", "feature")
        if len(bows):
            age = frame.t - bows["onset"]
            y = _CY + np.clip((60 - bows["midi"]) / 24 * 0.5, -0.6, 0.6)
            # Memory wears away by shortening: each bow contracts toward the doorway's centre
            # over eight bars, at fixed gain, and the window then removes it.
            keep = np.clip(1 - age / self._eight_bars, 0, 1)
            xs = np.stack((-doorway * keep, doorway * keep), axis=-1)
            ys = np.stack((y, y), axis=-1)
            self._stroke(
                surface,
                xs.astype(np.float32),
                ys.astype(np.float32),
                self.warm,
                _mark_weight(age, self._eight_bars),
            )
        glides = _voiced(frame, "ether", 1.5, "side-slip")
        if len(glides):
            age = frame.t - glides["onset"]
            start = (-2.3 + (glides["midi"] % 12) / 12 * 0.8)[:, None]
            x, y = _ellipse(0.0, _CY - 0.3, 0.14, 0.14, 0.0, start, start + 0.7)
            self._stroke(surface, x, y, self.cool, _mark_weight(age, 1.5))


class _UnequalMoons(_Room):
    """Track 2: two unequal dotted rings, fixed in place, that swap diameters on each B section."""

    def _paint(self, surface, frame, arc):
        reg = _register(frame)
        # Each B section (the bridge) swaps the two diameters; the blend turns it over 2 s.
        exchange = _section_blend(frame, lambda s: float(_is_b_section(s)), arc)
        cy = _CY + (reg - 0.5) * 0.12
        centres = ((-0.42, cy - 0.32), (0.42, cy + 0.32))
        # Track 2 Reduced halves the diameter travel: the rings swap less far around one centre.
        radii = _moon_radii(exchange, _REDUCED_HALF if _reduced(frame) else 1.0)
        # Three engraved shells retain the upper opening while the two diameters exchange.
        for (mx, my), radius in zip(centres, radii, strict=True):
            for shell in range(3):
                r0 = radius + 0.04 + shell * 0.045
                self._laminate(
                    surface,
                    mx,
                    my,
                    r0,
                    r0 * 0.9,
                    0.0,
                    -math.pi / 2 + 0.45,
                    1.5 * math.pi - 0.45,
                    0.055,
                )
            for latitude in (-0.45, 0.0, 0.45):
                self._arc(
                    surface,
                    mx,
                    my + latitude * radius,
                    radius * 0.83,
                    radius * 0.15,
                    -0.2,
                    0.15,
                    math.pi - 0.15,
                    self.cool,
                    0.4,
                )
        self._silk(
            surface,
            frame,
            centres[0][0],
            centres[0][1],
            centres[1][0],
            centres[1][1],
            -0.23,
            0.065,
        )
        gap_half = 0.42
        for index, ((cx, y0), r) in enumerate(zip(centres, radii, strict=True)):
            self._dashes(
                surface,
                cx,
                y0,
                r,
                r * 0.9,
                0.0,
                -math.pi / 2 + gap_half,
                -math.pi / 2 + _TAU - gap_half,
                self.warm,
                0.7,
                count=_DOTS,
                duty=_DOT_DUTY,
            )
            # Separate bow arcs remain composed in quiet; each ring keeps its upper quadrant open.
            start = -math.pi / 2 - 1.15 if index == 0 else -math.pi / 2 + 0.45
            stop = start + 0.62
            outer = r + 0.08
            self._arc(surface, cx, y0, outer, outer * 0.9, 0.0, start, stop, self.cool, 0.85)
        keys = _voiced(frame, "keys", 2.5)
        if len(keys):
            age = frame.t - keys["onset"]
            right = keys["midi"] % 2 == 1
            center_x = np.where(right, centres[1][0], centres[0][0])
            center_y = np.where(right, centres[1][1], centres[0][1])
            r = np.where(right, radii[1], radii[0])
            theta = math.pi * (0.15 + 0.7 * (keys["midi"] % 12) / 11)
            self._squares(
                surface,
                (center_x + r * np.cos(theta)).astype(np.float32),
                (center_y + 0.9 * r * np.sin(theta)).astype(np.float32),
                self.warm,
                _mark_weight(age, 2.5),
            )
        glides = _voiced(frame, "ether", 2.0, "side-slip")
        if len(glides):
            age = frame.t - glides["onset"]
            a0, a1 = -math.pi / 2 + 0.5, -math.pi / 2 - 0.5
            p0 = (
                centres[0][0] + radii[0] * math.cos(a0),
                centres[0][1] + 0.9 * radii[0] * math.sin(a0),
            )
            p1 = (
                centres[1][0] + radii[1] * math.cos(a1),
                centres[1][1] + 0.9 * radii[1] * math.sin(a1),
            )
            x, y = _curves(
                np.array([p0], np.float32),
                np.array([[0.0, _CY - 0.5]], np.float32),
                np.array([p1], np.float32),
            )
            self._stroke(surface, x, y, self.cool, float(np.max(_mark_weight(age, 2.0))))
        if _reduced(frame):
            # Reduced redraws the arcs only at violin phrase ends and holds them until the next.
            ref = _latest_phrase_end(frame)
            phrases = _phrase_rows(frame, ref)
            phrases = phrases[phrases["onset"] >= ref - 4 * self._bar_s]
        else:
            ref = frame.t
            phrases = _voiced(frame, "violin", 4 * self._bar_s, "phrase")
        if len(phrases):
            age = ref - phrases["onset"]
            left = phrases["midi"].astype(np.int64) % 2 == 0
            cx = np.where(left, centres[0][0], centres[1][0])[:, None]
            cy = np.where(left, centres[0][1], centres[1][1])[:, None]
            outer = np.where(left, radii[0], radii[1])[:, None] + 0.07
            start = np.where(left, -math.pi / 2 - 0.9, -math.pi / 2 + 0.2)[:, None]
            x, y = _ellipse(cx, cy, outer, outer * 0.9, 0.0, start, start + 0.7)
            self._stroke(surface, x, y, self.warm, _mark_weight(age, 4 * self._bar_s))


class _MissingLanding(_Room):
    """Track 3: a staircase of incomplete rings over a crooked grid, with a two-bar Break gap."""

    def _paint(self, surface, frame, arc):
        reg = _register(frame)
        # Reduced keeps the landings and the Break gap fixed between eight-bar boundaries; the
        # marks below keep the true time.
        moves = _quantized(frame, self._eight_bars)
        landing = min(4.0, _landing(moves))
        gap = _break_gap(frame, self._bar_s)
        hole = _gap_weight(moves.t, gap)
        slant = 0.06 * (reg - 0.5)
        rows = -0.6 + 0.3 * np.arange(5)

        def on_row(y: float, x: float) -> float:
            # Each row is a line through (0, y) with slope slant / 0.9, so its ends lie on it.
            return y + slant * x / 0.9

        for k, y in enumerate(rows):
            if k != 2:
                self._dash_line(surface, -0.9, on_row(y, -0.9), 0.9, on_row(y, 0.9), self.cool, 0.6)
                continue
            # Row 2 keeps its outer spans; the Break gap shortens its centre span toward zero at
            # the same gain instead of dimming it.
            for x0, x1 in ((-0.9, -0.12), (0.12, 0.9)):
                self._dash_line(surface, x0, on_row(y, x0), x1, on_row(y, x1), self.cool, 0.6)
            half = 0.12 * (1.0 - hole)
            if half > 0.0:
                self._dash_line(
                    surface, -half, on_row(y, -half), half, on_row(y, half), self.cool, 0.6
                )
        centres = [(-0.62 + 0.31 * i, -0.6 + 0.3 * i) for i in range(5)]
        # A tent around the continuous landing index sizes the active ring, so the landing glides
        # down the staircase instead of jumping between rings. Gain stays fixed.
        near = [max(0.0, 1.0 - abs(landing - i)) for i in range(5)]
        radii = [0.17 + 0.1 * reg * n for n in near]
        # Each landing is a suspended architectural plate, not another copy of one ellipse.
        for i, ((cx, cy), radius) in enumerate(zip(centres, radii, strict=True)):
            extent = (1 - hole) if i == 2 else 1.0
            if extent <= 0:
                continue
            for layer in range(3):
                self._laminate(
                    surface,
                    cx,
                    cy + layer * 0.035,
                    radius * 1.4,
                    radius * 0.58,
                    -0.3,
                    -0.15,
                    -0.15 + (_TAU - 1.2) * extent,
                    0.095,
                )
            # Crooked support columns stop at each platform; the missing centre remains empty.
            xs = np.array([[cx - radius, cx - radius], [cx + radius, cx + radius]], np.float32)
            ys = np.array([[cy + 0.06, cy + 0.19], [cy + 0.06, cy + 0.19]], np.float32)
            self._stroke(surface, xs, ys, self.cool, 0.4)
        self._silk(surface, frame, -0.92, -0.76, 0.92, 0.65, -0.12, 0.035)
        for i, ((cx, cy), r) in enumerate(zip(centres, radii, strict=True)):
            # The Break gap removes ring 2 by shortening its sweep, not by dimming it.
            sweep = (_TAU - 1.2) * ((1.0 - hole) if i == 2 else 1.0)
            if sweep <= 0.0:
                continue
            start = -math.pi / 4 + 0.6
            self._arc(surface, cx, cy, r, r * 0.5, -0.3, start, start + sweep, self.warm, 0.8)
        keys = _voiced(frame, "keys", 2.0)
        if len(keys):
            age = frame.t - keys["onset"]
            midi = keys["midi"].astype(np.int64)
            x = -0.6 + 0.3 * ((midi // 5) % 5)
            y = rows[midi % 5] + 0.03 * np.sin(keys["midi"])
            self._squares(
                surface,
                x.astype(np.float32),
                y.astype(np.float32),
                self.warm,
                _mark_weight(age, 2.0),
            )
        blips = _voiced(frame, "ether", 1.2, "blip")
        if len(blips):
            age = frame.t - blips["onset"]
            # Blips whose onset falls inside the Break gap avoid ring 2 and its grid row.
            if gap is None:
                in_gap = np.zeros(len(blips), dtype=bool)
            else:
                in_gap = (blips["onset"] >= gap[0]) & (blips["onset"] < gap[1])
            midi = blips["midi"].astype(np.int64)
            target = np.where(in_gap, np.array([0, 1, 3, 4])[midi % 4], midi % 5)
            ends_x = np.array(
                [cx + r for (cx, _), r in zip(centres, radii, strict=True)], np.float32
            )
            ends_y = np.array([cy for _, cy in centres], np.float32)
            self._squares(
                surface, ends_x[target], ends_y[target], self.warm, _mark_weight(age, 1.2)
            )
        features = _voiced(frame, "violin", 2.0, "feature")
        if len(features):
            age = frame.t - features["onset"]
            x0, y0 = centres[0][0], centres[0][1] - radii[0] * 0.5
            x1, y1 = centres[4][0], centres[4][1] - radii[4] * 0.5
            xs = np.array([[x0, x1], [x0, x1]], np.float32)
            ys = np.array([[y0 - 0.025, y1 - 0.025], [y0 + 0.025, y1 + 0.025]], np.float32)
            self._stroke(surface, xs, ys, self.warm, float(np.max(_mark_weight(age, 2.0))))


class _OneOpenSector(_Room):
    """Track 4: an offset wheel with one open wedge; its spokes glide from four cells to seven."""

    def _paint(self, surface, frame, arc):
        reg = _register(frame)
        # The cell count glides between four and seven as a 7/8 B section opens. Spokes move with
        # the blended count, and no key position rounds it. Reduced reads the layout only at
        # eight-bar boundaries, so the count changes in steps there.
        layout_frame = _quantized(frame, self._eight_bars)
        layout = _section_blend(layout_frame, _seven_eight, 4.0)
        cx, cy = 0.06, _CY + 0.02
        radius = 0.46 + 0.14 * reg
        wedge_mid, wedge_half = -math.pi / 4, 0.9
        closed = _TAU - 2 * wedge_half
        for depth in range(4):
            r0 = radius + 0.055 * depth
            self._laminate(
                surface,
                cx,
                cy,
                r0,
                r0 * 0.9,
                0.0,
                wedge_mid + wedge_half,
                wedge_mid + _TAU - wedge_half,
                0.045,
            )
        # Curved iris vanes inherit the continuously changing four/seven-cell layout.
        for blade in range(7):
            growth = float(np.clip(layout - blade, 0, 1))
            if growth <= 0:
                continue
            theta0 = wedge_mid + wedge_half + (blade + 0.5) * closed / (layout + 0.5)
            q = self._mesh_t * growth
            r0 = radius * (0.35 + 0.7 * q)
            theta0 = theta0 + 0.45 * np.sin(math.pi * q)
            self._stroke(
                surface,
                cx + r0 * np.cos(theta0),
                cy + 0.9 * r0 * np.sin(theta0),
                self.cool,
                0.6,
            )
        self._silk(surface, frame, -0.8, 0.58, 0.78, 0.49, 0.13, 0.035)
        self._dashes(
            surface,
            cx,
            cy,
            radius,
            radius * 0.9,
            0.0,
            wedge_mid + wedge_half,
            wedge_mid + _TAU - wedge_half,
            self.warm,
            0.8,
        )
        # Spokes sit on a pitch of closed / (count + 0.5), starting half a pitch past the wedge's
        # edge, so every spoke, even one still growing, stays inside the closed arc. A spoke's
        # length grows with the count, so cells appear by extension at a fixed gain.
        spokes = np.arange(7, dtype=np.float32)
        grown = np.clip(layout - spokes, 0.0, 1.0)
        pitch = closed / (layout + 0.5)
        theta = wedge_mid + wedge_half + (spokes + 0.5) * pitch
        reach = 0.8 + 0.18 * grown
        x0 = cx + 0.8 * radius * np.cos(theta)
        x1 = cx + reach * radius * np.cos(theta)
        y0 = cy + 0.8 * radius * 0.9 * np.sin(theta)
        y1 = cy + reach * radius * 0.9 * np.sin(theta)
        weight = np.where(grown > 0.0, 0.4, 0.0).astype(np.float32)
        self._layer.fill(0)
        segments(surface, self._layer, x0, y0, x1, y1, weight)
        surface.add(self._layer, self.warm)
        keys = _voiced(frame, "keys", 3.0, "head")
        if len(keys):
            age = frame.t - keys["onset"]
            # Keys sit on the twelve pitch classes of the wheel, whatever the cell count is.
            theta = _TAU * (keys["midi"] % 12) / 12
            self._squares(
                surface,
                (cx + 0.92 * radius * np.cos(theta)).astype(np.float32),
                (cy + 0.92 * radius * 0.9 * np.sin(theta)).astype(np.float32),
                self.warm,
                _mark_weight(age, 3.0),
            )
        inner = _voiced(frame, "ether", 2.0, "side-slip")
        if len(inner):
            age = frame.t - inner["onset"]
            self._arc(
                surface,
                cx,
                cy,
                0.6 * radius,
                0.54 * radius,
                0.0,
                math.pi - 0.5,
                math.pi + 0.5,
                self.cool,
                float(np.max(_mark_weight(age, 2.0))),
            )
        ribbons = _voiced(frame, "violin", 3.0, "head", "feature")
        if len(ribbons):
            age = frame.t - ribbons["onset"]
            start = (0.9 + (ribbons["midi"].astype(np.int64) % 12) / 12 * 1.2)[:, None]
            scale = _REDUCED_HALF if _reduced(frame) else 1.0
            span = _ribbon_span(ribbons["gate"], scale)[:, None]
            outer = radius + 0.08
            x, y = _ellipse(cx, cy, outer, outer * 0.9, 0.0, start, start + span)
            self._stroke(surface, x, y, self.warm, _mark_weight(age, 3.0))


# The folded return's depth runs linearly from _FOLD_BASE at _FOLD_SHORT_S to _FOLD_BASE +
# _FOLD_SPAN at _FOLD_LONG_S, measured in seconds of violin phrase gate.
_FOLD_BASE = 0.12
_FOLD_SPAN = 0.16
_FOLD_SHORT_S = 0.5
_FOLD_LONG_S = 3.0
_FOLD_DEFAULT_S = 1.5
# Full crossfades between consecutive phrase lengths over this span after each onset, so the
# fold moves instead of stepping.
_PHRASE_BLEND_S = 0.6


def _phrase_rows(frame: Frame, ref_t: float) -> np.ndarray:
    """Return the violin phrase notes that started at or before ref_t, in onset order.

    These are score geometry, so they are read at every energy. `_voiced` drops notes at zero
    energy, which is why the folded return does not use it.

    Args:
        frame: Current frame; a missing score or violin part yields no rows.
        ref_t: Movement second; later onsets are excluded.

    Returns:
        A read-only NOTE array, possibly empty.
    """
    if frame.score is None:
        return _NO_NOTES
    notes = frame.score.notes.get("violin", _NO_NOTES)
    notes = notes[notes["onset"] <= ref_t]
    return notes[_is_voice(frame, notes, "phrase")]


def _fold_depth_for(length: float) -> float:
    """Return the fold depth for one phrase length, linear between the short and long gates.

    Args:
        length: Phrase gate in seconds.

    Returns:
        Depth in scene units, from _FOLD_BASE up to _FOLD_BASE + _FOLD_SPAN.
    """
    x = float(np.clip((length - _FOLD_SHORT_S) / (_FOLD_LONG_S - _FOLD_SHORT_S), 0.0, 1.0))
    return _FOLD_BASE + _FOLD_SPAN * x


def _fold_depth(frame: Frame) -> float:
    """Return the folded return's depth in scene units, set by the violin phrase lengths.

    Full follows the gate of the latest phrase note, crossfading from the previous phrase over
    `_PHRASE_BLEND_S` after each onset. Reduced halves that depth and changes only at phrase
    onsets, as the scene's motion copy asks. Still arrives already moved to the section's entry
    instant (see `_scored_frame`), so the fold holds the depth it entered with. Section
    intensity and note velocity are never read, so Stage's energy scaling cannot move the fold.

    Args:
        frame: Current frame. Without a score the depth is the default phrase length's.

    Returns:
        Depth in scene units, halved at Reduced energy.
    """
    if frame.score is None:
        return _fold_depth_for(_FOLD_DEFAULT_S)
    if 0.0 < frame.energy < 1.0:
        rows = _phrase_rows(frame, frame.t)
        length = float(rows["gate"][-1]) if len(rows) else _FOLD_DEFAULT_S
        return 0.5 * _fold_depth_for(length)
    ref = frame.t
    rows = _phrase_rows(frame, ref)
    if not len(rows):
        return _fold_depth_for(_FOLD_DEFAULT_S)
    length = float(rows["gate"][-1])
    if len(rows) > 1:
        previous = float(rows["gate"][-2])
        onset = float(rows["onset"][-1])
        ramp = float(smoothstep(onset, onset + _PHRASE_BLEND_S, ref))
        length = previous + (length - previous) * ramp
    return _fold_depth_for(length)


class _FoldedReturn(_Room):
    """Track 5: a broad fold inside an open ring, with bow seams that shorten over eight bars.

    The fold's depth follows the violin phrase lengths (see `_fold_depth`), not section intensity.
    """

    def _paint(self, surface, frame, arc):
        reg = _register(frame)
        depth = _fold_depth(frame)
        cy = _CY + (reg - 0.5) * 0.12
        self._dashes(
            surface,
            0.0,
            cy,
            0.62,
            0.52,
            0.0,
            math.pi / 2 + 0.6,
            math.pi / 2 + _TAU - 0.6,
            self.warm,
            0.6,
        )

        def top(x):
            return cy - 0.12 + depth * 2 * np.abs(x)

        xs = np.linspace(-0.5, 0.5, 33, dtype=np.float32)
        edges = np.stack((top(xs), top(xs) + 0.16)).astype(np.float32)
        self._stroke(surface, np.stack((xs, xs)), edges, self.cool, 0.8)
        # A nested pleated canopy carries return memory in depth, not only a two-line V.
        for layer in range(4):
            xx = self._mesh_t * 1.65 - 0.825
            yy = cy - 0.18 + depth * 1.9 * np.abs(xx) + layer * 0.07
            yy = yy + 0.035 * np.sin(xx * 11 + layer * 0.65)
            self._stroke(surface, xx, yy, self.cool, 0.6)
        for crease in np.linspace(-0.78, 0.78, 13):
            yy = cy - 0.18 + depth * 1.9 * abs(crease)
            self._stroke(
                surface,
                np.array([[crease, crease + 0.035]], np.float32),
                np.array([[yy, yy + 0.22]], np.float32),
                self.warm,
                0.4,
            )
        for shell in range(3):
            self._laminate(
                surface,
                0,
                cy,
                0.68 + shell * 0.055,
                0.58 + shell * 0.04,
                0,
                math.pi / 2 + 0.6,
                math.pi / 2 + _TAU - 0.6,
                0.045,
            )
        self._silk(surface, frame, -0.83, 0.55, 0.83, 0.55, -0.2 - depth, 0.075)
        keys = _voiced(frame, "keys", self._bar_s)
        if len(keys):
            age = frame.t - keys["onset"]
            x = -0.45 + 0.9 * (keys["midi"].astype(np.int64) % 12) / 11
            self._squares(
                surface,
                x.astype(np.float32),
                top(x).astype(np.float32),
                self.warm,
                _mark_weight(age, self._bar_s),
            )
        seams = _voiced(frame, "violin", self._eight_bars, "phrase")
        if len(seams):
            age = frame.t - seams["onset"]
            x = -0.45 + 0.9 * (seams["midi"].astype(np.int64) % 12) / 11
            # A seam shortens from its top at fixed gain until the eight-bar window drops it.
            keep = np.clip(1 - age / self._eight_bars, 0, 1)
            top_y = top(x) + 0.03
            xs = np.stack((x, x), axis=-1)
            ys = np.stack((top_y, top_y + 0.10 * keep), axis=-1)
            self._stroke(
                surface,
                xs.astype(np.float32),
                ys.astype(np.float32),
                self.warm,
                _mark_weight(age, self._eight_bars),
            )
        inner = _voiced(frame, "ether", 3.0, "feature")
        if len(inner):
            age = frame.t - inner["onset"]
            self._dashes(
                surface,
                0.0,
                cy,
                0.32,
                0.3,
                0.0,
                0.6 * math.pi,
                1.6 * math.pi,
                self.cool,
                float(np.max(_mark_weight(age, 3.0))),
                count=6,
                duty=0.5,
            )


class _UnclosedHorizon(_Room):
    """Track 6: ellipses widen to Coda second 17; the held bow arc extends through the Coda."""

    def _coda_start(self) -> float:
        """Return the Coda's start: the movement's length less its free 18-second Coda."""
        return self.movement.duration_s - _CODA_S

    def _still_time(self, frame: Frame) -> float:
        """Return Coda start once the Coda has begun, so its ellipses and bow freeze at entry.

        Args:
            frame: Current frame.

        Returns:
            Coda start when the frame is in the Coda, otherwise the section-entry instant.
        """
        coda = self._coda_start()
        return coda if frame.t >= coda else super()._still_time(frame)

    def _paint(self, surface, frame, arc):
        reg = _register(frame)
        coda = self._coda_start()
        stop = coda + _CODA_TRAVEL_END_S
        begin = _final_section_start(frame, coda)
        widen = _coda_widen(frame, begin, stop)
        rx, ry, gap = 0.26 + 0.06 * widen, 0.42 + 0.1 * widen, 0.7
        centres = ((-0.42, _CY), (0.42, _CY))
        # Recall track 1's portals as a receding colonnade; the final widening opens the sky.
        for depth in range(4):
            scale = 1 - depth * 0.14
            for cx, cy in centres:
                self._laminate(
                    surface,
                    cx * scale,
                    cy - depth * 0.055,
                    (rx + 0.11) * scale,
                    (ry + 0.16) * scale,
                    0,
                    -math.pi / 2 + gap,
                    1.5 * math.pi - gap,
                    0.055,
                )
        for line in range(5):
            yy = 0.66 + line * 0.042
            self._silk(
                surface,
                frame,
                -1.1,
                yy,
                1.1,
                yy,
                -0.06 - 0.035 * widen,
                0.012,
            )
        for cx, cy in centres:
            self._dashes(
                surface,
                cx,
                cy,
                rx,
                ry,
                0.0,
                -math.pi / 2 + gap,
                1.5 * math.pi - gap,
                self.warm,
                0.8,
                count=24,
                duty=0.6,
            )
        self._head_squares(surface, frame, centres[0][0], centres[0][1], rx, ry)
        horizon = 0.62 + (reg - 0.5) * 0.08
        xs = np.array([[-0.95, 0.95], [-0.95, 0.95]], np.float32)
        ys = np.array([[horizon, horizon], [horizon + 0.03, horizon + 0.03]], np.float32)
        self._stroke(surface, xs, ys, self.cool, 0.6)
        glides = _voiced(frame, "ether", 2.0, "side-slip")
        if len(glides):
            age = frame.t - glides["onset"]
            x, y = _curves(
                np.array([[-0.35, -0.62]], np.float32),
                np.array([[0.0, -0.5]], np.float32),
                np.array([[0.35, -0.25]], np.float32),
            )
            self._stroke(surface, x, y, self.cool, float(np.max(_mark_weight(age, 2.0))))
        phrases = _voiced(frame, "violin", 4 * self._bar_s, "phrase")
        if len(phrases):
            age = frame.t - phrases["onset"]
            yv = _CY + np.clip((60 - phrases["midi"]) / 24 * 0.4, -0.5, 0.5)
            n = len(yv)
            x, y = _curves(
                np.stack((np.full(n, -0.5), yv), axis=-1).astype(np.float32),
                np.stack((np.zeros(n), yv - 0.15), axis=-1).astype(np.float32),
                np.stack((np.full(n, 0.5), yv), axis=-1).astype(np.float32),
            )
            self._stroke(surface, x, y, self.warm, _mark_weight(age, 4 * self._bar_s))
        # The held bow arc is the latest completed violin feature, drawn at fixed gain once its
        # note has ended. The Coda extends the bow from the arc's end along `_bow_extension`.
        if len(_completed_feature(frame)):
            x, y = _curves(
                np.array([_FEATURE_START], np.float32),
                np.array([_FEATURE_CTRL], np.float32),
                np.array([_BOW_START], np.float32),
            )
            self._stroke(surface, x, y, self.warm, float(_MARK))
        p = _bow_progress(frame, coda)
        if p > 0.0:
            start, control, tip = _bow_extension(p).astype(np.float32)
            x, y = _curves(start[None], control[None], tip[None])
            self._stroke(surface, x, y, self.warm, float(_MARK))


# Quiet Machinery A-04, *Soft Ground Overhead*, chapters: B-04 paired with V-01
# Coupon Seance House Visuals. June Orbit and Lena Memory paint twelve microscope
# slides in the saturated six-colour palette each track doc names (background,
# midground, primary, secondary, accent, highlight): living blobs eating living
# globs, one large event per scene, rapid geometry motion that never flashes.
# Picture time (tau) drives the swimming; the score places fixed-gain marks and
# section names trigger each scene's large event. Still holds the section-entry
# instant through _Room; Reduced inherits Stage's slowed picture clock.
_MICROBE_DEFAULT = ("#0d0221", "#3a0ca3", "#ff3c8e", "#2ec4b6", "#ffd23f", "#c6ff4d")
_BLOB_T = np.linspace(0, _TAU, 49, dtype=np.float32)


class _Microbe(_Room):
    """Share the six-colour palette, field, blob and mark machinery across slides."""

    def __init__(self, movement: Movement):
        super().__init__(movement)
        palette = (tuple(movement.palette) + _MICROBE_DEFAULT)[:6]
        self.bg, self.mid = linear(palette[0]), linear(palette[1])
        self.cols = [linear(c) for c in palette[2:6]]
        self.primary, self.secondary, self.accent, self.highlight = self.cols
        rng = np.random.default_rng(movement.seed ^ 0xA04)
        self._field_pts = rng.uniform(0, 1, (96, 3)).astype(np.float32)
        self._swarm = rng.uniform(0, 1, (40, 4)).astype(np.float32)

    def _sec(self, frame: Frame) -> tuple[str, float]:
        """Return the current section name and its local progress in 0..1."""
        section = frame.section
        if section is None:
            return "", float(np.clip(frame.progress, 0, 1))
        span = max(section.end_s - section.start_s, 1e-6)
        return section.name, float(np.clip((frame.t - section.start_s) / span, 0, 1))

    def _field(self, surface, frame: Frame) -> None:
        """Paint the midground water, microscope ring and drifting multicolour specks."""
        self._glow(surface, self.mid, 0.55, radius=1.15)
        surface.add(ring(surface, 0.0, 0.0, 0.92, 0.012, soft=0.006), self.secondary, 0.35)
        half = surface.half_w
        pts = self._field_pts
        x = ((pts[:, 0] * 2 - 1) * half + 0.05 * np.sin(frame.tau * 0.7 + pts[:, 2] * _TAU)) % (
            2 * half
        ) - half
        y = ((pts[:, 1] * 2 - 1) + frame.tau * 0.03 * (0.5 + pts[:, 2])) % 2 - 1
        for i, color in enumerate(self.cols):
            mask = np.arange(len(pts)) % len(self.cols) == i
            self._detail.fill(0)
            points(
                surface, self._detail, x[mask].astype(np.float32), y[mask].astype(np.float32), 0.35
            )
            surface.add(self._detail, color, 0.8)

    def _marks_qm(self, surface, frame: Frame) -> None:
        """Place fixed-gain specks for recent marimba, vibraphone and wind notes."""
        if frame.score is None:
            return
        half = surface.half_w
        for part, color in (
            ("marimba", self.accent),
            ("vibraphone", self.highlight),
            ("flute", self.secondary),
            ("clarinet", self.primary),
        ):
            notes = _recent(frame, part, 2.5)
            if not len(notes):
                continue
            age = frame.t - notes["onset"]
            x = ((notes["midi"] % 12) / 12 * 2 - 1) * half * 0.85
            y = 0.75 - np.clip((notes["midi"] - 45) / 45, 0, 1) * 1.5 + age * 0.08
            self._detail.fill(0)
            points(
                surface,
                self._detail,
                x.astype(np.float32),
                y.astype(np.float32),
                (0.55 * np.sin(np.pi * np.clip(age / 2.5, 0, 1))).astype(np.float32),
            )
            surface.add(self._detail, color, 0.9)

    def _blob(self, surface, cx, cy, r, color, phase, weight=1.3, squash=0.82, wobble=0.16):
        """Stroke one wobbling amoeba outline; phase animates the pseudopods."""
        theta = _BLOB_T
        radius = r * (
            1 + wobble * np.sin(3 * theta + phase) + 0.08 * np.sin(5 * theta - phase * 1.7)
        )
        x = (cx + radius * np.cos(theta)).astype(np.float32)
        y = (cy + radius * squash * np.sin(theta)).astype(np.float32)
        self._layer.fill(0)
        lines(surface, self._layer, x, y, weight, closed=True)
        surface.add(self._layer, color, 0.95)

    def _cell(self, surface, cx, cy, r, color, phase, nucleus=None):
        """Paint one living cell: wobbling outline, nucleus and a vacuole ring."""
        surface.add(disc(surface, cx, cy, r * 0.92, soft=0.03), color, 0.16)
        self._blob(surface, cx, cy, r, color, phase)
        surface.add(
            disc(surface, cx, cy, r * 0.3, soft=0.02),
            self.accent if nucleus is None else nucleus,
            0.55,
        )
        surface.add(
            ring(surface, cx + r * 0.35, cy - r * 0.25, r * 0.22, 0.008, soft=0.005),
            self.highlight,
            0.6,
        )

    def _cilia(self, surface, cx, cy, r, phase, color, count=18, length=0.05):
        """Stroke a beating cilia fringe around a body."""
        theta = np.arange(count, dtype=np.float32) / count * _TAU
        beat = 1 + 0.35 * np.sin(phase + theta * 3)
        x0, y0 = cx + r * np.cos(theta), cy + r * 0.82 * np.sin(theta)
        x1 = cx + (r + length * beat) * np.cos(theta)
        y1 = cy + (r + length * beat) * 0.82 * np.sin(theta)
        self._layer.fill(0)
        segments(surface, self._layer, x0, y0, x1, y1, 0.7)
        surface.add(self._layer, color, 0.8)

    def _line(self, surface, x, y, color, weight=0.8):
        self._stroke(
            surface,
            np.asarray(x, dtype=np.float32),
            np.asarray(y, dtype=np.float32),
            color,
            weight,
        )

    def _paint(self, surface: Surface, frame: Frame, arc: float) -> None:
        raise NotImplementedError


class _AmoebaNoon(_Microbe):
    """Three magenta amoebae circle a yellow glob; one engulfs it in A3, grid sinks."""

    def _paint(self, surface, frame, arc):
        self._field(surface, frame)
        name, p = self._sec(frame)
        sink = 0.22 * p if name == "Outro" else 0.0
        half = surface.half_w
        for i in range(-4, 5):
            x = i * half / 4
            self._line(surface, [x, x + 0.18], [-1 + sink, 1 + sink], self.secondary, 0.28)
            y = i / 4 + sink
            self._line(surface, [-half, half], [y, y - 0.1], self.mid, 0.5)
        engulf = p if name == "A3" else (1.0 if name == "Outro" else 0.0)
        glob_r = 0.13 * (1 - 0.75 * engulf)
        surface.add(disc(surface, 0.05, -0.02 + sink, glob_r, soft=0.02), self.accent, 0.75)
        for i in range(3):
            angle = frame.tau * 0.55 + i * _TAU / 3
            orbit = 0.42 - (0.3 * engulf if i == 0 else 0.0)
            cx = 0.05 + orbit * math.cos(angle) * 1.25
            cy = -0.02 + sink + orbit * math.sin(angle) * 0.8
            r = 0.17 + (0.07 * engulf if i == 0 else 0.0)
            self._line(surface, [cx, 0.05], [cy, -0.02 + sink], self.secondary, 0.5)
            self._cell(surface, cx, cy, r, self.primary, frame.tau * 2.2 + i * 2.1)
            self._cilia(surface, cx, cy, r, frame.tau * 6 + i, self.highlight, 14, 0.035)
        self._marks_qm(surface, frame)


class _RotiferRope(_Microbe):
    """A coral rotifer climbs a filament, crown wheels pulling vortex threads in."""

    def _paint(self, surface, frame, arc):
        self._field(surface, frame)
        name, p = self._sec(frame)
        climb = 0.62 - 1.05 * float(np.clip(arc, 0, 1)) - (0.12 * p if name == "B" else 0.0)
        ys = np.linspace(-1, 1, 33, dtype=np.float32)
        xs = (0.06 * np.sin(ys * 4 + frame.tau * 1.3)).astype(np.float32)
        self._line(surface, xs, ys, self.secondary, 1.0)
        cx = float(0.06 * math.sin(climb * 4 + frame.tau * 1.3))
        for side in (-1, 1):
            wx, wy = cx + side * 0.13, climb - 0.17
            surface.add(ring(surface, wx, wy, 0.09, 0.01, soft=0.005), self.accent, 0.8)
            theta = np.arange(8, dtype=np.float32) / 8 * _TAU + frame.tau * 3.2 * side
            self._layer.fill(0)
            segments(
                surface,
                self._layer,
                np.full(8, wx, np.float32),
                np.full(8, wy, np.float32),
                (wx + 0.09 * np.cos(theta)).astype(np.float32),
                (wy + 0.09 * np.sin(theta)).astype(np.float32),
                0.7,
            )
            surface.add(self._layer, self.highlight, 0.8)
            # Vortex thread spiralling into the crown.
            t = np.linspace(0, 1, 33, dtype=np.float32)
            spiral = t * 5 + frame.tau * 2.4
            self._line(
                surface,
                wx + side * (0.45 * (1 - t)) + 0.05 * np.sin(spiral),
                wy - 0.35 * (1 - t) + 0.04 * np.cos(spiral),
                self.secondary,
                0.7,
            )
        self._cell(surface, cx, climb + 0.08, 0.19, self.primary, frame.tau * 2.6)
        self._cilia(surface, cx, climb + 0.08, 0.19, frame.tau * 7, self.accent, 16, 0.04)
        self._marks_qm(surface, frame)


class _VolvoxBells(_Microbe):
    """A green volvox colony orbits, jumps opposite for B, splits open in the Solo."""

    def _paint(self, surface, frame, arc):
        self._field(surface, frame)
        name, p = self._sec(frame)
        flip = 1.0 if name == "B" else 0.0
        angle = frame.tau * 0.45 + flip * math.pi
        cx, cy = 0.38 * math.cos(angle), 0.3 * math.sin(angle)
        # Orbit trace.
        theta = _BLOB_T
        self._line(surface, 0.38 * np.cos(theta), 0.3 * np.sin(theta), self.secondary, 0.45)
        split = p if name == "Solo" else (0.6 if name in ("A3", "Coda") else 0.0)
        surface.add(ring(surface, cx, cy, 0.34, 0.014, soft=0.006), self.primary, 0.85)
        dots = np.arange(28, dtype=np.float32) / 28 * _TAU + frame.tau * 0.8
        self._detail.fill(0)
        points(
            surface,
            self._detail,
            (cx + 0.34 * np.cos(dots)).astype(np.float32),
            (cy + 0.34 * np.sin(dots)).astype(np.float32),
            0.5,
        )
        surface.add(self._detail, self.highlight, 0.9)
        for i in range(4):
            a = frame.tau * (0.9 + 0.2 * i) + i * _TAU / 4
            reach = 0.16 + 0.42 * split
            dx, dy = cx + reach * math.cos(a), cy + reach * 0.8 * math.sin(a)
            self._cell(surface, dx, dy, 0.1, self.cols[i % len(self.cols)], frame.tau * 2 + i)
        self._marks_qm(surface, frame)


class _ParameciaPocket(_Microbe):
    """Orange paramecia file across purple water; a pink hunter strikes in the Solo."""

    def _paint(self, surface, frame, arc):
        self._field(surface, frame)
        name, p = self._sec(frame)
        half = surface.half_w
        for i in range(6):
            x = ((i / 6 * 2 + frame.tau * 0.14) % 2.4) - 1.2
            cx = x * half * 0.92
            cy = -0.35 + 0.14 * i + 0.05 * math.sin(frame.tau * 2.4 + i * 1.7)
            eaten = name == "Solo" and i == 5
            r = 0.15 * (1 - 0.8 * p) if eaten else 0.15
            if r > 0.02:
                self._cell(surface, cx, cy, r, self.primary, frame.tau * 3 + i, self.accent)
                self._cilia(surface, cx, cy, r, frame.tau * 8 + i, self.secondary, 16, 0.04)
            # Cilia ripple trailing behind.
            t = np.linspace(0, 1, 17, dtype=np.float32)
            self._line(
                surface,
                cx - 0.15 - 0.35 * t,
                cy + 0.05 * np.sin(t * 9 - frame.tau * 6 + i),
                self.secondary,
                0.55,
            )
        if name in ("Solo", "A3", "Coda"):
            hp = p if name == "Solo" else 1.0
            hx = half * (1.05 - 0.75 * hp)
            hy = 0.35 - 0.25 * hp
            self._cell(surface, hx, hy, 0.2, self.highlight, frame.tau * 3.4, self.primary)
            self._cilia(surface, hx, hy, 0.2, frame.tau * 9, self.accent, 18, 0.05)
        self._marks_qm(surface, frame)


class _EuglenaUpdraft(_Microbe):
    """Green euglena swarm rises through a falling grid toward a column of light."""

    def _paint(self, surface, frame, arc):
        self._field(surface, frame)
        half = surface.half_w
        # Light column.
        column = np.exp(-((surface.u / 0.34) ** 2)) * np.clip(1 - (surface.v + 1) / 1.5, 0, 1)
        surface.add(column.astype(np.float32), self.highlight, 0.4)
        # Falling crooked grid.
        fall = (frame.tau * 0.22) % 0.34
        for i in range(7):
            y = -1.05 + i * 0.34 + fall
            self._line(surface, [-half, half], [y, y + 0.07], self.secondary, 0.35)
        for i in range(-3, 4):
            self._line(surface, [i * half / 3, i * half / 3 + 0.12], [-1, 1], self.mid, 0.6)
        swarm = self._swarm
        for i in range(30):
            x = (swarm[i, 0] * 2 - 1) * half * 0.8 + 0.08 * math.sin(frame.tau * 2.6 + i)
            y = 1.05 - ((swarm[i, 1] * 2 + frame.tau * (0.16 + 0.1 * swarm[i, 2])) % 2.1)
            color = self.cols[i % len(self.cols)]
            self._blob(surface, x, y, 0.055, color, frame.tau * 4 + i, 1.0, squash=1.7)
            surface.add(disc(surface, x, y - 0.05, 0.018, soft=0.008), self.accent, 0.8)
        # Sinking cysts against the rise.
        for i in range(6):
            x = (swarm[30 + i, 0] * 2 - 1) * half * 0.7
            y = -1.05 + ((swarm[30 + i, 1] * 2 + frame.tau * 0.1) % 2.1)
            self._cell(surface, x, y, 0.07, self.secondary, frame.tau * 2 + i)
        self._marks_qm(surface, frame)


class _PhageEngine(_Microbe):
    """Turquoise phages ring a pink bacterium, crack it, and burst it open in A3."""

    def _paint(self, surface, frame, arc):
        self._field(surface, frame)
        name, p = self._sec(frame)
        burst = p if name == "A3" else (1.0 if name == "Coda" else 0.0)
        hull_r = 0.34 * (1 - 0.35 * burst) + 0.02 * math.sin(frame.tau * 3)
        surface.add(disc(surface, 0, 0, hull_r, soft=0.03), self.secondary, 0.3)
        self._blob(surface, 0, 0, hull_r, self.secondary, frame.tau * 1.6, 1.6, squash=0.92)
        surface.add(disc(surface, 0, 0, 0.1, soft=0.02), self.highlight, 0.5)
        if name in ("Feature", "B2", "A3", "Coda"):
            crack_p = p if name == "Feature" else 1.0
            t = np.linspace(0, crack_p, 17, dtype=np.float32)
            self._line(
                surface,
                -hull_r + 2 * hull_r * t,
                0.12 * np.sin(t * 11) * (1 - t),
                self.accent,
                1.1,
            )
        ring_r = 0.52 - 0.1 * float(np.clip(arc, 0, 1)) + 0.55 * burst
        for i in range(14):
            a = i * _TAU / 14 + frame.tau * 0.35
            hx, hy = ring_r * math.cos(a), ring_r * 0.88 * math.sin(a)
            self._layer.fill(0)
            segments(
                surface,
                self._layer,
                np.array([hx], np.float32),
                np.array([hy], np.float32),
                np.array([hx * 0.82], np.float32),
                np.array([hy * 0.82], np.float32),
                0.9,
            )
            surface.add(self._layer, self.accent, 0.85)
            surface.add(
                disc(surface, hx, hy, 0.045, soft=0.012), self.cols[i % len(self.cols)], 0.85
            )
        if burst > 0:
            for k in range(3):
                surface.add(
                    ring(surface, 0, 0, 0.15 + 0.55 * burst + 0.12 * k, 0.01, soft=0.006),
                    self.cols[k % len(self.cols)],
                    0.55 * (1 - burst * 0.5),
                )
        self._marks_qm(surface, frame)


class _DiatomStatic(_Microbe):
    """Golden diatom discs and needles glide diagonally through violet grit."""

    def _paint(self, surface, frame, arc):
        self._field(surface, frame)
        half = surface.half_w
        swarm = self._swarm
        for i in range(16):
            glide = (swarm[i, 0] + frame.tau * 0.05 * (0.6 + swarm[i, 2])) % 1.3
            x = (glide * 2 - 1.15) * half
            y = (swarm[i, 1] * 2 - 1) * 0.82 - (glide - 0.5) * 0.35
            color = self.cols[i % len(self.cols)]
            if i % 2 == 0:
                surface.add(ring(surface, x, y, 0.11, 0.014, soft=0.006), color, 0.85)
                surface.add(ring(surface, x, y, 0.055, 0.01, soft=0.005), self.accent, 0.8)
                theta = np.arange(10, dtype=np.float32) / 10 * _TAU + frame.tau
                self._layer.fill(0)
                segments(
                    surface,
                    self._layer,
                    np.full(10, x, np.float32),
                    np.full(10, y, np.float32),
                    (x + 0.11 * np.cos(theta)).astype(np.float32),
                    (y + 0.11 * np.sin(theta)).astype(np.float32),
                    0.6,
                )
                surface.add(self._layer, color, 0.7)
            else:
                angle = -0.6 + 0.25 * math.sin(frame.tau * 1.8 + i)
                dx, dy = 0.2 * math.cos(angle), 0.2 * math.sin(angle)
                self._line(surface, [x - dx, x + dx], [y - dy, y + dy], color, 1.4)
                self._line(
                    surface,
                    [x - dx * 0.6, x + dx * 0.6],
                    [y - dy * 0.6, y + dy * 0.6],
                    self.highlight,
                    0.7,
                )
        # Static grit, re-scattered by picture time.
        grit = self._field_pts
        gx = ((grit[:, 0] * 2 - 1) * half + 0.03 * np.sin(frame.tau * 9 + grit[:, 2] * 40)) % (
            2 * half
        ) - half
        gy = (grit[:, 1] * 2 - 1) + 0.02 * np.cos(frame.tau * 11 + grit[:, 2] * 31)
        self._detail.fill(0)
        points(surface, self._detail, gx.astype(np.float32), gy.astype(np.float32), 0.3)
        surface.add(self._detail, self.accent, 0.75)
        self._marks_qm(surface, frame)


class _TardigradeSeven(_Microbe):
    """An orange tardigrade walks a teal moss leaf; a nematode wrestles it in A3."""

    def _paint(self, surface, frame, arc):
        self._field(surface, frame)
        name, p = self._sec(frame)
        half = surface.half_w
        # Moss leaf.
        leaf = np.clip((surface.v - 0.42) / 0.1, 0, 1) * np.clip(1 - (surface.v - 0.42) / 0.8, 0, 1)
        surface.add(leaf.astype(np.float32), self.secondary, 0.35)
        self._line(surface, [-half, half], [0.42, 0.36], self.accent, 0.8)
        walk = ((frame.tau * 0.07) % 1.6) - 0.8
        cx, cy = walk * half, 0.22 + 0.035 * math.sin(frame.tau * 4.4)
        # Violet footprints behind.
        for i in range(9):
            fx = cx - 0.12 * (i + 1)
            surface.add(
                disc(surface, fx, 0.44 + 0.03 * (i % 2), 0.035, soft=0.012),
                self.cols[i % len(self.cols)],
                0.55,
            )
        # Plump segmented body and eight stepping legs.
        for seg in range(4):
            sx = cx - 0.16 + seg * 0.11
            self._cell(surface, sx, cy, 0.115, self.primary, frame.tau * 3 + seg, self.highlight)
        for leg in range(8):
            lx = cx - 0.18 + (leg // 2) * 0.12
            step = 0.05 * math.sin(frame.tau * 7 + leg * 1.6)
            self._line(surface, [lx, lx + step], [cy + 0.08, cy + 0.24], self.accent, 1.0)
            self._line(surface, [lx, lx - step], [cy - 0.08, cy - 0.2], self.secondary, 0.7)
        # Nematode coil, striking across the leaf in A3.
        strike = p if name == "A3" else 0.0
        t = np.linspace(0, 1, 41, dtype=np.float32)
        nx = cx + 0.55 - 0.45 * strike + 0.28 * np.cos(t * 9 + frame.tau * 2.2) * (1 - t * 0.5)
        ny = 0.3 + 0.22 * np.sin(t * 9 + frame.tau * 2.2) - 0.1 * strike * t
        self._line(surface, nx, ny, self.highlight, 1.2)
        self._marks_qm(surface, frame)


class _ConjugationLight(_Microbe):
    """Two pink ciliates circle, join by a bridge in the Solo, and trade beads."""

    def _paint(self, surface, frame, arc):
        self._field(surface, frame)
        name, p = self._sec(frame)
        join = p if name == "Solo" else 0.0
        angle = frame.tau * 0.5
        reach = 0.42 - 0.14 * join
        centers = []
        for i in range(2):
            a = angle + i * math.pi
            cx, cy = reach * math.cos(a) * 1.2, reach * math.sin(a) * 0.85
            centers.append((cx, cy))
            # Braided orbit trace.
            theta = np.linspace(a - 2.2, a, 33, dtype=np.float32)
            self._line(
                surface,
                reach * 1.2 * np.cos(theta),
                reach * 0.85 * np.sin(theta),
                self.cols[(i + 1) % len(self.cols)],
                0.7,
            )
            self._cell(surface, cx, cy, 0.19, self.primary, frame.tau * 2.8 + i * 3)
            self._cilia(surface, cx, cy, 0.19, frame.tau * 7 + i, self.secondary, 18, 0.045)
        surface.add(ring(surface, 0, 0, 0.62, 0.01, squash=0.72, soft=0.006), self.accent, 0.4)
        if join > 0:
            (x0, y0), (x1, y1) = centers
            self._line(surface, [x0, x1], [y0, y1], self.highlight, 1.6 * join)
            for k in range(5):
                bead_t = (k / 5 + frame.tau * 0.22) % 1
                bx, by = x0 + (x1 - x0) * bead_t, y0 + (y1 - y0) * bead_t
                surface.add(
                    disc(surface, bx, by, 0.032, soft=0.01),
                    self.cols[k % len(self.cols)],
                    0.85,
                )
        self._marks_qm(surface, frame)


class _SlimeMoldFloor(_Microbe):
    """Yellow plasmodium veins reach across a perspective floor and surge in A3."""

    def _paint(self, surface, frame, arc):
        self._field(surface, frame)
        name, p = self._sec(frame)
        half = surface.half_w
        horizon = -0.55
        for i in range(-5, 6):
            self._line(surface, [i * half / 5, i * half / 14], [1, horizon], self.secondary, 0.4)
        for i in range(6):
            y = horizon + (i / 5) ** 1.7 * 1.55
            self._line(surface, [-half, half], [y, y], self.mid, 0.7)
        surge = p if name == "A3" else (1.0 if name == "Coda" else 0.0)
        reach = 0.35 + 0.5 * float(np.clip(arc, 0, 1)) + 0.25 * surge
        rng_pts = self._swarm
        for vein in range(9):
            base_x = (vein / 8 * 2 - 1) * half * 0.85
            t = np.linspace(0, 1, 25, dtype=np.float32)
            x = base_x * (1 - 0.72 * t * reach) + 0.06 * np.sin(t * 7 + vein * 2 + frame.tau)
            y = 0.95 - t * reach * 1.45
            self._line(surface, x, y, self.primary, 1.1)
            # Streaming beads along the vein.
            bead_t = (rng_pts[vein, 0] + frame.tau * 0.14) % 1
            bx = base_x * (1 - 0.72 * bead_t * reach)
            by = 0.95 - bead_t * reach * 1.45
            surface.add(disc(surface, bx, by, 0.028, soft=0.01), self.highlight, 0.85)
        for i in range(7):
            cx = (rng_pts[i, 0] * 2 - 1) * half * 0.75
            cy = -0.25 + rng_pts[i, 1] * 0.9
            r = 0.075 * (1 - 0.7 * surge)
            if r > 0.015:
                self._cell(surface, cx, cy, r, self.accent, frame.tau * 3 + i, self.primary)
        self._marks_qm(surface, frame)


class _StentorBreath(_Microbe):
    """A blue stentor trumpet breathes; its vortex draws a green ciliate in."""

    def _paint(self, surface, frame, arc):
        self._field(surface, frame)
        name, p = self._sec(frame)
        breath = 0.5 + 0.5 * math.sin(frame.tau * 1.15)
        mouth_r = 0.3 + 0.13 * breath
        # Holdfast stalk.
        t = np.linspace(0, 1, 17, dtype=np.float32)
        self._line(
            surface,
            0.05 * np.sin(t * 4 + frame.tau * 1.4),
            0.25 + 0.75 * t,
            self.secondary,
            1.2,
        )
        # Trumpet body: concentric mouth rings over a filled cone.
        surface.add(disc(surface, 0, -0.08, mouth_r, soft=0.04), self.primary, 0.22)
        for k in range(4):
            surface.add(
                ring(surface, 0, -0.08, mouth_r * (1 - 0.2 * k), 0.013, soft=0.006),
                self.cols[k % len(self.cols)],
                0.8,
            )
        self._cilia(surface, 0, -0.08, mouth_r, frame.tau * 6.5, self.accent, 26, 0.07)
        # Feeding vortex spiralling into the mouth; reverses in B.
        direction = -1 if name == "B" else 1
        for arm in range(3):
            t = np.linspace(0, 1, 41, dtype=np.float32)
            angle = arm * _TAU / 3 + direction * (t * 6 - frame.tau * 2.6)
            radius = 0.12 + 0.62 * t
            self._line(
                surface,
                radius * np.cos(angle),
                -0.08 + radius * 0.85 * np.sin(angle),
                self.secondary,
                0.8,
            )
        if name in ("Solo", "A3", "Coda"):
            swallow = p if name == "Solo" else 1.0
            cx = 0.72 * (1 - swallow)
            cy = -0.55 + 0.47 * swallow
            r = 0.11 * (1 - 0.55 * swallow)
            self._cell(surface, cx, cy, r, self.highlight, frame.tau * 3.2, self.accent)
        self._marks_qm(surface, frame)


class _SettlingBloom(_Microbe):
    """A bloom of every earlier colour sinks to a counting-grid floor and settles."""

    def _paint(self, surface, frame, arc):
        self._field(surface, frame)
        name, p = self._sec(frame)
        half = surface.half_w
        floor_y = 0.78
        for i in range(-6, 7):
            self._line(surface, [i * half / 6, i * half / 6], [floor_y, 1], self.secondary, 0.4)
        self._line(surface, [-half, half], [floor_y, floor_y], self.accent, 0.9)
        filled = int(12 * float(np.clip(arc, 0, 1)))
        for i in range(filled):
            cx = -half + (i + 0.5) * (2 * half / 12)
            surface.add(
                disc(surface, cx, 0.89, 0.045, soft=0.012),
                self.cols[i % len(self.cols)],
                0.7,
            )
        swarm = self._swarm
        for i in range(26):
            x = (swarm[i, 0] * 2 - 1) * half * 0.88 + 0.06 * math.sin(frame.tau * 1.6 + i * 2)
            y = -1.05 + ((swarm[i, 1] * 1.7 + frame.tau * (0.05 + 0.04 * swarm[i, 2])) % 1.8)
            color = self.cols[i % len(self.cols)]
            if i % 3 == 0:
                self._cell(surface, x, y, 0.07, color, frame.tau * 2.4 + i)
            elif i % 3 == 1:
                surface.add(ring(surface, x, y, 0.06, 0.012, soft=0.006), color, 0.85)
            else:
                self._blob(surface, x, y, 0.06, color, frame.tau * 3 + i, 1.0, squash=1.5)
        # The meeting in A2: two cells engulf, then divide.
        if name in ("A2", "Coda", "Tail"):
            meet = p if name == "A2" else 1.0
            gap = 0.34 * (1 - meet) + (0.2 * max(0.0, meet - 0.7) / 0.3 if meet > 0.7 else 0.0)
            for side, color in ((-1, self.primary), (1, self.secondary)):
                self._cell(surface, side * gap, -0.05, 0.16, color, frame.tau * 2.6 + side)
        self._marks_qm(surface, frame)


_SCENES = {
    "perihelion": _Perihelion,
    "haunt-free": _HauntFree,
    "aisle": _Aisle,
    "coin-return": _CoinReturn,
    "layaway": _Layaway,
    "change": _Change,
    "open-ellipse": _OpenEllipse,
    "unequal-moons": _UnequalMoons,
    "missing-landing": _MissingLanding,
    "one-open-sector": _OneOpenSector,
    "folded-return": _FoldedReturn,
    "unclosed-horizon": _UnclosedHorizon,
    # Quiet Machinery A-04 "Soft Ground Overhead": B-04 paired with V-01 house visuals.
    "amoeba-noon": _AmoebaNoon,
    "rotifer-rope": _RotiferRope,
    "volvox-bells": _VolvoxBells,
    "paramecia-pocket": _ParameciaPocket,
    "euglena-updraft": _EuglenaUpdraft,
    "phage-engine": _PhageEngine,
    "diatom-static": _DiatomStatic,
    "tardigrade-seven": _TardigradeSeven,
    "conjugation-light": _ConjugationLight,
    "slime-mold-floor": _SlimeMoldFloor,
    "stentor-breath": _StentorBreath,
    "settling-bloom": _SettlingBloom,
}


def build_scene(movement: Movement) -> Scene:
    """Construct the seeded painter for one of V-01's haunt-family scenes.

    Args:
        movement: Haunt metadata, including the scene key, palette, BPM, meter and seed.

    Returns:
        A scene owning its geometry, signal smoothing and held image.

    Raises:
        ValueError: The movement does not name a known haunt scene.
    """
    try:
        painter = _SCENES[movement.scene]
    except KeyError as error:
        raise ValueError(f"unknown haunt scene: {movement.scene}") from error
    return painter(movement)
