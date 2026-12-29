"""Measure isolated dry notes before listening gain, with no drums or room."""

import json

import numpy as np
from bass import phrase, render
from scipy.signal import periodogram


def db(x):
    """Return RMS dB relative to unit amplitude."""
    return round(float(10 * np.log10(np.maximum(np.mean(x * x), 1e-24))), 2)


def check(voice, fret, velocity=0.8, play="fingerstyle", rate=44100):
    """Find the strongest fundamental-region peak and compare timed RMS windows."""
    take = phrase(
        [dict(at=0, beats=4, voice=voice, fret=fret, velocity=velocity, play=play)],
        tempo=120,
        tail=0.5,
    )
    x = render(take, rate)
    note = take.score.notes[0]
    expected = 440 * 2 ** ((note.midi - 69) / 12)

    def window(start, stop):
        return x[round(rate * start) : round(rate * stop)]

    attack = window(0, 0.1)
    result = dict(
        voice=voice,
        fret=fret,
        velocity=velocity,
        play=play,
        rate=rate,
        peak_dbfs=round(float(20 * np.log10(np.max(abs(x)))), 2),
        attack_dbfs=db(attack),
        gate_s=note.gate,
        after_gate_dbfs=db(window(note.gate + 0.05, note.gate + 0.15)),
    )
    if play != "fingerstyle":
        return result
    freq, power = periodogram(window(0.08, 1.08), rate, window="hann", nfft=16 * rate)
    band = np.flatnonzero((freq > expected * 0.7) & (freq < expected * 1.3))
    k = band[power[band].argmax()]
    a, b, c = np.log(power[k - 1 : k + 2])
    hz = (k + 0.5 * (a - c) / (a - 2 * b + c)) / 16
    rms = [db(window(i / 10, (i + 1) / 10)) for i in range(25)]
    drop = next((i / 10 for i in range(2, len(rms)) if rms[i] <= rms[1] - 20), None)
    result.update(
        hz=round(float(hz), 4),
        cents=round(float(1200 * np.log2(hz / expected)), 3),
        sustain_dbfs=rms[1],
        one_second_dbfs=rms[11],
        drop20_window_s=drop,
    )
    return result


if __name__ == "__main__":
    results = [check("E", 5, v) for v in (0.3, 0.55, 0.8, 1.0)]
    results += [
        check("E", 0),
        check("A", 0),
        check("D", 7),
        check("G", 12),
        check("E", 5, rate=32000),
    ]
    results += [check("E", 5, play=p) for p in ("mute", "ghost", "pick", "slap")]
    print(json.dumps(results, indent=2))
