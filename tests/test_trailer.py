"""V1 trailer tooling: the edit fits its cap, counts read live, and the cut is musical."""

import itertools
from pathlib import Path

import numpy as np
import pytest

_TOOLS = Path(__file__).resolve().parents[1] / "tools" / "trailer"


@pytest.fixture
def tools(monkeypatch):
    """Import the trailer modules from tools/trailer."""
    monkeypatch.syspath_prepend(str(_TOOLS))
    import audio
    import capture
    import overlay
    import plan
    import vt

    return plan, audio, overlay, vt, capture


def _catalog(plan, config, **counts):
    """A catalog that knows every track the config uses, with chosen counts."""
    values = dict(bands=6, albums=18, tracks=120, visual_groups=6, themes=6) | counts
    tracks = {
        (row["album"], row["track"]): ("Band", f"Track {index}", "An Album")
        for index, row in enumerate(config["segment"])
    }
    return plan.Catalog(
        counts=plan.Counts(**values),
        bands=tuple(f"Band {n}" for n in range(values["bands"])),
        visual_groups=tuple(f"Group {n}" for n in range(values["visual_groups"])),
        tracks=tracks,
        credits={"An Album": "Group 0"},
    )


def _plan(tools, **counts):
    plan = tools[0]
    config = plan.load_config()
    return plan.build(config, _catalog(plan, config, **counts))


def test_counts_are_spoken_as_words_and_captioned_as_numerals(tools):
    plan = tools[0]
    counts = plan.Counts(bands=7, albums=21, tracks=134, visual_groups=6, themes=6)
    assert plan.words(120) == "one hundred twenty"
    assert plan.words(21) == "twenty-one"
    assert plan.fill("{bands} bands and counting!", counts, spoken=True) == (
        "Seven bands and counting!"
    )
    assert plan.fill("{albums} albums! {tracks} tracks!", counts, spoken=True) == (
        "Twenty-one albums! One hundred thirty-four tracks!"
    )
    assert plan.fill("Over {tracks_hundreds} tracks", counts, spoken=False) == "Over 100 tracks"


def test_the_shipped_edit_fits_the_cap_with_live_counts(tools):
    edit = _plan(tools, bands=7)
    cap = edit.config["trailer"]["duration"]
    assert edit.length <= cap
    assert [line.spoken for line in edit.lines if line.id == "bands"] == [
        "Seven bands and counting!"
    ]
    assert edit.lines[-1].spoken == "ClangorVisualisMachina!"
    assert all(a.end <= b.start for a, b in zip(edit.lines, edit.lines[1:], strict=False))
    card = next(text for text in edit.texts if text.kind == "endcard")
    assert "[LINK TBD]" in " ".join(card.lines)


def test_segments_cut_on_downbeats_at_their_own_tempo(tools):
    edit = _plan(tools)
    first, second = edit.segments[:2]
    assert first.end == pytest.approx(3 * 4 * 60 / 125)  # three bars at 125
    assert second.start == first.end
    for before, after in zip(edit.segments, edit.segments[1:], strict=False):
        assert after.start == pytest.approx(before.end)


def test_an_edit_past_the_cap_is_refused(tools):
    plan = tools[0]
    config = plan.load_config()
    config["segment"][0]["bars"] = 40
    with pytest.raises(plan.PlanError, match="cap"):
        plan.build(config, _catalog(plan, config))


def test_tape_stop_slows_to_a_halt_and_scratch_lands_on_the_downbeat(tools):
    plan = tools[0]
    edit = _plan(tools)
    stop = next(s for s in edit.segments if s.leave == "tapestop")
    times = np.linspace(stop.end - stop.leave_s - 0.2, stop.end, 2000)
    media = plan.read_head(stop, times)
    speed = np.diff(media) / np.diff(times)
    assert speed[0] == pytest.approx(1.0)
    assert np.all(speed >= -1e-9) and speed[-1] < 0.01
    scratch = next(s for s in edit.segments if s.enter == "scratch")
    times = np.linspace(scratch.start - scratch.enter_s, scratch.start, 400)
    media = plan.read_head(scratch, times)
    assert np.any(np.diff(media) < 0)  # the record goes backwards
    assert media[-1] == pytest.approx(scratch.media, abs=1e-3)


def test_crossfade_keeps_power_constant(tools):
    plan = tools[0]
    edit = _plan(tools)
    incoming = next(s for s in edit.segments if s.enter == "crossfade")
    outgoing = edit.neighbours(incoming.id)[0]
    times = np.linspace(incoming.start - incoming.enter_s + 0.01, incoming.start - 0.01, 50)
    power = plan.gain(edit, outgoing, times) ** 2 + plan.gain(edit, incoming, times) ** 2
    assert np.allclose(power, 1.0, atol=1e-6)


def test_captions_and_text_layouts_differ_by_format(tools):
    _, _, overlay, _, _ = tools
    edit = _plan(tools)
    srt = overlay.srt(edit)
    assert srt.startswith("1\n00:00:00,250 --> ")
    assert "6 bands and counting!" in srt
    assert overlay.vtt(edit).startswith("WEBVTT\n")
    spans = overlay.caption_spans(edit)
    assert all(a[1] <= b[0] for a, b in itertools.pairwise(spans))
    wide = overlay.ass(edit, overlay.Layout(1920, 1080))
    tall = overlay.ass(edit, overlay.Layout(1080, 1920))
    assert "PlayResX: 1920" in wide and "PlayResY: 1920" in tall
    assert r"Clangor\NVisualis\NMachina" in tall and r"Clangor\N" not in wide
    assert "PLACEHOLDER" in wide and "PLACEHOLDER" in tall


def test_loudness_meter_reads_a_reference_tone(tools):
    audio = tools[1]
    t = np.arange(48000 * 3) / 48000
    tone = (0.1 * np.sin(2 * np.pi * 997 * t)).astype(np.float32)
    stereo = np.stack([tone, tone], axis=1)
    assert audio.loudness(stereo) == pytest.approx(-20.0, abs=0.2)
    assert audio.loudness(np.zeros((48000, 2), np.float32)) == -np.inf


def test_music_ducks_under_the_voice_and_comes_back(tools):
    audio = tools[1]
    rate = 48000
    voice = np.zeros(rate * 4, np.float32)
    voice[rate : 2 * rate] = 0.3 * np.sin(np.arange(rate) * 0.1)
    curve = audio.duck(voice, rate, -10.0)
    assert curve[int(0.2 * rate)] == pytest.approx(1.0, abs=1e-3)
    assert 20 * np.log10(curve[int(1.5 * rate)]) == pytest.approx(-10.0, abs=0.3)
    assert curve[int(3.9 * rate)] > 0.95


def test_terminal_emulator_paints_truecolor_cells(tools):
    vt = tools[3]
    screen = vt.Screen(10, 4)
    screen.feed("\x1b[2;3H\x1b[38;2;255;0;0;48;2;0;0;255m▀\x1b[0m")
    assert screen.chars[1][2] == "▀"
    image = vt.Rasterizer(8, 16).render(screen)
    assert image.shape == (64, 80, 3)
    cell = image[16:32, 16:24]
    assert tuple(cell[2, 4]) == (255, 0, 0)  # upper half is foreground
    assert tuple(cell[13, 4]) == (0, 0, 255)  # lower half is background


def test_keys_encode_for_legacy_and_kitty_terminals(tools):
    capture = tools[4]
    assert capture.key_bytes("t", kitty=False) == b"t"
    assert capture.key_bytes("j", kitty=True) == b"\x1b[106u"
    assert capture.key_bytes("j", kitty=True, release=True) == b"\x1b[106;1:3u"
    assert capture.key_bytes("j", kitty=True, shift=True) == b"\x1b[106;2u"


def test_master_makes_up_what_the_limiter_costs(tools, tmp_path):
    audio = tools[1]
    rng = np.random.default_rng(7)
    mix = (0.05 * rng.standard_normal((48000 * 4, 2))).astype(np.float32)

    def costly(signal, rate, ceiling, work):
        return signal * 10 ** (-2.0 / 20)  # a limiter that always costs 2 dB

    out = audio.master(mix, 48000, -14.0, -1.0, tmp_path, limiter=costly)
    assert audio.loudness(out) == pytest.approx(-14.0, abs=0.1)


def test_captures_follow_the_frame_rate_and_the_library_follows_the_catalog(tools):
    tools[0]  # puts tools/trailer on the path
    import render

    edit = _plan(tools)
    geometry = edit.config["formats"]["landscape"]
    by_kind = {shot.kind: shot for shot in edit.shots}
    scene, _ = render.capture_spec(edit, by_kind["scene"], geometry["scene"], "abc")
    library, _ = render.capture_spec(edit, by_kind["library"], geometry["ui"], "abc")
    assert scene["fps"] == library["fps"] == edit.config["trailer"]["fps"]
    assert library["state"] == "abc"
    assert "state" not in scene
