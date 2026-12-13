"""Turn play-along key presses into notes, expression changes and visual events.

`Performer` is the play-along state machine. It is called from the terminal
reader thread as keys arrive and read from the render loop for the HUD, so every
public method takes one lock and returns quickly; sound happens in the engine
process, reached through the `send` callable.

Key releases. Terminals that speak the kitty keyboard protocol report each
release, so a note lasts exactly as long as its key is held. Other terminals
only repeat the last held key, so a release is inferred: a key that stops
repeating has been let go. The repeat delay is learned from the first held key
(and saved), after which a deliberate restrike is told apart from the start of
auto-repeat by timing. Until then a held key may restrike once. Holding chords
needs the protocol or the sustain latch, because legacy terminals repeat only
the newest key.

Times are monotonic seconds. MIDI notes are integers; velocities run 0 to 1.
"""

from __future__ import annotations

import threading
import time
from collections import deque
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from typing import Any

from .keyboard import NOTE_KEYS, control_for, instrument_for, note_for, note_name
from .keys import MusicalKey
from .patches import BandInstruments, Patch
from .synth import SPACE_NAMES, VIBRATO_NAMES

DYNAMICS: tuple[tuple[str, float], ...] = (
    ("pp", 0.25),
    ("p", 0.38),
    ("mp", 0.5),
    ("mf", 0.64),
    ("f", 0.8),
    ("ff", 0.95),
)
ACCENT = 0.18
TONE_STEPS = 4  # [ and ] move tone in quarters of the full dark-to-bright swing.
KEY_MODES = ("free", "in key", "snap")
BEND_SEMITONES = 2.0
# Legacy terminals: the fastest repeat interval a finger can make on one key.
# Anything closer than this on the same key is auto-repeat.
_REPEAT_MAX_S = 0.12
# A first repeat lands within this window around the learned delay.
_DELAY_EARLY_S, _DELAY_LATE_S = 0.03, 0.06
_DEFAULT_DELAY_S = 0.5
_TOAST_S = 1.6
# Controls that flip or cycle a setting, as opposed to stepping one.
_TOGGLES = frozenset({"sustain", "vibrato", "space", "key_lock", "help", "silence"})


@dataclass
class _Held:
    """One physical key that is sounding, or that key lock silenced."""

    key: str
    note: int | None
    midi: int
    pressed: float
    seen: float
    slot: int
    repeating: bool = False
    # Seconds since the same key's previous press when this note restruck it:
    # if fast repeats follow, that gap was the terminal's auto-repeat delay.
    restrike: float | None = None


@dataclass(frozen=True, slots=True)
class Activity:
    """A note event for the visuals: ``on`` or ``off`` at monotonic time ``at``."""

    kind: str
    note: int
    midi: int
    velocity: float
    slot: int
    at: float


@dataclass(frozen=True)
class View:
    """What the HUD shows, copied out under the lock.

    Attributes:
        band: Band name of the instrument set.
        names: Instrument names in key order.
        slot: Selected instrument, zero-based.
        base: MIDI note the ``a`` key plays now.
        playable: For each note key in `NOTE_KEYS` order, inside the range.
        in_key: For each note key, allowed by the key (True when no key).
        held: Note keys sounding now (or held silent by key lock).
        sustained: Note keys ringing on the sustain latch.
        dynamic: Dynamic marking such as ``mf``.
        tone: Tone step, -4 (dark) to 4 (bright).
        vibrato: ``off``, ``natural`` or ``deep``.
        space: ``dry``, ``room``, ``hall`` or ``echo``.
        sustain: Sustain latch on.
        key_mode: ``free``, ``in key`` or ``snap``.
        key_label: The movement's key, or empty when unknown.
        bend: Current bend in semitones.
        toast: Short message about the last change, or empty.
        help: Help panel open.
        enhanced: Key releases come from the terminal (kitty protocol).
    """

    band: str
    names: tuple[str, ...]
    slot: int
    base: int
    playable: tuple[bool, ...]
    in_key: tuple[bool, ...]
    held: frozenset[str]
    sustained: frozenset[str]
    dynamic: str
    tone: int
    vibrato: str
    space: str
    sustain: bool
    key_mode: str
    key_label: str
    bend: float
    toast: str
    help: bool
    enhanced: bool

    @property
    def instrument(self) -> str:
        """Name of the selected instrument."""
        return self.names[self.slot]

    @property
    def octave_name(self) -> str:
        """Name of the note the ``a`` key plays, such as ``C4``."""
        return note_name(self.base)


@dataclass
class Settings:
    """Play-along choices remembered per band, and the learned repeat delay.

    Attributes:
        slot: Selected instrument.
        octaves: Octave shift per instrument name.
        dynamic: Index into `DYNAMICS`.
        tone: Tone step.
        vibrato: Index into `VIBRATO_NAMES`.
        space: Index into `SPACE_NAMES`.
        key_mode: Index into `KEY_MODES`.
    """

    slot: int = 0
    octaves: dict[str, int] = field(default_factory=dict)
    dynamic: int = 3
    tone: int = 0
    vibrato: int = 1
    space: int = 1
    key_mode: int = 0

    def to_json(self) -> dict[str, Any]:
        """Return a JSON-safe dict."""
        return {
            "slot": self.slot,
            "octaves": dict(self.octaves),
            "dynamic": self.dynamic,
            "tone": self.tone,
            "vibrato": self.vibrato,
            "space": self.space,
            "key_mode": self.key_mode,
        }

    @classmethod
    def from_json(cls, data: Any) -> Settings:
        """Read saved settings, clamping every value and ignoring anything malformed."""
        if not isinstance(data, Mapping):
            return cls()

        def number(name: str, default: int, low: int, high: int) -> int:
            value = data.get(name, default)
            if type(value) is not int:
                return default
            return min(high, max(low, value))

        octaves = data.get("octaves", {})
        return cls(
            slot=number("slot", 0, 0, 4),
            octaves={
                str(k): min(3, max(-3, v))
                for k, v in (octaves.items() if isinstance(octaves, Mapping) else ())
                if type(v) is int
            },
            dynamic=number("dynamic", 3, 0, len(DYNAMICS) - 1),
            tone=number("tone", 0, -TONE_STEPS, TONE_STEPS),
            vibrato=number("vibrato", 1, 0, len(VIBRATO_NAMES) - 1),
            space=number("space", 1, 0, len(SPACE_NAMES) - 1),
            key_mode=number("key_mode", 0, 0, len(KEY_MODES) - 1),
        )


class Performer:
    """The play-along state machine; thread-safe.

    Args:
        instruments: The band's instruments.
        send: Delivers engine protocol events (see `engine.py`).
        settings: Saved choices for this band.
        repeat_delay: A previously learned legacy auto-repeat delay in seconds.
        clock: Monotonic clock; tests inject one.
    """

    def __init__(
        self,
        instruments: BandInstruments,
        send: Callable[[dict[str, Any]], None],
        *,
        settings: Settings | None = None,
        repeat_delay: float | None = None,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._lock = threading.RLock()
        self._send = send
        self._clock = clock
        self.settings = settings or Settings()
        self.repeat_delay = repeat_delay
        self.repeat_interval = 0.04
        self.enhanced = False
        self.key: MusicalKey | None = None
        self.sustain = False
        self.help = False
        self._held: dict[str, _Held] = {}
        self._latched: dict[str, _Held] = {}
        self._bend_key: _Held | None = None
        self._bend = 0.0
        self._next_note = 1
        self._toast = ("", 0.0)
        self._last_toggle = ("", 0.0)
        self.activity: deque[Activity] = deque(maxlen=512)
        self.instruments = instruments
        self._use(instruments)

    # -- setup ------------------------------------------------------------------

    def _use(self, instruments: BandInstruments) -> None:
        self.instruments = instruments
        self.settings.slot = min(self.settings.slot, len(instruments.instruments) - 1)
        self._send({"op": "patches", "patches": [p.to_json() for p in instruments.instruments]})
        self._send_expression()

    def set_instruments(self, instruments: BandInstruments, settings: Settings) -> None:
        """Switch to another band's instruments (a queue that crosses albums)."""
        with self._lock:
            self._release_everything()
            self.settings = settings
            self._use(instruments)

    def set_key(self, key: MusicalKey | None) -> None:
        """Set the playing movement's key for key lock."""
        with self._lock:
            self.key = key

    def set_tempo(self, bpm: float | None) -> None:
        """Time the echo to the playing movement."""
        if bpm and bpm > 0:
            self._send({"op": "tempo", "bpm": float(bpm)})

    @property
    def patch(self) -> Patch:
        """The selected instrument."""
        return self.instruments.instruments[self.settings.slot]

    def _shift(self) -> int:
        return self.settings.octaves.get(self.patch.name, 0)

    def _base(self) -> int:
        return self.patch.base + 12 * self._shift()

    def _send_expression(self) -> None:
        self._send(
            {
                "op": "expr",
                "tone": self.settings.tone / TONE_STEPS,
                "vibrato": self.settings.vibrato,
                "space": SPACE_NAMES[self.settings.space],
                "bend": self._bend,
            }
        )

    def _say(self, text: str, now: float) -> None:
        self._toast = (text, now + _TOAST_S)

    # -- keys -------------------------------------------------------------------

    def handle(self, key: Any, now: float | None = None) -> bool:
        """Act on one decoded key; return False for keys the caller should handle.

        Args:
            key: Decoded key text, optionally carrying ``event`` (``press``,
                ``repeat`` or ``release``) and ``shift`` attributes from the
                kitty keyboard protocol.
            now: Monotonic seconds; defaults to the clock.

        Returns:
            True when play-along used the key, including releases and silenced
            notes; False for Tab, Escape, Space, arrows left/right and the like.
        """
        if not isinstance(key, str):
            return False
        now = self._clock() if now is None else now
        event = getattr(key, "event", "press")
        if event == "release" and not self.enhanced:
            # A reported release proves the terminal sends them all: stop guessing.
            with self._lock:
                self.enhanced = True
        shift = bool(getattr(key, "shift", False))
        note = note_for(key, shift=shift)
        with self._lock:
            if note is not None:
                if event == "release":
                    self._key_up(note.key, now)
                else:
                    self._key_down(note.key, note.semitone, note.accent, now, event == "repeat")
                return True
            control = control_for(str(key))
            if control in ("bend_up", "bend_down"):
                self._bend_event(control, event, now)
                return True
            if event == "release":
                # Releases of controls and of caller keys change nothing.
                return control is not None or instrument_for(str(key)) is not None
            slot = instrument_for(str(key))
            if control in _TOGGLES or slot is not None:
                # Holding a toggle must not flicker it: ignore its repeats.
                last_key, last_at = self._last_toggle
                self._last_toggle = (str(key), now)
                if event == "repeat" or (last_key == key and self._toggle_repeats(now - last_at)):
                    return True
            if slot is not None:
                self._choose(slot, now)
                return True
            if control is not None:
                self._control(control, now)
                return True
        return False

    def set_enhanced(self, enhanced: bool) -> None:
        """Record whether the terminal reports key releases (kitty protocol flag 2)."""
        with self._lock:
            self.enhanced = enhanced

    def _key_down(self, key: str, semitone: int, accent: bool, now: float, repeat: bool) -> None:
        held = self._held.get(key)
        if held is not None:
            gap = now - held.seen
            if repeat or self._is_auto_repeat(held, gap):
                if not repeat:
                    if gap >= _REPEAT_MAX_S:
                        self.repeat_delay = gap  # Refine the learned delay.
                    elif held.repeating:
                        self.repeat_interval = 0.8 * self.repeat_interval + 0.2 * gap
                    elif held.restrike is not None and self.repeat_delay is None:
                        # Fast repeats right after a restrike: that restrike was
                        # really auto-repeat starting. Learn its delay.
                        self.repeat_delay = held.restrike
                held.repeating = True
                held.seen = now
                return
            restrike = gap if gap < 1.5 else None
            self._end(held, now)
        else:
            restrike = None
        if held is None and repeat:
            # A repeat for a key we never saw go down (play-along just opened
            # with it held): treat it as nothing rather than a surprise note.
            return
        latched = self._latched.pop(key, None)
        if latched is not None:
            self._stop(latched, now)
        midi = self._base() + semitone
        velocity = min(1.0, DYNAMICS[self.settings.dynamic][1] + (ACCENT if accent else 0.0))
        sounding = self._pitch(midi)
        held = _Held(
            key,
            None,
            sounding if sounding is not None else midi,
            now,
            now,
            self.settings.slot,
            restrike=restrike,
        )
        self._held[key] = held
        if sounding is None:
            return
        held.note = self._next_note
        self._next_note += 1
        self._send(
            {
                "op": "on",
                "id": held.note,
                "patch": held.slot,
                "midi": sounding,
                "vel": velocity,
                "t": now,
            }
        )
        self.activity.append(Activity("on", held.note, sounding, velocity, held.slot, now))

    def _pitch(self, midi: int) -> int | None:
        """Apply key lock and the instrument's range; None means stay silent."""
        mode = KEY_MODES[self.settings.key_mode]
        if self.key is not None and mode == "in key" and not self.key.contains(midi):
            return None
        if self.key is not None and mode == "snap":
            midi = self.key.nearest(midi)
        return midi if self.patch.playable(midi) else None

    def _toggle_repeats(self, gap: float) -> bool:
        """Whether a toggle key arriving `gap` seconds after itself is auto-repeat.

        The kitty protocol marks repeats, so every press counts there. Elsewhere
        fast repeats and the first repeat after the learned delay are ignored.
        """
        if self.enhanced:
            return False
        if gap < _REPEAT_MAX_S:
            return True
        delay = self.repeat_delay
        return delay is not None and delay - _DELAY_EARLY_S <= gap <= delay + _DELAY_LATE_S

    def _is_auto_repeat(self, held: _Held, gap: float) -> bool:
        if self.enhanced:
            return False
        if gap < _REPEAT_MAX_S:
            return True
        if held.repeating or self.repeat_delay is None:
            return False
        return self.repeat_delay - _DELAY_EARLY_S <= gap <= self.repeat_delay + _DELAY_LATE_S

    def _key_up(self, key: str, now: float) -> None:
        held = self._held.pop(key, None)
        if held is not None:
            self._end(held, now)

    def _end(self, held: _Held, now: float) -> None:
        """A key came up: stop its note, or hand it to the sustain latch."""
        self._held.pop(held.key, None)
        if held.note is None:
            return
        if self.sustain:
            previous = self._latched.pop(held.key, None)
            if previous is not None:
                self._stop(previous, now)
            self._latched[held.key] = held
            return
        self._stop(held, now)

    def _stop(self, held: _Held, now: float) -> None:
        if held.note is None:
            return
        self._send({"op": "off", "id": held.note})
        self.activity.append(Activity("off", held.note, held.midi, 0.0, held.slot, now))
        held.note = None

    def _bend_event(self, control: str, event: str, now: float) -> None:
        direction = 1.0 if control == "bend_up" else -1.0
        if event == "release":
            if self._bend_key is not None and self._bend_key.key == control:
                self._bend_key = None
                self._set_bend(0.0)
            return
        if self._bend_key is not None and self._bend_key.key == control:
            self._bend_key.seen = now
            if not self.enhanced and now - self._bend_key.pressed >= _REPEAT_MAX_S:
                self._bend_key.repeating = True
            return
        self._bend_key = _Held(control, None, 0, now, now, self.settings.slot)
        self._set_bend(direction * BEND_SEMITONES)

    def _set_bend(self, value: float) -> None:
        if value != self._bend:
            self._bend = value
            self._send({"op": "expr", "bend": value})

    def tick(self, now: float | None = None) -> float | None:
        """Infer legacy key releases and expire messages.

        Args:
            now: Monotonic seconds; defaults to the clock.

        Returns:
            Seconds until the next inferred release, or None when none is pending.
        """
        now = self._clock() if now is None else now
        with self._lock:
            if self.enhanced:
                return None
            soonest: float | None = None
            for held in list(self._held.values()):
                deadline = self._deadline(held)
                if now >= deadline:
                    self._end(held, now)
                else:
                    soonest = deadline - now if soonest is None else min(soonest, deadline - now)
            if self._bend_key is not None:
                deadline = self._deadline(self._bend_key)
                if now >= deadline:
                    self._bend_key = None
                    self._set_bend(0.0)
                else:
                    soonest = deadline - now if soonest is None else min(soonest, deadline - now)
            return soonest

    def _deadline(self, held: _Held) -> float:
        if held.repeating:
            return held.seen + max(0.09, 3.0 * self.repeat_interval)
        delay = self.repeat_delay if self.repeat_delay is not None else _DEFAULT_DELAY_S
        return held.pressed + delay + _DELAY_LATE_S + 0.02

    # -- controls ---------------------------------------------------------------

    def _choose(self, slot: int, now: float) -> None:
        count = len(self.instruments.instruments)
        if slot >= count:
            self._say(f"{self.instruments.name} plays {count} instruments", now)
            return
        if slot != self.settings.slot:
            self.settings.slot = slot
        self._say(f"{slot + 1} {self.patch.name}", now)

    def _control(self, control: str, now: float) -> None:
        settings = self.settings
        if control in ("octave_down", "octave_up"):
            step = 1 if control == "octave_up" else -1
            shift = self._shift() + step
            base = self.patch.base + 12 * shift
            # Keep at least half of the 13 keys inside the instrument's range.
            if abs(shift) <= 3 and base + 6 >= self.patch.low and base + 6 <= self.patch.high:
                settings.octaves[self.patch.name] = shift
                self._say(f"octave {note_name(base)}", now)
            else:
                self._say(f"{self.patch.name} reaches no further", now)
        elif control in ("softer", "louder"):
            step = 1 if control == "louder" else -1
            settings.dynamic = min(len(DYNAMICS) - 1, max(0, settings.dynamic + step))
            self._say(f"dynamics {DYNAMICS[settings.dynamic][0]}", now)
        elif control in ("darker", "brighter"):
            step = 1 if control == "brighter" else -1
            settings.tone = min(TONE_STEPS, max(-TONE_STEPS, settings.tone + step))
            self._send_expression()
            self._say(f"tone {_tone_word(settings.tone)}", now)
        elif control == "sustain":
            self.sustain = not self.sustain
            if not self.sustain:
                for held in list(self._latched.values()):
                    self._stop(held, now)
                self._latched.clear()
            self._say("sustain on" if self.sustain else "sustain off", now)
        elif control == "vibrato":
            settings.vibrato = (settings.vibrato + 1) % len(VIBRATO_NAMES)
            self._send_expression()
            self._say(f"vibrato {VIBRATO_NAMES[settings.vibrato]}", now)
        elif control == "space":
            settings.space = (settings.space + 1) % len(SPACE_NAMES)
            self._send_expression()
            self._say(f"space {SPACE_NAMES[settings.space]}", now)
        elif control == "key_lock":
            settings.key_mode = (settings.key_mode + 1) % len(KEY_MODES)
            mode = KEY_MODES[settings.key_mode]
            if self.key is None and mode != "free":
                self._say(f"key lock {mode} · no settled key here, all notes play", now)
            else:
                label = {
                    "free": "off: every note plays",
                    "in key": "on: out-of-key notes are silent",
                    "snap": "snap: keys move to the nearest in-key note",
                }[mode]
                self._say(f"key lock {label}", now)
        elif control == "silence":
            self._release_everything(hard=True)
            self._say("silence", now)
        elif control == "help":
            self.help = not self.help

    def _release_everything(self, *, hard: bool = False) -> None:
        now = self._clock()
        for held in [*self._held.values(), *self._latched.values()]:
            self._stop(held, now)
        self._held.clear()
        self._latched.clear()
        self.sustain = False if hard else self.sustain
        if self._bend_key is not None:
            self._bend_key = None
            self._set_bend(0.0)
        self._send({"op": "silence" if hard else "release"})

    def release_all(self) -> None:
        """Let every note go with its natural release (focus lost, play-along closed)."""
        with self._lock:
            self._release_everything()

    def silence(self) -> None:
        """Stop every note at once (Backspace, or the end of playback)."""
        with self._lock:
            self._release_everything(hard=True)

    def drain(self) -> list[Activity]:
        """Return and clear note activity for the visuals."""
        with self._lock:
            items = list(self.activity)
            self.activity.clear()
            return items

    def view(self, now: float | None = None) -> View:
        """Copy the HUD state out under the lock."""
        now = self._clock() if now is None else now
        with self._lock:
            base = self._base()
            midis = [base + semitone for _, semitone in NOTE_KEYS]
            mode = KEY_MODES[self.settings.key_mode]
            in_key = tuple(
                self.key is None or mode == "free" or self.key.contains(m) for m in midis
            )
            toast = self._toast[0] if now < self._toast[1] else ""
            return View(
                band=self.instruments.name,
                names=self.instruments.names,
                slot=self.settings.slot,
                base=base,
                playable=tuple(self.patch.playable(m) for m in midis),
                in_key=in_key,
                held=frozenset(self._held),
                sustained=frozenset(self._latched),
                dynamic=DYNAMICS[self.settings.dynamic][0],
                tone=self.settings.tone,
                vibrato=VIBRATO_NAMES[self.settings.vibrato],
                space=SPACE_NAMES[self.settings.space],
                sustain=self.sustain,
                key_mode=mode,
                key_label=self.key.label if self.key is not None else "",
                bend=self._bend,
                toast=toast,
                help=self.help,
                enhanced=self.enhanced,
            )


def _tone_word(step: int) -> str:
    if step == 0:
        return "natural"
    word = "brighter" if step > 0 else "darker"
    return f"{word} {abs(step)}/{TONE_STEPS}"
