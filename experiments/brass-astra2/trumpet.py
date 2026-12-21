"""Standalone sounding-pitch B-flat trumpet study, CVM #113."""

import ctypes
import subprocess
import tempfile
import tomllib
from dataclasses import dataclass
from functools import cache
from pathlib import Path

import numpy as np
from bank import read_body
from player import Gesture, Load, Player, Step, inhalation, perform
from scipy import signal

ROOT = Path(__file__).resolve().parent
RATE = 44100
TAIL = 0.45
FINGERINGS = {"0": 0, "2": 1, "1": 2, "12": 3, "3": 3, "23": 4, "13": 5, "123": 6}
# Open partials 2,3,4,5,6,8. Avoid the very flat seventh in the automatic chart.
OPEN = {2: 58, 3: 65, 4: 70, 5: 74, 6: 77, 8: 82}


def check(field, value, low, high):
    """Refuse booleans, non-finite controls and out-of-range inputs."""
    if type(value) not in (int, float) or not low <= value <= high:
        raise ValueError(f"{field} must be in [{low}, {high}]")


def curve(name, value):
    """Store a constant or a linear path in gate fractions."""
    if type(value) in (float, int):
        check(name, value, 0, 1)
        return ((0, value),)
    if not isinstance(value, list) or not value:
        raise ValueError(f"{name} needs a number or [[fraction, value], ...]")
    previous = -1
    for pair in value:
        if not isinstance(pair, list) or len(pair) != 2:
            raise ValueError(f"{name} needs [fraction, value] pairs")
        x, y = pair
        check(f"{name} time", x, 0, 1)
        check(name, y, 0, 1)
        if x <= previous:
            raise ValueError(f"{name} fractions must increase strictly")
        previous = x
    return tuple(map(tuple, value))


def fingering(midi, valves):
    """Prefer fewer semitones of tubing, breaking ties in favor of 1+2."""
    choices = [
        (key, p)
        for p, pitch in OPEN.items()
        for key, drop in FINGERINGS.items()
        if pitch - drop == midi
    ]
    for key, p in choices:
        if valves is None or key == valves:
            return key, p
    raise ValueError(f"MIDI {midi}: use valves {', '.join(k for k, _ in choices)} or omit valves")


@dataclass(frozen=True)
class Event:
    """An allocated monophonic gesture in absolute frames."""

    start: int
    end: int
    midi: int
    valves: str
    partial: int
    velocity: float
    breath: tuple
    embouchure: tuple
    tongue: float
    vibrato: float
    release_ms: float
    join: bool
    breath_edge: float
    bell_round: float
    attack_focus: float
    ending: str
    gesture: Gesture


def event(
    beat,
    *,
    at,
    beats,
    midi,
    valves=None,
    velocity=0.62,
    breath=0.85,
    embouchure=0.5,
    tongue=0.5,
    vibrato=0,
    release_ms=72,
    join=False,
    breath_edge=0.75,
    bell_round=0,
    attack_focus=0,
    ending="original",
    vowel="oh",
    throat=0.75,
    voice=0,
    inhale=1,
):
    """Resolve a single editable score row."""
    check("at", at, 0, 512)
    check("beats", beats, 0.01, 128)
    if beats * beat < 0.075:
        raise ValueError("lengthen this note to at least 75 ms")
    if type(midi) is not int or not 52 <= midi <= 82:
        raise ValueError("use integer sounding MIDI 52-82")
    key, partial = fingering(midi, valves)
    check("velocity", velocity, 0.05, 1)
    check("breath_edge", breath_edge, 0, 1)
    check("bell_round", bell_round, 0, 1)
    check("attack_focus", attack_focus, 0, 1)
    if ending not in ("original", "air", "stop"):
        raise ValueError("ending must be original, air or stop")
    check("tongue", tongue, 0, 1)
    check("vibrato", vibrato, 0, 1)
    check("release_ms", release_ms, 10, 260)
    if type(join) is not bool:
        raise ValueError("join must be true or false")
    return Event(
        round(at * beat * RATE),
        round((at + beats) * beat * RATE),
        midi,
        key,
        partial,
        velocity,
        curve("breath", breath),
        curve("embouchure", embouchure),
        tongue,
        vibrato,
        release_ms,
        join,
        breath_edge,
        bell_round,
        attack_focus,
        ending,
        Gesture(vowel, throat, voice, inhale),
    )


@dataclass(frozen=True)
class Score:
    """A single player's phrase with an explicit duration including the ring-out."""

    title: str
    tempo: float
    seed: int
    notes: tuple
    player: Player | None = None
    fill: float = 0.82
    duration: int | None = None

    @property
    def frames(self):
        """Return the duration hint in frames."""
        return self.duration or self.notes[-1].end + round(TAIL * RATE)


def load(path):
    """Read a TOML score and reject inconsistent fingerings and overlaps before synthesis."""
    with Path(path).open("rb") as src:
        data = tomllib.load(src)
    title = data.pop("title", Path(path).stem)
    if not isinstance(title, str):
        raise ValueError("title must be text")
    tempo = data.pop("tempo", 100)
    seed = data.pop("seed", 113)
    player = read_body(data.pop("body")) if "body" in data else None
    if player is None and "fill" in data:
        raise ValueError("fill needs a saved body")
    fill = data.pop("fill", 0.82)
    check("fill", fill, 0, 1)
    rows = data.pop("notes", None)
    if data:
        raise ValueError(f"unexpected {list(data)}: choose title, tempo, seed, notes, body, fill")
    if type(seed) is not int or not 0 <= seed < 2**32:
        raise ValueError("use an unsigned 32-bit seed")
    check("tempo", tempo, 30, 240)
    if not isinstance(rows, list) or not rows:
        raise ValueError("supply a nonempty notes array")
    events = []
    for index, row in enumerate(rows, 1):
        try:
            if (
                player is None
                and isinstance(row, dict)
                and row.keys() & {"vowel", "throat", "voice", "inhale"}
            ):
                raise ValueError("choose a saved body such as rowan to enable face gestures")
            e = event(60 / tempo, **row)
            if e.join and (not events or e.start != events[-1].end):
                raise ValueError("join needs a preceding gate ending here")
            if events and e.start < events[-1].end:
                raise ValueError("one trumpet at a time, shorten the previous gate")
            if e.end > 120 * RATE:
                raise ValueError("split this study into clips of at most 120 seconds")
            events.append(e)
        except (ValueError, TypeError) as err:
            raise ValueError(f"{path} note {index}: {err}") from err
    return Score(title, tempo, seed, tuple(events), player, fill)


def ease(x):
    """Smoothstep with zero slope at both ends."""
    y = np.clip(x, 0, 1)
    return y * y * (3 - 2 * y)


def round_trip(valves):
    """Combine real valve loops, then apply a player trim to compound fingerings."""
    nominal = 2 ** (FINGERINGS[valves] / 12)
    loops = {"0": 0, "1": 2 ** (2 / 12) - 1, "2": 2 ** (1 / 12) - 1, "3": 2 ** (3 / 12) - 1}
    relative = 1 + sum(loops[v] for v in valves)
    trimmed = relative + 0.88 * (nominal - relative)
    return RATE * trimmed / (440 * 2 ** ((46 - 69) / 12))


def controls(score):
    """Separate moving tube length, lip aim and breath. Never reset the bore at a join."""
    rng = np.random.default_rng(score.seed)
    frames = score.frames
    # Lip aim in Hz, bore round trip in frames, pressure, aperture bias, jet noise, edge.
    # Lip disengagement and extra reflection loss during the release.
    lanes = np.zeros((10, frames))
    lanes[4] = rng.normal(0, 1, frames)
    jitter = np.interp(
        np.arange(frames), np.arange(0, frames, 640), rng.normal(0, 1, len(range(0, frames, 640)))
    )
    last = 0
    for i, e in enumerate(score.notes):
        sl = slice(e.start, e.end)
        t = np.arange(e.end - e.start) / RATE
        u = t * RATE / (e.end - e.start)
        prev = score.notes[i - 1] if i else None
        following = score.notes[i + 1] if i + 1 < len(score.notes) else None
        connected = following and following.join
        duration = len(t) / RATE
        breath = np.interp(u, *zip(*e.breath, strict=True))
        pressure = (0.18 + 0.82 * e.velocity) * breath
        if e.midi > 67 and e.breath_edge and len(e.breath) > 1:
            # Reference the scored opening breath. Leave tongue and slot entry intact.
            window = ease((t - 0.10) / 0.10) * ease((duration - t) / 0.08)
            lanes[5, sl] = (
                e.breath_edge * ease((e.midi - 67) / 7) * window * np.tanh(5 * (breath - breath[0]))
            )
        lip = np.interp(u, *zip(*e.embouchure, strict=True))
        # Brass players correct the sharp compound fingerings with slide trim.
        tube = round_trip(e.valves)
        pitch = 440 * 2 ** ((e.midi - 69) / 12)
        cents = 66 * (lip - 0.5) + 1.4 * jitter[sl]
        cents += (
            e.vibrato * 29 * ease((t - 0.13) / 0.18) * np.sin(2 * np.pi * (5.45 * t + 0.07 * t * t))
        )
        # A shallow breath arc keeps a held note from sitting at one pressure.
        pressure *= 1 + 0.019 * jitter[sl] + 0.033 * np.sin(np.pi * u)
        lip += 0.013 * jitter[sl]
        cents += 1.8 * pressure
        # One tongue stroke produces a short turbulent puff and a settling lip.
        if not e.join:
            air_time = 0.011 + 0.015 * (1 - e.tongue)
            lanes[4, sl] *= 1 + (4 + 15 * e.tongue) * np.exp(-t / air_time)
            pressure *= 1 + 0.24 * e.tongue * np.exp(-(((t - 0.034) / 0.029) ** 2))
            cents += rng.uniform(-12, 9) * np.exp(-t / 0.063)
            attack = min(duration * 0.4, 0.008 + 0.039 * (1 - e.tongue) + 0.016 * (1 - e.velocity))
            # Shorten the pressure ramp on a deliberate low or middle attack.
            # Leave the original puff, lip target and sustained pressure alone.
            if e.attack_focus:
                focus = e.attack_focus * ease((e.velocity - 0.32) / 0.23) * ease((70 - e.midi) / 5)
                attack *= 1 - 0.58 * focus
            pressure *= ease(t / attack)
            cents -= (24 + 32 * (1 - e.tongue)) * np.exp(-t / 0.027)
        if not connected:
            release = min(duration * 0.38, e.release_ms / 1000)
            off = ease((duration - t) / release)
            if e.ending != "original":
                # Keep the scored end and ramp length. Air remains after the buzz
                # stops. A tongue closure instead interrupts the jet early.
                u_off = np.clip(1 - (duration - t) / release, 0, 1)
                close = e.ending == "stop"
                relax = ease((u_off - (0.05 if close else 0.24)) / (0.36 if close else 0.63))
                lanes[6, sl] = relax
                lanes[7, sl] = (0.68 if close else 0.13) * relax
                if close:
                    off = 1 - ease((u_off - 0.03) / 0.53)
                cents += 14 * (1 - off)
            pressure *= off
            cents -= 16 * (1 - off)
        freq = pitch * 2 ** (cents / 1200)
        if prev and e.join:
            # A change of slot takes longer than inserting a valve loop.
            move = min(duration * 0.6, 0.036 if prev.partial != e.partial else 0.018)
            w = ease(t / move)
            freq = lanes[0, last - 1] * (freq / lanes[0, last - 1]) ** w
            pressure = lanes[2, last - 1] * (1 - w) + pressure * w
            lip = lanes[3, last - 1] * (1 - w) + lip * w
            if prev.partial != e.partial:
                # Support dips as the lips cross the gap between two bore slots.
                pressure *= 1 - 0.23 * np.sin(np.pi * w) ** 2
            if prev.valves != e.valves:
                pressure *= 1 - 0.18 * np.sin(np.pi * ease(t / 0.023)) ** 2
        if prev:
            gap = e.start - last
            shift = max(0, last - 1)
            # Close the tube switch during a rest when possible.
            transition = last + max(0, gap - round(0.032 * RATE))
            lanes[0, last : e.start] = lanes[0, shift]
            lanes[1, last:transition] = lanes[1, shift]
            w = ease(np.arange(e.end - transition) / (RATE * 0.022))
            lanes[1, transition : e.end] = lanes[1, shift] * (1 - w) + tube * w
        else:
            lanes[0, : e.start] = pitch
            lanes[1, : e.end] = tube
        # Carry losses through the gap, never through a join or the next attack.
        if prev and gap and lanes[7, last - 1]:
            lanes[7, last : e.start] = lanes[7, last - 1] * ease(
                (e.start - np.arange(last, e.start)) / (0.01 * RATE)
            )
        lanes[0, sl] = freq
        lanes[2, sl] = np.clip(pressure, 0, 1)
        lanes[3, sl] = lip
        last = e.end
    lanes[:2, last:] = lanes[:2, last - 1, None]
    lanes[7, last:] = lanes[7, last - 1]
    return lanes


@cache
def solver():
    """Build the private C99 sample loop once in a temporary directory."""
    with tempfile.TemporaryDirectory(prefix="trumpet113-") as tmp:
        lib = Path(tmp) / "lip.so"
        subprocess.run(
            [
                "cc",
                "-O3",
                "-std=c99",
                "-shared",
                "-fPIC",
                str(ROOT / "lip.c"),
                "-lm",
                "-o",
                str(lib),
            ],
            check=True,
        )
        play = ctypes.CDLL(str(lib)).trumpet
    array = np.ctypeslib.ndpointer(dtype=np.float64, flags="C_CONTIGUOUS")
    play.argtypes = [
        ctypes.c_int,
        ctypes.c_double,
        array,
        array,
        array,
        ctypes.c_int,
        ctypes.c_int,
        ctypes.c_double,
        ctypes.c_double,
        ctypes.c_double,
    ]
    play.restype = None
    return play


TRUMPET_LOAD = Load(9.0, 4.5)


def breathe(score, lanes, load=TRUMPET_LOAD, motion=None):
    """Drive the player from resolved trumpet gestures, independently of pitch."""
    steps = [Step(e.start, e.end, e.gesture) for e in score.notes]
    return perform(score.player, load, RATE, lanes[2], steps, fill=score.fill, motion=motion)


def render(score, *, report=None, load=TRUMPET_LOAD, inhale_sound=0, motion=None, delivered=None):
    """Return dry mono, preserving dynamics and the pressure release."""
    lanes = controls(score)
    sound = np.zeros(2 * score.frames)
    face = np.empty((0, 7))
    hop = 1
    length = fold_hz = 0.0
    mass_scale = 1.0
    if score.player:
        p = score.player
        controls_gate = lanes[2].copy()
        air = delivered if delivered is not None else breathe(score, lanes, load, motion)
        if motion is not None:
            # Bend lip aim against a fixed valve slot. Release the buzz when coughing.
            jaw, lanes[8], lanes[9] = motion.couple(air)
            lanes[0] *= 2 ** ((0.90 * jaw - 46 * lanes[8]) / 1200)
            lanes[3] += 0.005 * jaw
            lanes[6] = np.maximum(lanes[6], lanes[8])
        # Interpolate the mean driving pressure. The tract wave travels
        # separately at twice the audio rate inside the horn.
        lanes[2] = np.clip(air.sample(air.pressure, score.frames) / load.pressure_kpa, 0, 1)
        # A tongue closure cuts the coupling to the horn even when
        # compressed cheek air continues to drain.
        lanes[2] *= ease(lanes[2] / 0.002) * ease(controls_gate / 0.04)
        face = np.ascontiguousarray(np.vstack((air.areas, air.voice)).T)
        hop = int(air.frame[1])
        length = p.tract_mm
        fold_hz = p.voice_hz
        mass_scale = (8 / p.lip_mm) ** 0.5
        if report is not None:
            report.update(air.summary(p, RATE, coughing=bool(motion and motion.events)))
    solver()(score.frames, RATE, lanes, sound, face, len(face), hop, length, mass_scale, fold_hz)
    sound = signal.resample_poly(sound, 1, 2)
    hz = lanes[0]
    gain = signal.lfilter(
        [0.004],
        [1, -0.996],
        np.clip((365 / hz) ** 0.78, 0.48, 1.9),
        zi=[np.clip((365 / hz[0]) ** 0.78, 0.48, 1.9) * 0.996],
    )[0]
    sound *= gain

    def peak(f, q):
        return signal.lfilter(*signal.iirpeak(f, q, fs=RATE), sound)

    sound = sound + 0.42 * peak(1100, 1.6) + 1.15 * peak(2010, 1.4) + 0.85 * peak(3240, 1.9)
    if any(e.bell_round and e.midi > 70 for e in score.notes):
        # Blend a broader bell impulse into the upper slots. Centering keeps
        # the phase and timing of the original radiation path.
        kernel = signal.windows.gaussian(31, std=3.5)
        softer = np.convolve(sound, kernel / kernel.sum(), mode="same")
        for e in score.notes:
            if not e.bell_round or e.midi <= 70:
                continue
            gate = slice(e.start, e.end)
            t = np.arange(e.end - e.start)
            ends = ease(np.minimum(t, len(t) - 1 - t) / (0.012 * RATE))
            strength = 0.67 * e.bell_round * ease((e.midi - 70) / 4)
            sound[gate] += strength * ends * (softer[gate] - sound[gate])
    if score.player and inhale_sound:
        sound += inhalation(air, RATE, score.frames, score.seed, inhale_sound)
    if not np.all(np.isfinite(sound)):
        raise ValueError("non-finite trumpet output")
    return sound
