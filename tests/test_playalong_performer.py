"""Play-along's performer: keys become notes, held or released, shaped by controls."""

from __future__ import annotations

from typing import Any

import pytest

from clangor_visualis_machina.playalong.keys import parse_key
from clangor_visualis_machina.playalong.patches import bundled_sets, instruments_for
from clangor_visualis_machina.playalong.performer import Performer, Settings
from clangor_visualis_machina.tty import Key


class Clock:
    """A monotonic clock the test moves by hand."""

    def __init__(self) -> None:
        self.now = 100.0

    def __call__(self) -> float:
        """Return the current test time."""
        return self.now


def _performer(
    band: str = "B-03", *, enhanced: bool = False, **kwargs: Any
) -> tuple[Performer, list[dict[str, Any]], Clock]:
    sent: list[dict[str, Any]] = []
    clock = Clock()
    performer = Performer(instruments_for(band), sent.append, clock=clock, **kwargs)
    performer.set_enhanced(enhanced)
    sent.clear()
    return performer, sent, clock


def _ops(sent: list[dict[str, Any]], op: str) -> list[dict[str, Any]]:
    return [event for event in sent if event["op"] == op]


def test_a_note_key_sounds_at_once_with_the_instrument_and_dynamic() -> None:
    performer, sent, clock = _performer()
    assert performer.handle("a")
    (on,) = _ops(sent, "on")
    patch = performer.patch
    assert on["midi"] == patch.base and on["patch"] == 0
    assert on["vel"] == pytest.approx(0.64)  # mf
    clock.now += 0.3
    assert performer.handle("A")
    accented = _ops(sent, "on")[-1]
    assert accented["vel"] > on["vel"]


def test_reported_releases_end_notes_exactly_and_chords_hold() -> None:
    performer, sent, clock = _performer(enhanced=True)
    for key in "adj":
        performer.handle(Key(key))
    clock.now += 3.0
    assert performer.tick() is None  # nothing is guessed with the protocol
    assert len(_ops(sent, "on")) == 3 and not _ops(sent, "off")
    assert performer.view().held == {"a", "d", "j"}
    performer.handle(Key("d", "release"))
    assert len(_ops(sent, "off")) == 1
    assert performer.view().held == {"a", "j"}
    # Kitty repeats of a held key never restrike it.
    performer.handle(Key("a", "repeat"))
    assert len(_ops(sent, "on")) == 3


def test_legacy_terminals_infer_releases_and_learn_the_repeat_delay() -> None:
    performer, sent, clock = _performer()
    performer.handle("a")
    # Held: the terminal waits its repeat delay, then repeats quickly.
    clock.now += 0.4
    performer.handle("a")
    for _ in range(10):
        clock.now += 0.033
        performer.handle("a")
        assert performer.tick() is not None
    assert len(_ops(sent, "on")) == 2  # the first repeat looked like a restrike
    assert performer.repeat_delay == pytest.approx(0.4)
    clock.now += 0.2
    performer.tick()
    assert len(_ops(sent, "off")) == 2 and not performer.view().held
    # With the delay learned, the next hold never restrikes.
    sent.clear()
    performer.handle("s")
    clock.now += 0.4
    performer.handle("s")
    for _ in range(5):
        clock.now += 0.033
        performer.handle("s")
    assert len(_ops(sent, "on")) == 1


def test_a_deliberate_restrike_sounds_again() -> None:
    performer, sent, clock = _performer(repeat_delay=0.5)
    performer.handle("k")
    clock.now += 0.25
    performer.handle("k")
    assert len(_ops(sent, "on")) == 2 and len(_ops(sent, "off")) == 1


def test_a_repeat_from_a_key_held_before_play_along_opened_is_ignored() -> None:
    performer, sent, _ = _performer(enhanced=True)
    performer.handle(Key("f", "repeat"))
    performer.handle(Key("f", "release"))
    assert not _ops(sent, "on") and not _ops(sent, "off")


def test_sustain_latches_released_notes_until_it_is_lifted() -> None:
    performer, sent, _ = _performer(enhanced=True)
    performer.handle("'")
    performer.handle(Key("a"))
    performer.handle(Key("a", "release"))
    performer.handle(Key("d"))
    performer.handle(Key("d", "release"))
    assert not _ops(sent, "off")
    assert performer.view().sustained == {"a", "d"}
    performer.handle("'")
    assert len(_ops(sent, "off")) == 2 and not performer.view().sustained


def test_octaves_stay_inside_each_instruments_range_and_are_remembered() -> None:
    performer, _, _ = _performer()
    patch = performer.patch
    start = performer.view().base
    for _ in range(8):
        performer.handle(".")
    top = performer.view().base
    assert top > start and top + 6 <= patch.high
    assert "reaches no further" in performer.view().toast
    performer.handle("2")
    assert performer.view().base == performer.patch.base  # own octave per instrument
    performer.handle("1")
    assert performer.view().base == top


def test_dynamics_tone_vibrato_and_space_step_and_cycle() -> None:
    performer, sent, _ = _performer()
    for _ in range(9):
        performer.handle("=")
    assert performer.view().dynamic == "ff"
    for _ in range(9):
        performer.handle("-")
    assert performer.view().dynamic == "pp"
    performer.handle("]")
    expression = _ops(sent, "expr")[-1]
    assert expression["tone"] == pytest.approx(0.25)
    assert performer.view().vibrato == "natural"
    performer.handle("/")
    assert performer.view().vibrato == "deep"
    assert performer.view().space == "room"
    performer.handle("\\")
    assert performer.view().space == "hall"
    assert _ops(sent, "expr")[-1]["space"] == "hall"


def test_holding_a_toggle_does_not_flicker_it() -> None:
    performer, _, clock = _performer(repeat_delay=0.4)
    performer.handle("'")
    clock.now += 0.4  # the terminal's first repeat, after its delay
    performer.handle("'")
    for _ in range(6):
        clock.now += 0.03
        performer.handle("'")
    assert performer.view().sustain
    clock.now += 0.7
    performer.handle("'")  # a deliberate second press
    assert not performer.view().sustain
    enhanced, _, _ = _performer(enhanced=True)
    enhanced.handle(Key("'"))
    enhanced.handle(Key("'", "repeat"))
    assert enhanced.view().sustain
    enhanced.handle(Key("'"))  # the protocol marks repeats, so a quick press counts
    assert not enhanced.view().sustain


def test_key_lock_silences_or_snaps_out_of_key_notes() -> None:
    performer, sent, _ = _performer(enhanced=True)
    performer.set_key(parse_key("C major"))
    assert performer.view().key_mode == "free"
    performer.handle(Key("w"))  # C♯ plays while key lock is off
    assert len(_ops(sent, "on")) == 1
    performer.handle(Key("w", "release"))
    performer.handle("0")
    assert performer.view().key_mode == "in key"
    assert performer.view().in_key[1] is False and performer.view().in_key[0] is True
    performer.handle(Key("w"))
    assert len(_ops(sent, "on")) == 1  # silent, but shown held
    assert "w" in performer.view().held
    performer.handle(Key("w", "release"))
    performer.handle("0")
    assert performer.view().key_mode == "snap"
    performer.handle(Key("w"))
    assert _ops(sent, "on")[-1]["midi"] % 12 == 2  # C♯ snaps up to D


def test_key_lock_without_a_key_explains_and_plays_everything() -> None:
    performer, sent, _ = _performer(enhanced=True)
    performer.handle("0")
    assert "no settled key" in performer.view().toast
    performer.handle(Key("w"))
    assert len(_ops(sent, "on")) == 1


def test_bend_holds_while_the_arrow_is_held_and_returns_on_release() -> None:
    performer, sent, _ = _performer(enhanced=True)
    performer.handle(Key("up"))
    assert performer.view().bend == 2.0
    performer.handle(Key("up", "release"))
    assert performer.view().bend == 0.0
    bends = [event["bend"] for event in _ops(sent, "expr") if "bend" in event]
    assert bends == [2.0, 0.0]


def test_instrument_keys_choose_and_extra_numbers_explain() -> None:
    performer, sent, _ = _performer("B-02")
    performer.handle("3")
    assert performer.view().instrument == "Reef Kalimba"
    performer.handle(Key("a"))
    assert _ops(sent, "on")[-1]["patch"] == 2
    generic = instruments_for("B-99", "Nobody")
    assert generic is bundled_sets()["generic"]


def test_silence_and_release_all_clear_every_note() -> None:
    performer, sent, _ = _performer(enhanced=True)
    performer.handle("'")
    performer.handle(Key("a"))
    performer.handle(Key("s"))
    performer.release_all()
    assert _ops(sent, "release") and len(_ops(sent, "off")) == 2
    assert performer.view().sustain  # a natural release keeps the latch
    performer.handle(Key("d"))
    performer.handle("backspace")
    assert _ops(sent, "silence") and not performer.view().sustain
    assert not performer.view().held


def test_caller_keys_are_declined() -> None:
    performer, _, _ = _performer()
    for key in ("tab", "esc", " ", "left", "right", "q", "quit", "g", "h", "6"):
        assert not performer.handle(key), key


def test_activity_feeds_the_visuals_once() -> None:
    performer, _, _ = _performer(enhanced=True)
    performer.handle(Key("j"))
    performer.handle(Key("j", "release"))
    kinds = [item.kind for item in performer.drain()]
    assert kinds == ["on", "off"]
    assert performer.drain() == []


def test_saved_settings_are_clamped_and_round_trip() -> None:
    settings = Settings(slot=2, octaves={"Fern Harp": -1}, dynamic=5, tone=-2, key_mode=1)
    assert Settings.from_json(settings.to_json()) == settings
    wild = Settings.from_json(
        {"slot": 99, "dynamic": "loud", "tone": -40, "octaves": {"x": 9, "y": "z"}}
    )
    assert wild.slot == 4 and wild.dynamic == 3 and wild.tone == -4
    assert wild.octaves == {"x": 3}
    assert Settings.from_json(None) == Settings()


def test_switching_bands_lets_notes_go_and_sends_the_new_instruments() -> None:
    performer, sent, _ = _performer(enhanced=True)
    performer.handle(Key("a"))
    performer.set_instruments(instruments_for("B-04"), Settings(slot=1))
    assert _ops(sent, "off") and _ops(sent, "patches")
    assert performer.view().instrument == "Clockwork Box"
