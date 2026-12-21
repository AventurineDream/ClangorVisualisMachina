"""Acceptance probes for the opt-in adapter, run against the pinned PR dependency."""

import numpy as np
import pytest
from bass import CARD, phrase, read, render
from play import GROOVE, drums

from clangor_visualis_machina.studio.strings.playing import allocate


def test_agreed_fixture():
    """Resolve A1 explicitly, then by sounding pitch, with different gates."""
    take = phrase(
        [
            dict(at=0, beats=1, voice="E", fret=5, velocity=0.8),
            dict(
                at=1,
                beats=1,
                midi=33,
                velocity=0.6,
                play="mute",
                contact=dict(pick="pick", position=0.18),
            ),
        ],
        tempo=120,
    )
    events = allocate(
        list(zip(take.score.notes, take.gestures, strict=True)), take.setup, take.contact, 32000
    )
    assert [
        (
            e.string.name,
            e.note.midi,
            e.start,
            e.stop,
            e.contact.pick,
            e.contact.position,
            e.contact.mute,
        )
        for e in events
    ] == [("E", 33, 0, 16000, "finger", 0.24, 0), ("A", 33, 16000, 26400, "pick", 0.18, 0.65)]
    assert take.score.duration == 3


@pytest.mark.parametrize(
    ("row", "error"),
    [
        (dict(midi=33, voice="E", fret=5), "a fret needs a voice"),
        (dict(voice="A", fret=4.5), "integer fret"),
        (dict(midi=33, velocity=float("nan")), "velocity"),
        (dict(midi=33, play="palm"), "choose play"),
        (dict(midi=33, position=[[0.5, 0.1], [0.2, 0.4]]), "increase strictly"),
        (dict(midi=33, contact=dict(position=0.01)), "position"),
        (dict(midi=33, contact=dict(gesture="bow")), "pluck controls"),
    ],
)
def test_invalid(row, error):
    """Refuse unplayable controls with row context."""
    with pytest.raises(ValueError, match=f"note 1: .*{error}"):
        phrase([dict(at=0, **row)])


def test_no_stealing():
    """A named string must be free for a new note."""
    take = phrase([dict(at=t, voice="A", fret=2) for t in (0, 0.1)])
    with pytest.raises(ValueError, match="overlapping"):
        render(take, 16000)


def test_recall_and_control(tmp_path):
    """A saved card recalls the same take, with seed and velocity still effective."""
    card = tmp_path / "bass.toml"
    card.write_bytes(CARD.read_bytes())

    def play(v, seed=94, **kwargs):
        return render(
            phrase([dict(at=0, midi=33, velocity=v, **kwargs)], tail=0.25, card=card, seed=seed),
            16000,
        )

    x = play(0.85)
    assert np.array_equal(x, play(0.85))
    assert not np.array_equal(x, play(0.85, 95))
    assert np.std(x) > np.std(play(0.3))
    assert np.std(x) > np.std(play(0.85, play="ghost"))
    assert len(x) == 8800
    card.write_text(card.read_text().replace("position_mm=135", "position_mm=75"))
    assert not np.array_equal(x, play(0.85))


def test_score_and_kit():
    """The backbeat has a separate deterministic generator."""
    score = phrase(**read(GROOVE)).score
    assert np.array_equal(drums(score), drums(score))
    assert len(score.notes) == 28
    assert score.seed == 94


def test_line_chord_and_motion():
    """Play two touching notes under one finger, then a dyad with a moving mute."""
    take = phrase(
        [
            dict(at=0, voice="A", fret=3, velocity=0.8),
            dict(at=0.5, voice="A", fret=5, link="hammer", velocity=0.6),
            dict(at=1, voice="E", fret=5, mute=[[0, 0], [1, 0.9]]),
            dict(at=1, voice="D", fret=7, position=[[0, 0.15], [1, 0.3]]),
        ],
        tail=0.25,
    )
    events = allocate(
        list(zip(take.score.notes, take.gestures, strict=True)), take.setup, take.contact, 16000
    )
    assert events[0].connects and events[1].linked
    assert events[1].note.velocity == 0.6
    assert events[2].start == events[3].start
    assert events[2].value("mute", 0.5, 0) == 0.45
    assert np.std(render(take, 16000)) > 0


def test_loudness_and_stem():
    """Verify the listening path on a short attack using the actual meter."""
    from play import measure

    take = phrase([dict(at=0, midi=33)], tail=0.5)
    x = render(take, 32000)
    level, peak = measure(x, 32000)
    louder, _ = measure(x * 2, 32000)
    assert 5.95 < louder - level < 6.1
    assert level < peak < 0


def test_player_controls_and_overrides():
    """Check precedence, alternating fingers, exact stops and gate-relative pitch."""
    from play import inspect_take

    take = phrase(
        [
            dict(at=0, midi=36, release_ms=40, stop=0.75),
            dict(at=1, midi=36, bend=[[0, 0], [1, 2]], offset_ms=12),
            dict(at=2, midi=36, angle_deg=-15, callus=1, volume=0.4),
        ],
        tempo=120,
        cycle=["i", "m"],
        hand=dict(angle_deg=20, callus=0.6),
        touches=dict(i=dict(finger="index", angle_deg=8), m=dict(finger="middle")),
        grid=dict(callus=[[0, 0], [2, 0.9]]),
    )
    first, second, third = inspect_take(take, 16000)["notes"]
    assert first["angle_deg"] == 8 and third["angle_deg"] == -15
    assert first["width_mm"] > third["width_mm"]
    assert first["gate_s"] == 0.1875 and first["mute"][-1] == (1, 1)
    assert second["at_s"] == 0.512 and second["pitch"][-1] == (1, 38)
    assert take.controls["volume"][1][-1] == 0.4


def test_hardness_changes_attack_spectrum():
    """At fixed velocity and angle a hard contact retains more upper partials."""

    def brightness(**kw):
        note = dict(at=0, midi=36, noise=0, position=0.17, **kw)
        x = render(phrase([note], tail=0.25), 16000)[:1600]
        return np.std(np.diff(x)) / np.std(x)

    assert brightness(callus=1) > brightness(callus=0)
    assert brightness(play="pick", hardness=1) > brightness(play="pick", hardness=0)
    assert brightness(angle_deg=-60) > brightness(angle_deg=60)


def test_dynamic_pickup_and_volume():
    """Sweeps reuse identical excitation and crossfade both sensor signals."""
    row = [dict(at=0, midi=36)]

    def stem(**kwargs):
        return render(
            phrase(row, tempo=120, preset="wire", knobs={"middle": 0.5}, tail=0.25, **kwargs), 16000
        )

    a = stem(sweep={"blend": [[0, 0]]})
    b = stem(sweep={"blend": [[0, 1]]})
    both = stem(sweep={"blend": [[0, 0], [1, 1]], "volume": [[0, 1], [1, 0]]})
    t = np.arange(len(a)) / 8000
    assert not np.allclose(a, b)
    assert np.allclose(both, (a * (1 - t) + b * t) * (1 - t), rtol=1e-10, atol=1e-14)


def test_all_cards_and_examples():
    """Check every string over its full fret range and resolve all study rows."""
    from bass import RIGS
    from play import inspect_take
    from tour import ORDER, STUDIES

    assert set(ORDER) == set(RIGS)
    for name in ORDER:
        take = phrase(**read(CARD.with_name("range.toml")), preset=name)
        assert len(inspect_take(take, 44100)["notes"]) == 8
        for course in take.setup.strings:
            assert course.at(course.tuning_midi + 24).stopped
    for name in STUDIES:
        inspect_take(phrase(**read(CARD.with_name(name + ".toml"))), 44100)


def test_harmonic_and_slide():
    """Sounding MIDI includes the harmonic interval and slide timing is in ms."""
    take = phrase(
        [
            dict(at=0, midi=48, play="harmonic"),
            dict(at=1, midi=38, slide_from=35, slide_ms=167, vibrato_cents=21),
        ]
    )
    a, b = take.score.notes
    assert a.sounding_midi == 48 and a.midi == 36
    assert b.glide_seconds == 0.167 and b.vibrato_depth == 0.21


@pytest.mark.parametrize(
    ("settings", "error"),
    [
        (dict(grid=dict(callus=[[0, 0.2], [9, 1.01]])), "callus"),
        (dict(knobs=dict(blend=0.5)), "two pickups"),
        (dict(knobs=dict(middel=1)), "unknown knob"),
        (dict(hand=dict(finger="wrong")), "choose finger"),
        (dict(hand=dict(stop=1.1)), "stop"),
        (dict(hand=dict(angle_deg=99)), "angle_deg"),
        (dict(hand=dict(release_ms=50, mute=[[0, 1]])), "release_ms"),
        (dict(sweep=dict(tone=[[0, 1]]), hand=dict(tone=0.2)), "curve or note"),
        (dict(cycle=["unknown"]), "cycle needs"),
        (dict(hand=dict(slide_from=34, bend=[[0, 0]])), "slide_from"),
        (dict(preset="missing"), "choose preset"),
    ],
)
def test_control_errors(settings, error):
    """Reject ambiguous and unbounded inputs before rendering audio."""
    with pytest.raises(ValueError, match=error):
        phrase([dict(at=0, midi=36)], **settings)


def test_locked_comparison():
    """A mix of short stops, ordinary mutes and ghost taps keeps the original clock."""
    from play import inspect_take, variants

    rows = [
        dict(at=0, midi=33, play="mute"),
        dict(at=1, midi=36, play="ghost"),
        dict(at=2, midi=37, stop=0.91, release_ms=50),
        dict(at=3, midi=38),
        dict(at=4, midi=39, articulation="staccato"),
    ]
    takes = variants(dict(notes=rows), None, ["pick", "mute", "slap", "pop"])
    for take in takes.values():
        assert take.score == takes["solo"].score
        assert take.gestures[1] == takes["solo"].gestures[1]
        assert take.score.notes[1].gate == pytest.approx(0.095 * 0.65)
        assert take.gestures[2].mute[0][0] == takes["solo"].gestures[2].mute[0][0]
        assert take.gestures[2].mute[0][1] == take.gestures[2].contact.mute
        assert inspect_take(take, 44100)["notes"][0]["stop_frame"] == round(0.3 * 0.65 * 44100)
    assert takes["mute"].gestures[3].contact.mute == 0.65


def test_inactive_controls():
    """An inapplicable explicit input gets an explanation and leaves the audio alone."""
    from play import inspect_take

    for play, field in (("pick", "callus"), ("fingerstyle", "hardness"), ("ghost", "impact")):
        row = dict(at=0, midi=36, play=play)
        take = phrase([dict(row, **{field: 1})], tail=0.25)
        info = inspect_take(take, 16000)["notes"][0]
        assert any(s.startswith(field + ":") for s in info["inactive"])
        assert np.array_equal(render(take, 16000), render(phrase([row], tail=0.25), 16000))


@pytest.mark.parametrize("play", ["slap", "pop"])
def test_impact_reversible(play):
    """A repeated hard attack varies. No impact remains in the pitched decay."""
    rows = [
        dict(at=i, voice="E", fret=5, velocity=v, play=play, noise=0, stop=0.85, beats=1)
        for i, v in enumerate([0.35, 0.6, 0.85, 0.85])
    ]

    def stem(**opts):
        return render(phrase(rows, tempo=150, tail=0.25, **opts), 16000)

    off = stem(hand={"impact": 0})
    assert np.array_equal(off, stem(response="original"))
    on = stem()
    assert np.array_equal(on, stem())
    samples = round(0.045 * 16000)
    delta = (on - off)[: 4 * 6400].reshape(4, 6400)
    assert not delta[:, samples:].any()
    assert not np.array_equal(delta[2], delta[3])
    assert np.all(np.diff(np.std(delta[:3], axis=1)) > 0)
    assert np.std(on[2 * 6400 + samples : 2 * 6400 + 4000]) > 1e-5


def test_hand_contrast():
    """Check attack band separation, fundamental retention and explicit controls."""
    from scipy.signal import butter, sosfilt

    rate = 16000
    notes = [
        dict(at=i, voice=s, fret=f, velocity=v, beats=1, stop=0.91)
        for i, (s, f, v) in enumerate(
            [("E", 5, 0.45), ("E", 5, 0.85), ("D", 7, 0.45), ("D", 7, 0.85)]
        )
    ]

    def bands(style, response):
        take = phrase(
            notes,
            tempo=150,
            tail=0.25,
            style=style,
            response=response,
            hand={"position": 0.17, "noise": 0.12},
        )
        x = render(take, rate)

        def band(lo, hi, first, end):
            y = sosfilt(butter(3, [lo, hi], fs=rate, btype="bandpass", output="sos"), x)
            return np.std(y[: 4 * 6400].reshape(4, 6400)[:, first:end], axis=1)

        return band(30, 145, 1600, 4800), band(500, 3000, 0, 640)

    low_finger, high_finger = bands("fingerstyle", "refined")
    low_pick, high_pick = bands("pick", "refined")
    assert np.all(high_pick / low_pick > high_finger / low_finger)
    for style, low in [("fingerstyle", low_finger), ("pick", low_pick)]:
        old, _ = bands(style, "original")
        assert np.max(abs(20 * np.log10(low / old))) < 1


def test_short_score_and_kit(tmp_path):
    """A short supplied score gets the same kit, including the cropped drum release."""
    from play import compare
    from scipy.io import wavfile

    compare(tmp_path, None, dict(notes=[dict(at=0, midi=33, beats=0.1)], tail=0.25), ["pick"])

    def load(name):
        return wavfile.read(tmp_path / f"{name}.wav")[1]

    for suffix in ("", "-dry"):
        for solo, mix in [("solo", "mix"), ("pick", "pick-mix")]:
            diff = load(mix + suffix) - load(solo + suffix)
            assert np.allclose(diff, load("drums" + suffix), atol=1e-7)


def test_hinge_recall():
    """Keep Hinge on the original response, including unchanged ghost timing."""
    take = phrase(**read(GROOVE))
    assert not any(g.impact or g.blade for g in take.gestures)
    assert all(
        n.gate == pytest.approx(0.06175)
        for n, g in zip(take.score.notes, take.gestures, strict=True)
        if g.play == "ghost"
    )
    refined = phrase(**(read(GROOVE) | {"response": "refined"}))
    assert refined.score == take.score
    assert any(g.impact for g in refined.gestures)
    assert any(g.blade for g in refined.gestures)


def test_pickup_automation_includes_impact():
    """Impact cannot bypass muted pickups or a moving blend."""
    row = [dict(at=0, midi=33, play="slap")]

    def stem(blend):
        return render(
            phrase(
                row,
                tempo=120,
                preset="wire",
                tail=0.25,
                knobs={"middle": 0.5},
                sweep={"blend": blend},
            ),
            16000,
        )

    first = stem([[0, 0]])
    second = stem([[0, 1]])
    curve = stem([[0, 0], [0.08, 1]])
    t = np.minimum(1, np.arange(len(curve)) / 640)
    assert np.allclose(curve, first * (1 - t) + second * t, rtol=1e-10, atol=1e-14)
    assert not render(phrase(row, tail=0.25, knobs={"volume": 0}), 16000).any()
