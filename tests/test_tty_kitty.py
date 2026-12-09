"""The kitty keyboard protocol, focus reports, and the play-along key reader thread."""

from __future__ import annotations

import os
import threading
import time

from clangor_visualis_machina.tty import (
    FOCUS_OFF,
    FOCUS_ON,
    KITTY_POP,
    KITTY_PUSH,
    KITTY_QUERY,
    Key,
    KeyboardReport,
    KeyDecoder,
    KeyPump,
)


def _decode(data: bytes, *, releases: bool = True) -> list:
    decoder = KeyDecoder(releases=releases)
    keys = decoder.feed(data, now=0.0)
    return keys + decoder.flush(now=1.0)


def test_presses_repeats_and_releases_carry_their_event() -> None:
    keys = _decode(b"\x1b[97u\x1b[97;1:2u\x1b[97;1:3u")
    assert keys == ["a", "a", "a"]
    assert [key.event for key in keys] == ["press", "repeat", "release"]


def test_releases_are_dropped_unless_asked_for() -> None:
    assert _decode(b"\x1b[97;1:3u\x1b[115u", releases=False) == ["s"]


def test_shift_is_reported_and_the_shifted_key_used() -> None:
    (accent,) = _decode(b"\x1b[97:65;2u")
    assert accent == "A" and accent.shift
    (colon,) = _decode(b"\x1b[59:58;2u")
    assert colon == ":" and colon.shift
    (caps,) = _decode(b"\x1b[97;65u")  # Caps Lock alone never accents
    assert caps == "a" and not caps.shift


def test_named_keypad_and_arrow_keys_decode() -> None:
    keys = _decode(b"\x1b[9u\x1b[27u\x1b[127u\x1b[32u\x1b[57400u\x1b[57409u\x1b[1;1:3A\x1b[5~")
    assert keys == ["tab", "esc", "backspace", " ", "1", ".", "up", "pageup"]
    assert keys[6].event == "release"


def test_chords_quit_or_vanish_but_arrows_keep_their_names() -> None:
    assert _decode(b"\x1b[99;5u") == ["quit"]
    assert _decode(b"\x1b[97;5u\x1b[97;3u\x1b[97;9u") == []
    assert _decode(b"\x1b[1;5C") == ["right"]
    assert _decode(b"\x1b[57441u\x1b[57358u") == []  # Shift alone, Caps Lock alone


def test_flag_replies_and_focus_reports_decode() -> None:
    (report,) = _decode(b"\x1b[?15u")
    assert isinstance(report, KeyboardReport) and report.flags == 15
    assert _decode(b"\x1b[I\x1b[O") == ["focus_in", "focus_out"]


def test_legacy_keys_still_decode_with_releases_enabled() -> None:
    assert _decode(b"as\x1b[Cq") == ["a", "s", "right", "q"]
    assert all(getattr(key, "event", "press") == "press" for key in _decode(b"as"))


def test_protocol_switches_are_balanced() -> None:
    assert KITTY_PUSH == b"\x1b[>15u" and KITTY_POP == b"\x1b[<u"
    assert KITTY_QUERY == b"\x1b[?u"
    assert FOCUS_ON == b"\x1b[?1004h" and FOCUS_OFF == b"\x1b[?1004l"


def test_pump_plays_keys_at_once_and_queues_the_rest_in_order() -> None:
    read, write = os.pipe()
    played: list[tuple[str, float]] = []
    route_thread: list[str] = []

    def route(key: object) -> bool:
        route_thread.append(threading.current_thread().name)
        if key in ("a", "s"):
            played.append((str(key), time.monotonic()))
            return True
        return False

    pump = KeyPump(read, KeyDecoder(releases=True), route)
    try:
        sent = time.monotonic()
        os.write(write, b"a q s\x1b[9u")
        deadline = time.monotonic() + 2
        while len(played) < 2 and time.monotonic() < deadline:
            time.sleep(0.001)
        assert [key for key, _ in played] == ["a", "s"]
        assert played[0][1] - sent < 0.05  # no waiting for a frame
        assert set(route_thread) == {"cvm-keys"}
        assert pump.wait(1.0) == [" ", "q", " ", "tab"]
        assert pump.wait(0.0) == []
        os.write(write, b"x")
        time.sleep(0.05)
    finally:
        leftover = pump.stop()
        os.close(write)
        os.close(read)
    assert leftover == ["x"]
    assert pump.stop() == []


def test_pump_survives_a_failing_route_and_its_idle_hook_runs() -> None:
    read, write = os.pipe()
    ticks: list[float] = []

    def idle() -> float:
        ticks.append(time.monotonic())
        return 0.01

    def route(key: object) -> bool:
        raise RuntimeError("broken")

    pump = KeyPump(read, KeyDecoder(), route, idle)
    try:
        os.write(write, b"z")
        assert pump.wait(1.0) == ["z"]
        time.sleep(0.1)
        assert len(ticks) >= 5
    finally:
        pump.stop()
        os.close(write)
        os.close(read)


def test_pump_stops_reading_at_end_of_input() -> None:
    read, write = os.pipe()
    pump = KeyPump(read, KeyDecoder(), lambda key: False)
    os.write(write, b"k")
    os.close(write)
    try:
        assert pump.wait(1.0) == ["k"]
    finally:
        pump.stop()
        os.close(read)


def test_key_text_compares_as_text() -> None:
    key = Key("a", "release", shift=True)
    assert key == "a" and key in ("a", "b") and isinstance(key, str)
