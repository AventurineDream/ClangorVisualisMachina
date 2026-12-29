"""Replay the sustain and interruption comparisons on the two experimental wind voices."""

import argparse
from dataclasses import replace
from pathlib import Path

import numpy as np
from play import match, pitch, prepare, save
from trumpet import RATE, ROOT
from winds import perform_line, read_line, record


def middle(x):
    """Extract seconds 1 to 4, fading only 15 ms at each cut for independent playback."""
    y = x[RATE : 4 * RATE].copy()
    fade = np.sin(np.linspace(0, np.pi / 2, round(0.015 * RATE))) ** 2
    y[: len(fade)] *= fade
    y[-len(fade) :] *= fade[::-1]
    return y


def movement(x, midi):
    """Estimate pitch and level from 80 ms Hann windows, advancing every 10 ms."""
    # Interpolate log magnitude at the local fundamental. Use the unfaded centre.
    width = round(0.08 * RATE)
    hop = RATE // 100
    hz = 440 * 2 ** ((midi - 69) / 12)
    size = 16384
    k = round(size * hz / RATE)
    window = np.hanning(width)
    levels, cents = [], []
    for start in range(RATE, 4 * RATE - width + 1, hop):
        piece = x[start : start + width]
        levels.append(10 * np.log10(1e-14 + np.average(piece**2, weights=window)))
        spectrum = abs(np.fft.rfft(piece * window, n=size))
        peak = k - 6 + np.argmax(spectrum[k - 6 : k + 7])
        if spectrum[peak] < max(1e-5, 0.12 * spectrum.max()):
            raise ValueError("weak fundamental in long tone")
        a, b, c = np.log(spectrum[peak - 1 : peak + 2])
        offset = 0.5 * (a - c) / (a - 2 * b + c)
        cents.append(1200 * np.log2((peak + offset) * RATE / (size * hz)))

    def span(values):
        return round(float(np.diff(np.percentile(values, [5, 95]))[0]), 2)

    # Dominant level rhythm between 0.5 and 8 Hz. Omit a flat control.
    level = np.asarray(levels)
    modulation = abs(np.fft.rfft(np.hanning(len(level)) * (level - level.mean()), n=2000))
    return dict(
        median_cents=round(float(np.median(cents)), 2),
        pitch_span_cents=span(cents),
        level_span_db=span(levels),
        level_rate_hz=round(float(10 + np.argmax(modulation[10:161])) / 20, 2)
        if span(levels) > 1
        else None,
    )


def replay(out):
    """Reopen every score, player, habit and setup on both render passes."""
    out = prepare(out)
    takes = {}
    long = read_line(ROOT / "long-tone.toml")
    cough = read_line(ROOT / "interruption.toml")
    if not cough.cough or long != replace(cough, cough=0, cough_seed=None):
        raise ValueError("match the long tone and interruption controls")
    if len(long.notes) != 1 or long.notes[0].start or long.notes[0].end < 4.5 * RATE:
        raise ValueError("use a single long tone starting at zero, at least 4.5 s")

    def take(horn, name, suffix="", score="long-tone", clip=False, **edits):
        def load():
            return replace(read_line(ROOT / f"{score}.toml"), **edits)

        label = f"{horn}-{name}{suffix}"
        line = load()
        x = record(out, takes, label, line, lambda: perform_line(load(), name, horn))
        takes[label]["score"] = score
        takes[label]["overrides"] = edits
        if clip:
            takes[label]["middle"] = movement(x, line.notes[0].midi)
            takes[label + "-middle"] = dict(
                source=label,
                seconds=[1, 4],
                fade_ms=15,
                raw=save(out / "raw", label + "-middle", middle(x)),
            )
        return x

    for horn in ["trumpet", "tenor"]:
        for name in ["rowan", "mica"]:
            take(horn, name, "-still", clip=True, motion=0)
            take(horn, name, clip=True)
            take(horn, name, "-phrase", "after-hours")
        # Keep one body and change only the learned habit, on a second seed.
        take(horn, "rowan", "-A", clip=True, seed=211, habit="mica")
        take(horn, "rowan", "-B", clip=True, seed=211, habit="rowan")
        clean = take(horn, "ember", "-clean")
        alternate = 17 if cough.cough_seed == 3 else 3
        for seed in [alternate, cough.cough_seed]:
            label = f"-cough-{seed}"
            x = take(horn, "ember", label, "interruption", cough_seed=seed)
            current = takes[f"{horn}-ember{label}"]
            events = current["player"]["reflex"]["events"]
            if events:
                start = int((events[0]["start_s"] - 0.005) * RATE)
                if not np.array_equal(x[:start], clean[:start]):
                    raise RuntimeError("cough changed preceding audio")
                # Exclude the interruption and the scored taper from the recovery check.
                end = long.notes[0].end - round(0.18 * RATE)
                recovered = round((events[-1]["start_s"] + 0.86) * RATE)
                current["recovery_cents"] = pitch(
                    x[max(recovered, end - round(0.37 * RATE)) : end], long.notes[0].midi
                )
            elif not np.array_equal(clean, x):
                raise RuntimeError("empty cough draw changed the audio")
    return match(out, dict(sample_rate=RATE, takes=takes))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    replay(parser.parse_args().out)
