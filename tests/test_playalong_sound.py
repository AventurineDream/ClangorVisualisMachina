"""Play-along instruments, the synthesizer, and the sound process that plays them."""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

import numpy as np
import pytest

from clangor_visualis_machina.playalong.engine import (
    SINK_ENV,
    Engine,
    EngineClient,
    open_sink,
)
from clangor_visualis_machina.playalong.patches import (
    ENGINES,
    MAX_INSTRUMENTS,
    MIN_INSTRUMENTS,
    Patch,
    PatchError,
    bundled_sets,
    instruments_for,
    parse_band,
)
from clangor_visualis_machina.playalong.synth import BLOCK, RATE, Synth

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import audition_playalong  # noqa: E402

# Every card must have a playable set, including independently commissioned debuts.
BAND_IDS = tuple(sorted(p.name[:4] for p in (ROOT / "bands").glob("B-[0-9][0-9]-*.md")))
ALL_PATCHES = [
    pytest.param(patch, id=f"{stem}-{patch.name}")
    for stem, band in bundled_sets().items()
    for patch in band.instruments
]


def test_every_band_offers_three_to_five_distinct_instruments() -> None:
    sets = bundled_sets()
    assert set(BAND_IDS) | {"generic"} == set(sets)
    for band_id in BAND_IDS:
        band = sets[band_id]
        assert band.band == band_id
        assert MIN_INSTRUMENTS <= len(band.instruments) <= MAX_INSTRUMENTS == 5
        assert len({patch.name for patch in band.instruments}) == len(band.instruments)
        assert all(patch.summary for patch in band.instruments)
    assert instruments_for(band_name="nurse log").band == "B-03"
    assert instruments_for("B-04", "anything").band == "B-04"


@pytest.mark.parametrize("patch", ALL_PATCHES)
def test_every_instrument_sounds_clean_and_lets_go(patch: Patch) -> None:
    synth = Synth()
    synth.note_on(1, patch, patch.base, 0.95)
    synth.note_on(2, patch, patch.base + 7, 0.95)
    held = np.concatenate([synth.render(BLOCK) for _ in range(RATE // BLOCK)])
    assert np.isfinite(held).all()
    assert np.abs(held).max() < 1.0
    assert np.sqrt(np.mean(held**2)) > 1e-3
    synth.all_off()
    seconds = max(patch.release * 1.5, 0.5) + 0.25
    for _ in range(int(seconds * RATE / BLOCK)):
        synth.render(BLOCK)
    assert synth.voices == {}
    # Ringing tails of plucked and struck instruments may outlast the release.
    for _ in range(int(30 * RATE / BLOCK)):
        if not synth.active:
            break
        synth.render(BLOCK)
    assert synth.active == 0


def test_instrument_patches_survive_the_trip_to_the_sound_process() -> None:
    for _, patch in ((p.id, p.values[0]) for p in ALL_PATCHES):
        assert Patch.from_json(json.loads(json.dumps(patch.to_json()))) == patch


def test_patch_files_are_bounded() -> None:
    good = {
        "version": 1,
        "band": "B-77",
        "name": "Test Band",
        "instruments": [
            {
                "name": f"Pluck {i}",
                "engine": "pluck",
                "summary": "s",
                "range": [40, 90],
                "octave": 4,
            }
            for i in range(3)
        ],
    }
    band = parse_band(good)
    assert band.instruments[0].params["decay"] == ENGINES["pluck"]["decay"][0]
    with pytest.raises(PatchError, match="3 to 5"):
        parse_band({**good, "instruments": good["instruments"][:2]})
    loud = [{**good["instruments"][0], "level": 4.0}, *good["instruments"][1:]]
    with pytest.raises(PatchError, match="level"):
        parse_band({**good, "instruments": loud})
    code = [{**good["instruments"][0], "engine": "sampler"}, *good["instruments"][1:]]
    with pytest.raises(PatchError):
        parse_band({**good, "instruments": code})
    with pytest.raises(PatchError, match="unknown"):
        parse_band({**good, "extra": True})


def test_a_mono_instrument_slides_back_to_the_key_still_held() -> None:
    patch = next(p for p in instruments_for("B-01").instruments if p.voices == 1)
    synth = Synth()
    synth.note_on(1, patch, 60, 0.6)
    synth.note_on(2, patch, 67, 0.6)
    assert len(synth.voices) == 1 and synth.voices[2].midi == 67
    synth.note_off(2)
    assert list(synth.voices) == [1] and synth.voices[1].midi == 60
    synth.note_on(3, patch, 64, 0.6)
    synth.all_off()  # letting everything go never leaves the lower key sounding
    assert synth.voices == {}


def test_the_voice_cap_fades_the_quietest_tails_instead_of_cutting_them() -> None:
    patch = instruments_for("B-03").instruments[0]
    synth = Synth(max_voices=6)
    for note in range(12):
        synth.note_on(note, patch, patch.base + note, 0.7)
        synth.render(BLOCK)
        synth.note_off(note)
    counted = len(synth.voices) + sum(not voice.stolen for voice in synth.released)
    assert counted <= 6
    stolen = [voice for voice in synth.released if voice.stolen]
    assert stolen and all(voice.release_s <= 0.03 for voice in stolen)
    block = synth.render(BLOCK)
    assert np.abs(np.diff(block[:, 0])).max() < 0.2  # no cliff where a voice vanished


def test_the_limiter_keeps_a_fistful_of_loud_notes_below_full_scale() -> None:
    synth = Synth()
    synth.expression.space = "echo"
    for band in bundled_sets().values():
        for slot, patch in enumerate(band.instruments):
            synth.note_on(slot * 100 + len(synth.voices), patch, patch.base + 4 * slot, 1.0)
    audio = np.concatenate([synth.render(BLOCK) for _ in range(RATE // BLOCK)])
    assert np.abs(audio).max() < 0.99


def test_engine_drops_stale_notes_and_ignores_malformed_events(tmp_path: Path) -> None:
    sink = open_sink(f"file:{tmp_path / 'out.raw'}")
    now = [50.0]
    engine = Engine(sink, clock=lambda: now[0], paced=False)
    engine.apply({"op": "patches", "patches": [instruments_for("B-02").instruments[0].to_json()]})
    engine.apply({"op": "on", "id": 1, "patch": 0, "midi": 60, "vel": 0.7, "t": 49.0})
    assert not engine.synth.voices  # a second late: dropped, not played late
    engine.apply({"op": "on", "id": 2, "patch": 0, "midi": 60, "vel": 0.7, "t": 49.95})
    assert list(engine.synth.voices) == [2]
    for broken in ({"op": "on", "id": 3}, {"op": "expr", "tone": "x"}, {"op": "?"}, {}):
        engine.apply(broken)
    engine.apply({"op": "expr", "space": "nowhere", "bend": 9, "vibrato": 2})
    assert engine.synth.expression.space == "room" and engine.synth.expression.bend == 2.0
    for _ in range(4):
        engine.step()
    engine.apply({"op": "quit"})
    engine.step()
    sink.close()
    assert (tmp_path / "out.raw").stat().st_size == 4 * BLOCK * 4


def test_engine_sheds_tails_when_rendering_falls_behind() -> None:
    engine = Engine(open_sink("null"), paced=False)
    for _ in range(40):
        engine._pace(0.9)
    assert engine.synth.max_voices == 6
    for _ in range(400):
        engine._pace(0.05)
    assert engine.synth.max_voices == 24


def test_sound_process_reports_ready_plays_and_quits(tmp_path: Path) -> None:
    raw = tmp_path / "live.raw"
    client = EngineClient(env={SINK_ENV: f"file:{raw}"})
    try:
        deadline = time.monotonic() + 20
        while client.status == "starting" and time.monotonic() < deadline:
            time.sleep(0.02)
        assert client.ready, client.status
        patch = instruments_for("B-05").instruments[0]
        client.send({"op": "patches", "patches": [patch.to_json()]})
        client.send(
            {"op": "on", "id": 1, "patch": 0, "midi": 60, "vel": 0.8, "t": time.monotonic()}
        )
        time.sleep(0.3)
    finally:
        client.close()
    assert client._proc is None
    audio = np.frombuffer(raw.read_bytes(), dtype="<i2")
    assert len(audio) > RATE * 0.2 and np.abs(audio).max() > 300


def test_a_missing_sink_is_reported_not_raised() -> None:
    client = EngineClient(env={SINK_ENV: "no-such-sink", "PATH": os.defpath})
    try:
        deadline = time.monotonic() + 20
        while client.status == "starting" and time.monotonic() < deadline:
            time.sleep(0.02)
        assert client.failed and "audio output" in client.status
        client.send({"op": "on", "id": 1})  # dropped quietly
    finally:
        client.close()


@pytest.mark.parametrize("band_id", BAND_IDS)
def test_each_bands_instruments_sit_together_in_the_mix(band_id: str) -> None:
    results = [
        audition_playalong.Audition(
            patch.name,
            audition_playalong.loudness(audition_playalong.improvisation(patch)),
            -6.0,
            0.0,
        )
        for patch in bundled_sets()[band_id].instruments
    ]
    assert audition_playalong.problems(results) == []
