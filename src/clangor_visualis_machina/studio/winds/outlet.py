"""A shared off-axis cough, driven by the same closure and flow as the instrument."""

import numpy as np
from scipy import signal

from .habits import ease


def outlet(motion, air, fold):
    """Radiate the expulsion, changing throat color and irregular voiced release."""
    rate, count = motion.rate, motion.count
    sound = np.zeros(count)
    if not motion.events:
        return sound
    rng = np.random.default_rng([motion.seed, 99, 14])
    for event in motion.events:
        stretch = event["stretch"]
        for part in range(1 + event["double"]):
            start = round((event["start_s"] + (0.21 * part + 0.061) * stretch) * rate)
            stop = min(count, start + round(0.36 * stretch * rate))
            frames = np.arange(start, stop)
            t = (frames - start) / (rate * stretch)
            flow = np.interp(frames, air.frame, air.flow)
            opening = 1 - np.interp(frames, air.frame, motion.close)
            # A brief dry catch opens into resonant air. The second expulsion
            # begins at a smaller aperture and has less low-end voicing.
            push = np.interp(frames, air.frame, motion.push)
            air_gate = np.minimum(1, flow / 0.16) * opening
            n = rng.standard_normal(len(t))
            knots = np.arange(0, 0.38, 0.006)
            roughness = np.interp(t, knots, rng.uniform(0.58, 1.32, len(knots)))
            burst = np.exp(-t / rng.uniform(0.044, 0.066))
            decay = ease((0.34 - t) / 0.19)
            mouth = ease((t + 0.03 * part) / rng.uniform(0.145, 0.19))
            # Keep the original irregular fold clock. Excite a pair of broad,
            # moving resonances with turbulence and individual fold pulses.
            source = n * (0.51 * push + 0.98 * burst + 0.49) * roughness + 0.17 * fold[start:stop]
            scale = np.clip((motion.voice / 140) ** 0.3, 0.82, 1.25) * rng.uniform(0.94, 1.06)

            def peak(freq, q, scale=scale, source=source):
                return signal.lfilter(*signal.iirpeak(freq * scale, q, fs=rate), source)

            open_vowel = 1.28 * peak(805, 4.1) + 0.75 * peak(1470, 5) + 0.38 * peak(2870, 4)
            closing = 1.32 * peak(455, 3.5) + 0.88 * peak(1100, 4.1) + 0.2 * peak(2450, 5)
            body = (1 - mouth) * open_vowel + mouth * closing
            hiss = signal.sosfilt(
                signal.butter(2, [1800, 6200], fs=rate, btype="bandpass", output="sos"), n
            )
            # Voicing catches late as the expelled jet slows. Reuse the fold
            # pulses, with a low resonance under the fading vowel. The second
            # release opens less, so the initial transient cannot repeat intact.
            catch = ease((t - 0.018) / 0.041) * ease((0.245 - t) / 0.13)
            core = signal.sosfilt(
                signal.butter(2, [85, 580], fs=rate, btype="bandpass", output="sos"),
                fold[start:stop],
            )
            rasp = signal.lfilter(*signal.iirpeak(650 * scale, 3, fs=rate), fold[start:stop])
            tail = catch * (0.036 * core + 0.125 * rasp) * (0.7 + 0.3 * roughness)
            sound[start:stop] += (
                (0.72 if part else 1)
                * event["strength"]
                * air_gate
                * ease(t / 0.005)
                * decay
                * (0.27 * body + (0.052 * burst + 0.027 * push + 0.017) * hiss + tail)
            )
    return sound
