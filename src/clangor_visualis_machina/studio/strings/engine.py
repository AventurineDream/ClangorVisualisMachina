"""A continuous mode bank with a passive, two-way termination at the saddle."""

from __future__ import annotations

import math
from collections import defaultdict
from itertools import pairwise

import numpy as np
from scipy import signal

from .contact import Motion, friction, pick, spatial
from .model import _MAX_MODES, _modes
from .playing import allocate


def _ports(body, rate):
    hz = np.array([m.hz for m in body.modes])
    loss = np.pi * hz / [m.q for m in body.modes]
    gain = np.array([m.gain for m in body.modes])
    return np.exp((2j * np.pi * hz - loss) / rate), np.sqrt(2 * loss * gain / 0.012) * 0.24


def _bow_response(modes, fundamental, position, effort):
    """Approximate the rounded slip corner and the bridge's upper resonance."""
    # Near the bridge, more of the upper partials survive. Retain a narrower
    # band of hair texture above the rolloff. These are listening estimates.
    hz = modes * fundamental
    knee = (730 + 510 * math.sqrt(fundamental / 440)) * (0.19 / max(0.055, position)) ** 0.38
    # A quieter stroke loses edge before the fundamental. This is a voicing
    # estimate. The coupled bridge still loads the existing modal solver.
    knee *= 0.57 + 0.57 * effort
    rolloff = 1 / np.sqrt(1 + (hz / knee) ** 3.5)
    hill = np.exp(-0.5 * ((hz - 3410) / 930) ** 2)
    response = (0.76 + 0.31 * effort) * (rolloff + (0.05 + 0.22 * effort**2) * hill)
    # Estimated radiation curve. Thin the concentrated low-mid and upper-mid
    # partials without suppressing the broadband hair path or plucked notes.
    color = np.interp(
        hz,
        [0, 260, 435, 520, 760, 1160, 1920, 2540, 3200, 5400, 8000],
        [1, 1, 0.53, 0.89, 1.12, 0.56, 0.39, 0.52, 1.2, 2.95, 2.0],
    )
    # A changing contact point moves the partials that reinforce each other.
    # Keep the ripple bounded, including when the bow lifts.
    ripple = 1 + 0.56 * np.cos(2 * np.pi * modes * position)
    return response * color * ripple


def _bank(take, rate):
    setup = take.setup
    n = len(setup.strings) * _MAX_MODES
    poles, ports = _ports(take.body, rate)
    state = np.zeros(n + len(ports), complex)
    rotation = np.zeros_like(state)
    bridge = np.zeros(len(state))
    rotation[n:] = poles
    bridge[n:] = -ports
    slots = {}
    lengths = {}
    rngs = {}
    for i, s in enumerate(setup.strings):
        slot = slice(i * _MAX_MODES, (i + 1) * _MAX_MODES)
        slots[s.name] = slot
        length = lengths[s.name] = s.at(s.tuning_midi)
        modes, r, b = _modes(length, setup, rate)
        rotation[slot][: len(modes)] = r
        bridge[slot][: len(modes)] = b
        rngs[s.name] = np.random.default_rng([take.score.seed, *s.name.encode()])
    return n, state, rotation, bridge, slots, lengths, rngs


def render(take, rate: int, *, timing_ms=0, chair=0) -> np.ndarray:
    """Return a dry member stem. Contacts move, but modal energy survives each block."""
    if take.pickups:
        from .pickups import finish, sense
    if type(rate) is not int or not 16000 <= rate <= 96000:
        raise ValueError("use an integer sample rate between 16000 and 96000 Hz")
    frames = round(rate * take.score.duration)
    if frames > 12_000_000 or (len(take.pickups) + 1) * frames > 36_000_000:
        raise ValueError("split the study or reduce pickups or sample rate")
    setup = take.setup
    notes = [note for note in take.score.notes if note.member == take.member]
    if not notes:
        raise ValueError("select a member of this score")
    timing_seed = [take.score.seed, chair, 825]
    if take.harp:
        from .harp import pluck_harp

        return pluck_harp(take, notes, rate, frames, timing_ms, timing_seed)
    events = allocate(list(zip(notes, take.gestures, strict=True)), setup, take.contact, rate)
    if timing_ms:
        from .section import humanize

        events = humanize(events, rate, frames, timing_ms, timing_seed)
    n, state, rotation, bridge, slots, lengths, rngs = _bank(take, rate)
    starts = defaultdict(list)
    ends = defaultdict(list)
    damp = defaultdict(list)
    previous = {}
    for e in events:
        name = e.string.name
        starts[e.start].append(e)
        ends[e.stop].append(e)
        if e.note.articulation in ("muted", "staccato") or e.gesture.technique in (
            "spiccato",
            "detache",
        ):
            damp[e.stop].append(name)
        if name in previous and not e.linked:
            damp[max(previous[name].start + 1, e.start - round(0.018 * rate))].append(name)
        previous[name] = e
    active = {}
    damping = set()
    boundaries = sorted({0, frames, *starts, *ends, *damp})
    output = np.zeros((len(take.pickups) + 1, frames))
    # One projection for radiated force, then one per electrical path.
    surface = np.zeros(frames)
    matrix = np.zeros((len(output), len(state)))
    magnetic = [i for i, p in enumerate(take.pickups, 1) if p.magnetic]
    sensors = np.empty((len(magnetic), len(state)))
    displacement = state.imag
    velocity = state.real
    strength = 0.012 * setup.coupling * take.body.mobility
    stroke = {}
    for first, last in pairwise(boundaries):
        for e in ends[first]:
            name = e.string.name
            del active[name]
            slot = slots[name]
            lengths[name] = e.string.at(e.pitch(1))
            _, r, b = _modes(lengths[name], setup, rate)
            rotation[slot] = bridge[slot] = 0
            rotation[slot][: len(r)] = r
            # Retain the last radiation shape during free decay. An abrupt
            # return to a flat transfer can expose harmonics at lift-off.
            if name in stroke and not e.connects:
                power, point = stroke.pop(name)
                current = lengths[name]
                b = b * _bow_response(np.arange(1, len(b) + 1), current.hz, point, power)
            bridge[slot][: len(r)] = b
        damping.update(damp[first])
        for e in starts[first]:
            name = e.string.name
            damping.discard(name)
            active[name] = Motion.make(e, rate, rngs[name])
        step = max(1, round(rate * 0.003)) if active else last - first
        for start in range(first, last, step):
            end = min(start + step, last)
            bows = []
            plucks = []
            for name in damping:
                slot = slots[name]
                _, r, _ = _modes(lengths[name], setup, rate)
                rotation[slot][: len(r)] = r * math.exp(-420 / rate)
            for name, m in active.items():
                e = m.event
                k = start - e.start
                u = k / (e.stop - e.start)
                length = lengths[name] = e.string.at(e.pitch(u))
                modes, r, b = _modes(length, setup, rate)
                slot = slots[name]
                used = slice(slot.start, slot.start + len(r))
                rotation[slot] = bridge[slot] = 0
                mute = e.value("mute", u, e.contact.mute)
                r *= np.exp(-mute * (19 + 4 * modes) / rate)
                if e.gesture.technique == "pizzicato":
                    # A finger displaces the string laterally. As the extra tension
                    # relaxes, pitch settles and the bright edge dies before the body.
                    elapsed = k / rate
                    pitch = 2 ** (0.016 * e.note.velocity**2 * math.exp(-elapsed / 0.030))
                    r *= np.exp(1j * np.angle(r) * (pitch - 1) - (1.8 + 0.88 * modes) / rate)
                if name in damping:
                    r *= math.exp(-420 / rate)
                if e.note.articulation == "harmonic":
                    r[::2] *= math.exp(-750 / rate)
                rotation[used] = r
                bridge[used] = b
                # The listener also hears the scrape radiated directly by the
                # instrument. Keep this path out of the magnetic signal.
                surface[start:end] += m.texture(k, end - start, rate)
                shape, point = spatial(length, modes, m, u)
                if e.contact.gesture == "bow":
                    impedance = math.sqrt(length.kg_per_m * length.tension_n)
                    effort = 0.68 * abs(m.speed[k]) / 0.19 + 0.32 * m.force[k] / (0.46 * impedance)
                    target = min(1.22, effort)
                    prior_effort = stroke[name][0] if name in stroke and (k or e.linked) else 0.0
                    effort = prior_effort + (target - prior_effort) * (
                        -math.expm1((start - end) / (rate * 0.018))
                    )
                    response = _bow_response(modes, length.hz, point, effort)
                    stroke[name] = (effort, point)
                    bridge[used] *= response
                    # The initial catch deflects the lowest free mode before slip.
                    # Suppress higher-mode capture without prescribing its period.
                    rotation[used][1:] *= math.exp(-19 / rate)
                    if k == 0 and not e.linked and not e.gesture.force_n:
                        z = 1 if e.note.articulation == "harmonic" else 0
                        if z < len(modes):
                            attack = min(len(m.speed), max(2, round(rate * 0.025)))
                            speed = m.speed[attack - 1]
                            if m.force[attack - 1] > 0 and m.force[1] > 0:
                                catch = (
                                    speed * math.sqrt(length.kg_per_m * length.length_m / 2) * 1.7
                                )
                                velocity[used][z] += catch
                    bows.append(
                        (velocity[used], friction(m, shape, length, u, rate, k, k + end - start))
                    )
                else:
                    attack = pick(length, modes, m, shape, point, setup.action_mm)
                    if k < len(m.release):
                        plucks.append((displacement[used], attack, m.release[k : k + end - start]))
                    # A short scrape at release, plus finger travel along the wrap.
                    scrape = 0.145 if e.gesture.technique == "slap" else 0.046
                    if e.gesture.technique in ("hammer", "pull", "slide", "bar"):
                        scrape += 0.027
                    if k < rate * 0.037 or e.gesture.technique == "slide":
                        t = np.arange(k, k + end - start) / rate
                        grain = m.grain[k : k + end - start] * (
                            scrape * np.exp(-t / 0.008)
                            + (0.0015 if e.gesture.technique == "slide" else 0)
                        )
                        plucks.append((velocity[used], shape * 0.002 * e.note.velocity, grain))
            # The matrix exponential of -g bbᵀ is a contraction even when
            # all strings terminate on the same highly mobile body.
            norm = bridge @ bridge
            load = bridge * (-np.expm1(-strength * norm / rate) / norm)
            matrix[0, :n] = take.body.direct * bridge[:n]
            matrix[0, n:] = -bridge[n:] * 3.8
            for row, pickup in zip(matrix[1:], take.pickups, strict=True):
                sense(row, pickup, setup, slots, lengths, bridge, n)
            if magnetic:
                sensors[:] = matrix[magnetic]
                matrix[magnetic] = 0
            for i in range(start, end):
                state *= rotation
                for v, bow in bows:
                    bow(v, i - start)
                for target, weights, samples in plucks:
                    if i - start < len(samples):
                        target += weights * samples[i - start]
                output[:, i] = matrix @ displacement
                if magnetic:
                    output[magnetic, i] = sensors @ velocity
                displacement -= load * (bridge @ displacement)
    stem = (
        finish(output, take.pickups, rate, take.score.seed)
        if take.pickups
        else radiation(take.body, output[0], surface, rate)
    )
    return signal.sosfilt(
        signal.butter(2, [25, min(10000, 0.41 * rate)], "bandpass", fs=rate, output="sos"), stem
    )


def radiation(body, force, surface, rate):
    """Radiation varies with the plate mode, even at a fixed saddle force."""
    # Modal velocities radiate through unequal areas. Keep a quiet broadband
    # path for mechanical contact sounds that miss the strong resonances.
    dry = 0.72 * force + surface
    for mode in body.modes:
        b, a = signal.iirpeak(mode.hz, mode.q, fs=rate)
        dry += 0.72 * mode.gain * signal.lfilter(b, a, force + surface)
    return dry
