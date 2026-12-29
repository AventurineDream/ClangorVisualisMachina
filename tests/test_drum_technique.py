"""Listen through the public render path and compare the stage contact times."""

from dataclasses import replace

import numpy as np
import pytest

from clangor_visualis_machina.studio.audition import passage
from clangor_visualis_machina.studio.instruments import RATE, synthesize
from clangor_visualis_machina.studio.mix import mix
from clangor_visualis_machina.studio.parts import parse_parts
from clangor_visualis_machina.studio.render import score_payload
from clangor_visualis_machina.studio.rig import BandRig
from clangor_visualis_machina.studio.score import Note, PerformanceScore
from clangor_visualis_machina.viz.score import Score


def hit(midi=38, **kw):
    return Note("Player", "drums", 0.2, 0.5, midi, **kw)


def sound(note):
    return synthesize(note, np.random.default_rng(102), 6)


@pytest.mark.parametrize("style,count", [("flam", 2), ("drag", 3), ("rebound", 5), ("roll", 8)])
def test_rudiments_match_stage_and_leave_the_next_player_unchanged(style, count):
    n = hit(articulation=style)
    bass = Note("Other", "electric-bass", 0.35, 0.4, 38)
    score = PerformanceScore("Contacts", 1.5, (n, bass), room_seconds=0)
    stage = Score.from_payload(score_payload(score)).notes["drums"]
    assert len(stage) == len(n.contacts) == count
    np.testing.assert_allclose(stage["onset"], [t for t, v in n.contacts], atol=1 / RATE)
    np.testing.assert_allclose(stage["vel"], [v for t, v in n.contacts])
    audio = mix(score, solo="Player")[0]
    assert np.array_equal(audio, mix(score, solo="Player")[0])
    assert np.flatnonzero(audio[:, 0])[0] == round(n.contacts[0][0] * RATE) + 1
    assert np.array_equal(
        mix(score, solo="Other")[0], mix(replace(score, notes=(hit(), bass)), solo="Other")[0]
    )


def test_grace_notes_and_held_roll_at_a_cut():
    drag = replace(hit(articulation="drag"), time=0.04)
    assert len(drag.contacts) == 2 and drag.contacts[-1][0] == 0.04
    roll = replace(hit(articulation="roll", stroke_rate=13), duration=9)
    clip, first, _ = passage(PerformanceScore("Held", 10, (roll,)), 5, 0.8)
    t = clip.notes[0].contacts[0][0] + 5 - first / RATE
    assert ((t - 0.2) * 13 / 4) == pytest.approx(round((t - 0.2) * 13 / 4))
    flam = replace(hit(articulation="flam"), time=1.015)
    clip, _, _ = passage(PerformanceScore("Cut", 2, (flam,)), 0, 1)
    assert clip.notes[0].contacts[0][0] < 1


@pytest.mark.parametrize(
    "key,styles",
    [
        (38, ["rimshot", "cross-stick", "sweep"]),
        (51, ["bow", "bell", "edge"]),
        (49, ["bow", "bell", "edge"]),
    ],
)
def test_techniques_are_distinct_at_a_fixed_velocity(key, styles):
    voices = [sound(hit(key, articulation=s)) for s in styles]
    assert all(np.isfinite(x).all() and np.max(abs(x)) > 0.01 for x in voices)
    assert len({x.tobytes() for x in voices}) == len(styles)


def test_hats_open_continuously_and_choke_by_player():
    n = hit(42, openness=1, pedal_pressure=0.2)
    tails = [np.linalg.norm(sound(replace(n, openness=o))[RATE // 8 :]) for o in (0, 0.3, 0.6, 1)]
    assert tails == sorted(set(tails))
    assert np.linalg.norm(sound(replace(n, pedal_pressure=1))) < np.linalg.norm(sound(n))
    close = replace(n, time=0.4, midi=46, openness=0, pedal_pressure=1)

    def tail(foot):
        return np.linalg.norm(
            mix(PerformanceScore("Hats", 1.5, (n, foot), room_seconds=0))[0][RATE * 3 // 4 :]
        )

    assert tail(close) < 0.05 * tail(replace(close, member="Other"))


def test_head_and_muffle_are_preset_fields():
    def voice(head, muffle):
        parts = parse_parts([f"snare.head={head}", f"snare.muffle={muffle}"])
        return sound(hit(kit="felt", parts=parts))

    assert len({voice(h, 0).tobytes() for h in ("clear", "coated", "double-ply")}) == 3
    assert np.linalg.norm(voice("clear", 1)[4000:]) < np.linalg.norm(voice("clear", 0)[4000:])
    sweep = sound(hit(articulation="sweep"))
    assert np.linalg.norm(sweep[RATE // 5 : RATE // 3]) > np.linalg.norm(sweep[: RATE // 10])


@pytest.mark.parametrize(
    "key,kw",
    [
        (36, dict(articulation="flam")),
        (38, dict(articulation="bell")),
        (38, dict(stroke_rate=12)),
        (38, dict(articulation="roll", stroke_rate=33)),
        (42, dict(openness=True)),
        (42, dict(pedal_pressure=float("nan"))),
        (49, dict(openness=0.1)),
    ],
)
def test_mismatched_controls_fail(key, kw):
    with pytest.raises(ValueError):
        hit(key, **kw)


def test_rig_explicitly_opens_hat_controls(tmp_path):
    path = tmp_path / "band.toml"
    path.write_text("""version = 1
band = "Lab"
room_seconds = 0.2
room_seed = 1
[[members]]
name = "Player"
instrument = "drums"
velocity = [0.05, 1]
controls = ["openness", "pedal_pressure"]
""")
    rig = BandRig.load(path)
    event = dict(member="Player", time=0, duration=0.1, midi=42, openness=0.7, pedal_pressure=0.8)
    assert rig.note(event).hat_gap == 0.7
    with pytest.raises(ValueError, match="locked"):
        rig.note(event | dict(articulation="muted"))
