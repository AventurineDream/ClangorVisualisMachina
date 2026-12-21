"""Resolve one respiratory performance per Studio member, before voice rendering."""

from dataclasses import dataclass, replace
from types import SimpleNamespace

import numpy as np
from scipy import signal

from .. import clarinet, sax
from ..arrangement import bounded
from ..drums import RATE
from ..performance import values, velocity_path
from . import BRASS, NEW, WINDS, chair, check_keys
from .bank import read_body
from .habits import ease
from .outlet import outlet
from .player import Gesture, Load, inhalation
from .respiration import curve, deliver

# Studio calibration. Reference drive in kPa and effective inlet area in mm².
LOADS = {
    "trumpet": Load(9, 4.5),
    "trombone": Load(6.3, 8),
    "tuba": Load(4.8, 14),
    "flute": Load(1.6, 12),
    "concert-flute": Load(1.6, 12),
    "clarinet": Load(4.1, 5.2),
    "bass-clarinet": Load(3.6, 7.1),
    "alto-sax": Load(5.6, 7),
    "tenor-sax": Load(5.2, 9),
    "baritone-sax": Load(4.6, 10),
    "bass-sax": Load(4.3, 11),
}
LANES = {"smoke", "rasp", "tension", "aperture"}
LEVELS = {"fill", "motion", "cough", "inhale_sound", "inhale", "throat"}


def map_beats(players, clock):
    """Convert global beat knots through the score tempo map once at load."""
    if not isinstance(players, dict):
        raise ValueError("expected [players.NAME] tables")
    for settings in players.values():
        if not isinstance(settings, dict):
            raise ValueError("expected [players.NAME] tables")
        for k in LANES & settings.keys():
            v = settings[k]
            if isinstance(v, list):
                curve(k, v, np.zeros(1))
                settings[k] = [[clock.at(b) * clock.tempo / 60, y] for b, y in v]


def members(score):
    """Keep existing recordings intact until a player is requested."""
    return set(score.players) | {n.member for n in score.notes if n.instrument in NEW}


def validate_players(score):
    """Reject invalid assignments and overlapping parts before sampling the score."""
    if not isinstance(score.players, dict):
        raise ValueError("expected [players.NAME] tables")
    for name in members(score):
        config = score.players.get(name, {})
        if not isinstance(config, dict):
            raise ValueError(f"{name}: use a player table")
        extra = config.keys() - LEVELS - LANES - {"body", "habit", "cough_seed", "vowel"}
        if extra:
            raise ValueError(f"{name}: unknown player fields {sorted(extra)}")
        read_body(config.get("body", "rowan"))
        for key in LEVELS & config.keys():
            if not bounded(config[key], 0, 1):
                raise ValueError(f"{name}: {key} must be in [0,1]")
        for key in LANES & config.keys():
            curve(key, config[key], np.zeros(1))
        if "habit" in config:
            read_body(config["habit"])
        if "cough_seed" in config and (
            type(config["cough_seed"]) is not int or not 0 <= config["cough_seed"] < 2**32
        ):
            raise ValueError("use an unsigned 32-bit cough_seed")
        Gesture(vowel=config.get("vowel", "oh"))
        end = 0
        for n in sorted((n for n in score.notes if n.member == name), key=lambda n: n.onset):
            if n.instrument not in WINDS:
                raise ValueError(f"{name}: a respiratory player requires wind instruments")
            check_keys(n)
            if round(n.onset * RATE) < end:
                raise ValueError(f"{name}: overlapping winds need separate players")
            end = round((n.onset + n.gate) * RATE)
        if not end:
            raise ValueError(f"{name}: no wind notes for this player")


@dataclass
class Feed:
    """A slice of the player's air and jaw traces for a single gated attack."""

    pressure: np.ndarray
    jaw: np.ndarray
    seed: int

    def at(self, ticks):
        """Read control samples, holding the final jaw position through decay."""
        return self.pressure[ticks], self.jaw[ticks]


def request(n, count):
    """Apply written breath, velocity and tongue once before the airway losses."""
    t = np.arange(count) / RATE
    patch = n.synth or {}
    play = dict(values(n, t))
    tongue = np.broadcast_to(play.get("tongue", patch.get("tongue", 0.48)), t.shape)[0]
    depth = play.get("breath", patch.get("breath", 0.84))
    rise = min(n.gate * 0.40, 0.055 - 0.044 * tongue)
    ramp = ease(t / rise) * ease((n.gate - t) / min(n.gate * 0.36, 0.077))
    return ramp * depth * (0.23 + 0.77 * velocity_path(n, t))


def prepare(score, name, notes):
    """Build the same control solution for a forecast or a complete mix."""
    cfg = score.players.get(name, {})
    profile = cfg.get("body", "rowan")
    body = read_body(profile)
    gesture = Gesture(
        vowel=cfg.get("vowel", "oh"), throat=cfg.get("throat", 0.75), inhale=cfg.get("inhale", 1)
    )
    steps = []
    loads = []
    count = round((notes[-1].onset + notes[-1].gate + 0.65) * RATE)
    demand = np.zeros(count)
    for n in notes:
        a = round(n.onset * RATE)
        b = round((n.onset + n.gate) * RATE)
        demand[a:b] = request(n, b - a)
        # A Studio Line is one attack, even if several keys change beneath it.
        steps.append(SimpleNamespace(start=a, end=b, join=False, gesture=gesture))
        loads.append(LOADS[chair(n)])
    line = SimpleNamespace(
        rate=RATE,
        frames=count,
        seed=score.seed,
        notes=steps,
        habit=cfg.get("habit"),
        motion=cfg.get("motion", 1),
        fill=cfg.get("fill", 0.82),
        inhale_sound=cfg.get("inhale_sound", 1),
        cough=cfg.get("cough", 0),
        cough_seed=cfg.get("cough_seed"),
    )
    lanes = {k: cfg[k] for k in LANES & cfg.keys()}
    clock, air, motion, wheeze, info = deliver(
        line, profile, body, demand, loads, score.tempo, lanes=lanes
    )
    return line, clock, air, motion, wheeze, info


def forecast(score):
    """Return per-member air accounting, empty crossings and cough draws without audio."""
    result = {}
    for name in sorted(members(score)):
        notes = sorted((n for n in score.notes if n.member == name), key=lambda n: n.onset)
        _, clock, air, motion, _, info = prepare(score, name, notes)
        empty = np.flatnonzero((air.air[1:] == 0) & (air.air[:-1] > 0)) + 1
        result[name] = dict(
            start_l=air.start_l,
            final_l=float(air.air[-1]),
            minimum_l=float(min(air.air)),
            refill_l=float(air.inhaled_l),
            spill_l=float(sum(clock.spill)),
            used_l=float(air.exhaled_l),
            empty_seconds=(clock.frame[empty] / RATE).tolist(),
            coughs=motion.events,
            habit=info.get("habit", {}).get("name"),
        )
    return result


def breath_sound(line, air, motion, wheeze, info, fold):
    """Mix one refill and one glottal source per player, including the rests."""
    count = line.frames
    y = outlet(motion, air, fold)
    if motion.rasp.any():
        # Rasp and the cough share a fold signal. Avoid doubling the cough.
        y += (
            0.07
            * fold
            * (1 - air.sample(motion.interrupt, count))
            * np.minimum(1, air.sample(air.flow, count) / 0.17)
        )
    if line.inhale_sound:
        draw = inhalation(air, RATE, count, line.seed, line.inhale_sound)
        surf = info.get("habit", {}).get("surf", 0) * line.motion
        if surf:
            noise = np.random.default_rng([line.seed, 113, 13]).standard_normal(count)
            wash = signal.sosfilt(
                signal.butter(2, [150, 1150], fs=RATE, btype="bandpass", output="sos"), noise
            )
            q = signal.lfilter([0.0016], [1, -0.9984], air.sample(air.intake, count))
            draw = (1 - 0.74 * surf) * draw + 0.014 * line.inhale_sound * surf * wash * q
        y += draw
        if wheeze.any():
            noise = np.random.default_rng([line.seed, 113, 12]).standard_normal(count)
            hiss = signal.lfilter(*signal.iirpeak(1290, 9, fs=RATE), noise)
            y += 0.07 * signal.lfilter([0.002], [1, -0.998], air.sample(wheeze, count)) * hiss
    return y


def instrument(n, feed):
    """Couple delivered pressure to the corresponding reed, lip or jet."""
    key = chair(n)
    if key in BRASS:
        from .brass import lips

        return lips(n, feed)
    if key in ("flute", "concert-flute"):
        from .jet import flute

        return flute(n, feed)
    if key.endswith("-sax"):
        if n.instrument != "sax":
            n = replace(n, instrument="sax", synth={"model": key.removesuffix("-sax")})
        return sax.voice(n, RATE, feed=feed)
    if n.instrument != "blackthorn":
        n = replace(
            n,
            instrument="blackthorn",
            synth={"model": "bass" if key == "bass-clarinet" else "soprano"},
        )
    return clarinet.voice(n, RATE, feed=feed)


def render(score, name, notes):
    """Assign the breath in each gap to the preceding attack's mixer channel."""
    line, _clock, air, motion, wheeze, info = prepare(score, name, notes)
    jaw, interrupt, fold = motion.couple(air)
    noise = breath_sound(line, air, motion, wheeze, info, fold)
    for i, (n, step) in enumerate(zip(notes, line.notes, strict=True)):
        start = step.start
        frames = round((n.gate + 0.65) * RATE)
        p = np.zeros(frames)
        sl = slice(start, step.end)
        p[: step.end - start] = np.clip(
            np.interp(np.arange(start, step.end), air.frame, air.pressure)
            / LOADS[chair(n)].pressure_kpa,
            0,
            1,
        ) * (1 - interrupt[sl])
        j = np.pad(jaw[sl], (0, frames - step.end + start), mode="edge")
        y = instrument(n, Feed(p, j, score.seed + i))
        end = line.notes[i + 1].start if i + 1 < len(notes) else line.frames
        side = noise[start:end]
        if not np.any(side):
            yield y
            continue
        size = max(len(side), len(y))
        total = np.zeros((size, *y.shape[1:]))
        total[: len(y)] = y
        total[: len(side)] += side if y.ndim == 1 else side[:, None]
        yield total


def performances(score, notes, solo):
    """Return independent audio by score index, bypassing per-note caching."""
    streams = {}
    for name in sorted(members(score)):
        if solo is not None and solo != name:
            continue
        ids = [i for i, n in enumerate(notes) if n.member == name]
        streams.update(zip(ids, render(score, name, [notes[i] for i in ids]), strict=True))
    return streams


def single(note, tempo):
    """Offer direct single-note previews through the same player path."""
    score = SimpleNamespace(players={}, seed=0, tempo=tempo)
    return next(render(score, note.member, [replace(note, time=0, microtiming=0)]))
