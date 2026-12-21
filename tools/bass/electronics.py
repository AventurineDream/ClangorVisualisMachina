"""Bass-wide control movements after physical sensing, shared by ringing strings."""

from dataclasses import dataclass, replace

import numpy as np
from hands import points
from impact import impacts
from scipy import signal

from clangor_visualis_machina.studio.strings.performance import Take
from clangor_visualis_machina.studio.strings.setup import bounded

# Neutral positions. Blend is enabled only for an explicitly selected pickup pair.
KNOBS = {
    "volume": 1,
    "tone": 1,
    "blend": 0.5,
    "drive": 0,
    "bass": 0.5,
    "middle": 0.5,
    "treble": 0.5,
}


def automation(defaults, curves, moves, beat, pickups):
    """Compile absolute beat curves and latched knob changes in onset seconds."""
    result = {}
    for key in sorted(set(defaults) | set(curves) | set(moves)):
        if key not in KNOBS:
            raise ValueError(f"unknown knob {key}, choose from {', '.join(KNOBS)}")
        if key == "blend" and len(pickups) != 2:
            raise ValueError("blend needs two pickups, e.g. preset='wire'")
        start = defaults.get(key, KNOBS[key])
        bounded(key, start, 0, 1)
        if key in curves:
            if key in moves:
                raise ValueError(f"choose a beat curve or note moves for {key}")
            path = points(key, curves[key], (0, 1), 3600 / beat)
            timed = [(t * beat, v) for t, v in path]
            if timed[0][0] > 0:
                timed.insert(0, (0, start))
        else:
            timed = [(0, start)]
            last = None
            for t, v in sorted(moves.get(key, []), key=lambda pair: pair[0]):
                bounded(key, v, 0, 1)
                prev, old = timed[-1]
                if t == last:
                    raise ValueError(f"set {key} only once at a chord onset")
                last = t
                if t == 0:
                    timed = [(0, v)]
                else:
                    if t - 0.006 > prev:
                        timed.append((t - 0.006, old))
                    timed.append((t, v))
        result[key] = tuple(zip(*timed, strict=True))
    return result


@dataclass(frozen=True, slots=True)
class BassTake(Take):
    """Keep v0.1 rendering exact unless the player requests onboard controls."""

    controls: dict | None = None

    def render(self, rate=44100):
        """Use the same seeded motion for both pickup paths when blending."""

        def sensed(take):
            return impacts(take, rate, Take.render(take, rate))

        controls = self.controls or {}
        if "blend" in controls and len(controls["blend"][0]) == 1:
            mix = controls["blend"][1][0]
            pair = tuple(
                replace(p, volume=p.volume * w)
                for p, w in zip(self.pickups, (1 - mix, mix), strict=True)
            )
            x = sensed(replace(self, pickups=pair))
        elif "blend" in controls:

            def solo(index):
                sensors = tuple(
                    p if i == index else replace(p, volume=0) for i, p in enumerate(self.pickups)
                )
                return sensed(replace(self, pickups=sensors))

            x = solo(0)
            fade = np.interp(np.arange(len(x)) / rate, *controls["blend"])
            x = x * (1 - fade) + solo(1) * fade
        else:
            x = sensed(self)
        if not controls:
            return x

        def value(key):
            times, values = controls[key]
            if len(times) == 1:
                return values[0]
            return np.interp(np.arange(len(x)) / rate, times, values)

        if "tone" in controls:
            # A separate master treble cut leaves the pickup's load and cable intact.
            dark = signal.sosfilt(signal.butter(2, 390, fs=rate, output="sos"), x)
            x = dark + value("tone") * (x - dark)
        if controls.keys() & {"bass", "middle", "treble"}:
            # Complementary bands sum exactly at the neutral setting.
            low, high = [
                signal.sosfilt(signal.butter(1, f, fs=rate, output="sos"), x) for f in (155, 1300)
            ]
            for key, band in (("bass", low), ("middle", high - low), ("treble", x - high)):
                if key in controls:
                    x = x + band * (10 ** ((value(key) - 0.5) * 24 / 20) - 1)
        if "drive" in controls:
            drive = value("drive")
            gain = 1 + 1600 * drive**2
            # Oversample only the soft clipper. Leave the linear path unfiltered.
            shaped = (
                signal.resample_poly(np.tanh(signal.resample_poly(x * gain, 4, 1)), 1, 4) / gain
            )
            x = x + (shaped - x) * drive
        if "volume" in controls:
            x = x * value("volume")
        return x
