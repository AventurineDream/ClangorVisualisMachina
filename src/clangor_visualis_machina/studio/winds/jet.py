"""Drive Carbon's jet and bore from one performed Studio line."""

import numpy as np

from ..drums import RATE
from ..performance import values
from ..wavetable import _stage
from .adapter import FluteNote, FluteScore
from .model import FluteParams, synthesize_score


def flute(note, feed):
    """Carry the waveguide across slurred fingerings. Gate on real pressure."""
    steps = (note.line.steps if note.line else ()) or ((0, note.sounding_midi),)
    ends = [k for k, _ in steps[1:]] + [note.gate]
    patch = note.synth or {}
    notes = []
    for i, ((at, key), end) in enumerate(zip(steps, ends, strict=True)):
        fractions = np.linspace(0, 1, 33)
        t = at + fractions * (end - at)
        lanes = dict(values(note, t))

        def curve(name, default, lanes=lanes, fractions=fractions):
            v = lanes.get(name, patch.get(name, default))
            return tuple(
                zip(fractions.tolist(), np.broadcast_to(v, fractions.shape).tolist(), strict=True)
            )

        notes.append(
            FluteNote(
                midi=key,
                onset_seconds=at,
                duration_seconds=end - at,
                articulation="legato" if i else "tongued",
                embouchure=curve("embouchure", 0.5),
                bend=curve("bend", 0.5),
                air=curve("air", 0.34),
                tongue=curve("tongue", 0.48)[0][1],
                glide_ms=min(40, note.line.glide * 1000) if note.line else 22,
            )
        )
    score = FluteScore("Studio", tuple(notes), sample_rate=RATE, seed=feed.seed, tail_seconds=0.32)
    frames = round(score.total_seconds * RATE)
    sound = synthesize_score(
        score,
        FluteParams(upper_air=0.74, vent_switch=True),
        delivered=feed.pressure[:frames],
        jaw_cents=feed.jaw[:frames],
    )
    return _stage(note, sound * 10 ** (-9.2 / 20), RATE)
