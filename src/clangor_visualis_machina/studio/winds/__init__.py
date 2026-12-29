"""Studio wind family. Keep the score vocabulary independent of the audio solvers."""

from ..arrangement import bounded

BRASS = frozenset({"trumpet", "trombone", "tuba"})
NEW = BRASS | {"concert-flute"}
LEGACY = {"tenor-sax", "baritone-sax", "clarinet", "bass-clarinet", "flute"}
WINDS = NEW | LEGACY | {"sax", "blackthorn"}
KNOBS = ("breath", "tongue", "embouchure", "air", "bend")
RANGES = {
    "concert-flute": (59, 96),
    "flute": (59, 96),
    "trumpet": (52, 82),
    "trombone": (40, 72),
    "tuba": (28, 58),
    "baritone-sax": (36, 69),
    "tenor-sax": (42, 74),
    "clarinet": (50, 91),
    "bass-clarinet": (34, 79),
}


def validate(patch):
    """Check the pressure, articulation and color of a brass or concert flute patch."""
    if not isinstance(patch, dict):
        raise ValueError("expected a wind synth table")
    for key, value in patch.items():
        if key not in KNOBS or not bounded(value, 0, 1):
            raise ValueError(f"wind synth expects {', '.join(KNOBS)} in [0,1], got {key}")


def chair(note):
    """Resolve the load independently of the Studio member's player identity."""
    if note.instrument == "sax":
        return (note.synth or {}).get("model", "tenor") + "-sax"
    if note.instrument == "blackthorn":
        return "bass-clarinet" if (note.synth or {}).get("model") == "bass" else "clarinet"
    return note.instrument


def check_keys(note):
    """Check all fingerings on one connected line, in sounding MIDI."""
    if note.instrument not in RANGES:
        return
    lo, hi = RANGES[note.instrument]
    keys = [note.sounding_midi]
    if note.line:
        keys.extend(key for _, key in note.line.steps)
    if any(not lo <= key <= hi for key in keys):
        raise ValueError(f"{note.instrument} needs sounding MIDI {lo} to {hi}")
