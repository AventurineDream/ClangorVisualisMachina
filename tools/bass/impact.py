"""Optional short string-to-fret contact for the isolated bass, ahead of the preamp."""

import numpy as np

from clangor_visualis_machina.studio.strings.playing import allocate


def _bounce(event, take, rate, count):
    """Project a brief, dispersive rebound through the selected pickups."""
    n = event.note
    length = event.string.at(event.pitch(0))
    blade = event.gesture.play == "pick"
    pop = event.gesture.play == "pop"
    v = n.velocity
    rng = np.random.default_rng([take.score.seed, 9403, *event.string.name.encode(), event.start])
    # Time to reach a fret shortens with stronger blows and lower string action.
    lag = (0.00065 + 0.00072 * take.setup.action_mm / (0.45 + v)) * rng.uniform(0.82, 1.18)
    if blade:
        lag = 0.0005 * (event.contact.attack_ms or 0.58)
    t = np.arange(count) / rate
    f0 = length.hz * 2 ** (take.setup.tuning_cents / 1200)
    modes = np.arange(1, 81)
    hz = modes * f0 * np.sqrt((1 + length.inharmonicity * modes**2) / (1 + length.inharmonicity))
    use = (hz > 380) & (hz < min(6200, 0.38 * rate))
    modes, hz = modes[use], hz[use]
    if not len(hz):
        return np.zeros(count)
    # Contact close to a fret excites a cluster of high partials. Their phases,
    # contact point and rebound time vary per stroke, independently of #88 noise.
    center = (2300 if pop else 1450) * (0.7 + 0.5 * v)
    point = 0.94 + rng.uniform(-0.012, 0.012)
    if blade:
        center = 1250
        point = event.value("position", 0, event.contact.position)
    weights = np.exp(-0.5 * (np.log(hz / center) / 0.64) ** 2)
    weights *= np.sin(np.pi * modes * point)
    weights /= max(1, np.linalg.norm(weights))
    phase = rng.normal(0, 0.48, len(hz))
    if blade:
        phase = 1.25 + rng.normal(0, 0.9 * event.contact.noise, len(hz))
    motion = np.zeros((len(hz), count))
    rebound = lag + rng.uniform(0.0025, 0.0055)
    pulses = [(lag, 1)] if blade else [(lag, 1), (rebound, -0.52 * v)]
    for delay, strength in pulses:
        elapsed = np.maximum(t - delay, 0)
        decay = (0.028 if blade else 0.006 + 0.010 * v) / (1 + hz[:, None] / 4300)
        motion += (
            strength
            * np.sin(2 * np.pi * hz[:, None] * elapsed + phase[:, None])
            * ((1 - np.exp(-elapsed / 0.00025)) * np.exp(-elapsed / decay))
        )
    scale = event.gesture.impact * v**1.85 * (0.040 if pop else 0.017)
    if blade:
        # Thin strings yield further at release. Limit the correction on high courses.
        compliance = min(1.85, (2.667 / event.string.gauge_mm) ** 1.15)
        scale = compliance * 0.007 * v**1.25 / (1 + ((event.contact.attack_ms or 0.58) / 0.75) ** 2)
    scale *= (2.4 / take.setup.action_mm) ** 0.35 * (
        1 - 0.75 * event.value("mute", 0, event.contact.mute)
    )
    result = np.zeros(count)
    mm = 1000 * length.length_m
    for pickup in take.pickups:
        gain = dict(pickup.balance).get(event.string.name, 1)
        if pickup.magnetic:
            if pickup.position_mm + pickup.spacing_mm / 2 >= mm:
                continue
            sense = pickup.weights(modes, mm) * pickup.magnet * (2.5 / pickup.height_mm) ** 1.4
        else:
            sense = pickup.pressure * np.cos(np.pi * modes * pickup.position_mm / mm)
        signal = np.sum((weights * sense)[:, None] * motion, axis=0)
        result += pickup.filter(signal, rate) * gain
    return result * scale * np.minimum(1, (count - 1 - np.arange(count)) / (0.005 * rate))


def impacts(take, rate, stem):
    """Add local impacts only. The solver's sustained motion and RNG are untouched."""
    if not any(g.impact or g.blade for g in take.gestures):
        return stem
    pairs = list(zip(take.score.notes, take.gestures, strict=True))
    for e in allocate(pairs, take.setup, take.contact, rate):
        if (e.gesture.impact or e.gesture.blade) and not e.linked:
            count = min(round((0.080 if e.gesture.blade else 0.045) * rate), e.stop - e.start)
            stem[e.start : e.start + count] += _bounce(e, take, rate, count)
    return stem
