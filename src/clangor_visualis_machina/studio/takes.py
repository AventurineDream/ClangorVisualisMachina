"""A bounded per-session cache of deterministic synth performances."""

from collections import OrderedDict
from dataclasses import replace

from . import grand
from .instruments import noise_frames


class VoiceCache:
    """Share identical phrases across repeats, solos and comparison mixes."""

    def __init__(self, limit=96 * 1024**2):
        self.limit = limit
        self.bytes = 0
        self.voices = OrderedDict()
        self.hits = 0

    def render(self, note, rng, phrase, tempo, synth):
        """Render one voice or reuse an exact performance with the same patch."""
        if (
            note.instrument
            not in ("wavetable", "subtractive", "vector", "additive", "sax", "blackthorn")
            or self.limit <= 0
        ):
            return synth(note, rng, phrase, tempo=tempo)
        # The patch uses its own deterministic seeds. Only the legacy shared
        # noise draw depends on event order. Never cache coupled returns.
        # A bass or alto key may be outside the default tenor range. Keep
        # the model during Note validation and snapshot the full patch below.
        model = None
        if note.instrument == "blackthorn":
            model = {"model": (note.synth or {}).get("model", "soprano")}
        elif note.instrument == "sax":
            model = {"model": (note.synth or {}).get("model", "tenor")}
        key = (
            tempo,
            replace(note, time=0, microtiming=0, synth=model, play=None),
            repr(note.synth),
            repr(note.play),
        )
        if key in self.voices:
            rng.standard_normal(noise_frames(note))
            self.voices.move_to_end(key)
            self.hits += 1
            return self.voices[key]
        voice = synth(note, rng, phrase, tempo=tempo)
        return self._store(key, voice)

    def piano(self, notes, points, duration, rate):
        """Reuse a piano take only with the same strikes, pedal and setup."""
        key = ("grand-piano", tuple(notes), repr(notes[0].synth), repr(points), duration, rate)
        if key in self.voices:
            self.hits += 1
            self.voices.move_to_end(key)
            return self.voices[key]
        return self._store(key, grand.render(notes, points, duration, rate))

    def _store(self, key, voice):
        if voice.nbytes <= self.limit:
            while self.voices and (
                self.bytes + voice.nbytes > self.limit or len(self.voices) >= 512
            ):
                self.bytes -= self.voices.popitem(last=False)[1].nbytes
            self.voices[key] = voice
            self.bytes += voice.nbytes
        return voice
