"""Score lane: contract reader, builder, MusicXML exchange, composition import and score view.

The prototype track is B-03/A-04/02, "Code Blue at Half Speed" (Nurse Log): fuzz guitar,
acoustic drum kit, tempo changes and a free-time coda. Tests read the packaged map and the
shared fixture; MuseScore-dependent checks skip when MuseScore is absent, and the internal
path is tested with MuseScore turned off.
"""

from __future__ import annotations

import copy
import gzip
import io
import json
import zipfile
from pathlib import Path

import pytest

from clangor_visualis_machina.scores import (
    build,
    catalog,
    clock,
    compose,
    engrave,
    musescore,
    musicxml,
    roundtrip,
    tui,
    views,
)
from clangor_visualis_machina.scores.model import ScoreMapError, load, parse
from clangor_visualis_machina.scores.pitch import parse_key, spell
from clangor_visualis_machina.scores.player import ScoreOverlay

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests" / "fixtures" / "scores" / "code-blue-excerpt.score.json"
TRACK = "B-03/A-04/02"


@pytest.fixture(scope="module")
def score():
    return catalog.load_score(TRACK)


@pytest.fixture(scope="module")
def exported(score):
    return musicxml.export_bytes(score)


# ------------------------------------------------------------------------------- contract


def test_fixture_is_a_valid_excerpt_of_the_packaged_map(score) -> None:
    """The shared fixture parses, and its hash names the packaged map it was cut from."""
    excerpt = load(FIXTURE)
    assert excerpt.track.id == TRACK
    assert excerpt.excerpt["source_hash"] == score.source_hash
    assert {p.id for p in excerpt.parts} == {p.id for p in score.parts}
    full = {n.id: n for n in score.notes}
    assert all(full[n.id] == n for n in excerpt.notes)


def test_fixture_carries_every_field_the_other_lanes_need() -> None:
    """IDs, provenance, written/sounding, seconds and beats, tempo, frets, drum pieces."""
    excerpt = load(FIXTURE)
    assert excerpt.source_hash.startswith("sha256:") and excerpt.sources
    qpms = {s.qpm for s in excerpt.tempo.segments}
    assert {72.0, 138.0, 150.0, None} <= qpms
    tenor = [n for n in excerpt.notes if n.part == "tavi-reed.tenor-saxophone"]
    assert all(n.written == n.sounding + 14 and n.spelling for n in tenor)
    guitar = [n for n in excerpt.notes if n.part == "hollis-chord.fuzz-guitar"]
    assert guitar and all(n.string and n.fret is not None for n in guitar)
    assert all(n.status_of("fret") == "inferred" for n in guitar)
    kit = [n for n in excerpt.notes if n.part == "oren-floor.acoustic-drum-kit"]
    assert {"kick", "snare", "hat", "china", "side-stick"} <= {n.piece for n in kit}
    coda = [n for n in excerpt.notes if n.section == "Coda"]
    assert coda and all(n.beat is None and n.status_of("beat") == "missing" for n in coda)
    conflicts = excerpt.coverage["conflicts"]
    assert any(c["field"] == "piece" and "ride bell" in c["detail"] for c in conflicts)
    assert {m["field"] for m in excerpt.coverage["missing"]} == {"member", "beat"}
    surge = [n for n in excerpt.notes if n.status_of("beat") == "inferred"]
    assert surge and all(n.section.startswith("Surge") and n.dev_s for n in surge)
    assert any(
        i["field"] == "beat" and i["scope"].startswith("Surge1")
        for i in excerpt.coverage["inferred"]
    )
    rain = excerpt.part("production.rain")
    assert rain.member is None and rain.kind == "production"


@pytest.mark.parametrize(
    ("mutate", "message"),
    [
        (lambda d: d.update(schema="cvm.score-map/9"), "schema"),
        (lambda d: d["track"].update(id="B-3/A-04/02"), "track.id"),
        (lambda d: d["notes"][0].update(start_s=d["notes"][0]["start_s"] + 0.5), "beat"),
        (lambda d: d["parts"][0].update(id="Tenor Sax"), "member-slug.part-slug"),
    ],
)
def test_reader_rejects_documents_that_break_the_contract(mutate, message) -> None:
    """A changed schema, malformed ids or a beat that disagrees with its seconds fail."""
    document = json.loads(FIXTURE.read_text(encoding="utf-8"))
    broken = copy.deepcopy(document)
    mutate(broken)
    with pytest.raises(ScoreMapError) as raised:
        parse(broken)
    assert message in str(raised.value).lower()


def test_builder_reproduces_the_packaged_map_exactly(tmp_path) -> None:
    """Rebuilding from the repository's docs and archive gives byte-identical output."""
    document = build.build(ROOT, TRACK)
    target = tmp_path / "map.json.gz"
    build.write_map(document, target)
    packaged = build.MAPS_DIR / build.map_filename(TRACK)
    assert target.read_bytes() == packaged.read_bytes()


def test_key_spelling_follows_the_track_key() -> None:
    """E-flat phrygian has seven flats; its notes spell with flats, not sharps."""
    assert parse_key("Eb phrygian").fifths == -7
    assert spell(63, -7).name(ascii_only=True) == "Eb4"
    assert spell(64, -7).name(ascii_only=True) == "Fb4"


# ------------------------------------------------------------------------------- exchange


def test_internal_round_trip_keeps_everything_it_exports(score, exported) -> None:
    """Pitches, spelling, durations, marks, frets, drums, tempo, timing and ids survive."""
    report = roundtrip.compare(score, musicxml.read_bytes(exported), "internal")
    failed = [c for c in report.checks if not c.ok]
    assert failed == []
    assert report.stats["matched"] == len(score.notes)
    assert report.stats["max_attack_error"] <= roundtrip.TIMING_TOLERANCE_S


def test_repeats_and_endings_unroll_in_playback_order() -> None:
    """First/second endings and a three-times repeat play in order."""
    report = roundtrip.compare_repeats(musicxml.read_bytes(roundtrip.repeat_case()), "internal")
    assert report.ok, report.render()


def test_exchange_losses_are_enumerated(score) -> None:
    """What MusicXML cannot carry is listed with counts, not silently dropped."""
    areas = {loss.area for loss in roundtrip.exchange_losses(score)}
    assert {"provenance status", "archive roles", "free time", "drum note values"} <= areas


def test_export_writes_octave_clef_guitar_and_tab(exported) -> None:
    """Guitar is a treble-8vb staff at sounding pitch plus a six-line TAB staff."""
    text = exported.decode()
    guitar = text[text.index('<part id="P3">') : text.index('<part id="P4">')]
    assert "<clef-octave-change>-1</clef-octave-change>" in guitar
    assert "<sign>TAB</sign>" in guitar and "<transpose>" not in guitar
    assert "<fret>" in guitar and "<string>" in guitar


def test_reader_refuses_entities_and_reads_compressed_files(exported) -> None:
    """Entity declarations are refused; .mxl containers are unpacked."""
    with pytest.raises(musicxml.MusicXMLError):
        musicxml.read_bytes(b'<?xml version="1.0"?><!DOCTYPE x [<!ENTITY a "b">]><score-partwise/>')
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr(
            "META-INF/container.xml",
            '<container><rootfiles><rootfile full-path="score.musicxml"/></rootfiles></container>',
        )
        archive.writestr("score.musicxml", exported)
    imported = musicxml.read_bytes(buffer.getvalue())
    assert imported.misc["cvm-track-id"] == TRACK


def test_round_trip_runs_without_musescore(score, monkeypatch, tmp_path) -> None:
    """With MuseScore off, the internal route still runs and says MuseScore did not."""
    monkeypatch.setenv(musescore.ENV, "off")
    assert musescore.find() is None
    reports = roundtrip.run(score, musescore=musescore.find(), workdir=tmp_path)
    assert [r.route for r in reports][:3] == [
        "exchange design (any reader)",
        "internal reader",
        "internal reader, repeat case",
    ]
    assert reports[1].ok and reports[2].ok
    assert not reports[3].ok and "not installed" in reports[3].render()


@pytest.mark.skipif(musescore.find() is None, reason="MuseScore is not installed")
def test_musescore_round_trip_reports_its_losses(score, tmp_path) -> None:
    """Through MuseScore, pitches/durations/drums/repeats hold; losses are named."""
    reports = roundtrip.run(score, musescore=musescore.find(), workdir=tmp_path)
    track, repeats = reports[3], reports[4]
    by_name = {c.name: c for c in track.checks}
    for kept in (
        "pitches (sounding / drum piece)",
        "durations (notated)",
        "drum pieces",
        "tempo map",
    ):
        assert by_name[kept].ok, by_name[kept].detail
    assert repeats.ok, repeats.render()
    assert not by_name["CVM identity (track id, source hash, part ids)"].ok


def test_studio_draft_from_musicxml_keeps_credits_and_timing(score, exported) -> None:
    """Import writes a Studio draft that Studio loads, with performed times within 2 ms."""
    text, report = compose.draft_studio_score(musicxml.read_bytes(exported), score)
    assert compose.note_count(text) == len(score.notes)
    assert "skipped" not in "\n".join(report)
    import tomllib

    rows = tomllib.loads(text)["notes"]
    members = {r["member"] for r in rows}
    assert members == {p.member for p in score.parts if p.member} | {"Rain"}
    performed = sorted(r["time"] + r.get("microtiming", 0) for r in rows)
    archive = sorted(n.start_s for n in score.notes)
    assert max(abs(a - b) for a, b in zip(performed, archive, strict=True)) < 0.002


def test_studio_draft_never_invents_a_credit(score, exported) -> None:
    """A part no credited member plays is skipped and reported."""
    text = exported.decode().replace("Harp (Mira Fern)", "Theremin (Someone New)")
    text = text.replace('name="cvm-part-id">mira-fern.harp<', 'name="cvm-part-id">x.y<')
    draft, report = compose.draft_studio_score(musicxml.read_bytes(text.encode()), score)
    assert "Someone New" not in draft
    assert any("skipped part 'Theremin (Someone New)'" in line for line in report)


# ------------------------------------------------------------------------------- views


def test_views_place_the_guitar_tab_and_drum_pieces(score) -> None:
    """Guitar tab shows inferred frets on the right string; drum tab shows each piece row."""
    index = views.ScoreIndex(score)
    state = views.ViewState(bar=index.measure_index(21))
    tab = [
        "".join(t for t, _ in line)
        for line in views.guitar_tab(index, state, 80, 30, views.Glyphs())
    ]
    assert any("frets inferred" in line for line in tab)
    d_string = next(line for line in tab if line.startswith("D "))
    assert "1" in d_string
    kit = [
        "".join(t for t, _ in line) for line in views.drum_tab(index, state, 80, 20, views.Glyphs())
    ]
    rows = {line[:2] for line in kit}
    assert {"BD", "SD", "HH", "Ch", "SS"} <= rows


@pytest.mark.parametrize(("width", "height"), [(32, 12), (40, 16), (60, 20), (80, 24), (120, 40)])
@pytest.mark.parametrize("tab", [name for name, _ in views.TABS])
def test_every_tab_fits_narrow_and_normal_terminals(score, width, height, tab) -> None:
    """No line passes the terminal width, and focus shows without color."""
    view = tui.ScoreView(
        score, tab=tab, actions=tui.Actions(folder=lambda _t: Path("/nonexistent"))
    )
    view.set_position(70.0, playing=True)
    text = tui.plain(view, width, height)
    lines = text.split("\n")
    assert len(lines) <= height
    assert all(len(line) <= width for line in lines)
    assert "[" in lines[1]  # the focused tab is bracketed
    if tab in {"arrangement", "lead-sheet", "drums"}:
        assert "[22]" in text  # selected bar, visible in no-color output


def test_score_view_keys(score) -> None:
    """Tabs, bar moves, follow, seek, help and close; player keys pass through."""
    view = tui.ScoreView(score)
    view.set_position(70.0, playing=True)
    assert view.state.bar == view.index.measure_index(22)
    assert view.handle("4").kind == "used" and view.state.tab == "guitar"
    assert view.handle("}").kind == "used" and view.state.tab == "drums"
    assert view.handle("]").kind == "used" and not view.follow
    view.set_position(71.0, playing=True)
    assert view.state.bar == view.index.measure_index(23)  # follow off: stays put
    outcome = view.handle("enter")
    assert outcome.kind == "seek"
    assert outcome.seconds == pytest.approx(
        score.tempo.seconds_at(view.index.measures[view.state.bar].start / 480)
    )
    for key in (" ", "k", ",", ".", "j", "l", "left", "right", "m", "t", "q", "f", "tab"):
        assert view.handle(key).kind == "pass", key
    assert view.handle("?").kind == "used" and view.help
    assert view.handle("esc").kind == "used" and not view.help
    assert view.handle("o").kind == "close"


def test_follower_window_cannot_seek(score) -> None:
    """A window following the clock explains that seeking belongs to the player."""
    view = tui.ScoreView(score, can_seek=False)
    assert view.handle("enter").kind == "used"
    assert "seek from the player" in view.toast


def test_print_and_musescore_actions_without_musescore(score, monkeypatch, tmp_path) -> None:
    """Without MuseScore or lp, actions save files and say what is missing."""
    monkeypatch.setenv(musescore.ENV, "off")
    monkeypatch.setenv("PATH", str(tmp_path))
    actions = tui.Actions(folder=lambda _t: tmp_path / "out")
    assert "MuseScore not found" in actions.musescore(score)
    assert (tmp_path / "out" / f"{score.track.slug}-arrangement.musicxml").is_file()
    assert "needs MuseScore" in actions.pdf(score)
    assert "Saved" in actions.save(score)
    assert "\f" in (tmp_path / "out" / f"{score.track.slug}-print.txt").read_text()
    assert "No lp" in actions.printer(score)
    monkeypatch.delenv("TMUX", raising=False)
    monkeypatch.delenv("DISPLAY", raising=False)
    monkeypatch.delenv("WAYLAND_DISPLAY", raising=False)
    assert "in another terminal run:" in actions.window(score, tmp_path / "feed.json")


def test_print_text_keeps_every_credit(score) -> None:
    """The print header lists each credit as the track doc gives it."""
    text = views.print_text(score)
    for credit in score.credits:
        assert f"{credit['member']} — {credit['part']}" in text


# ------------------------------------------------------------------------------- clock


def test_clock_feed_publishes_extrapolates_and_closes(tmp_path) -> None:
    """A follower extrapolates while playing, holds when paused, and sees the player close."""
    writer = clock.ClockWriter(tmp_path)
    assert writer.publish(TRACK, 10.0, paused=False, speed=1.0, now=100.0)
    follower = clock.ClockFollower(writer.path)
    reading = follower.poll(now=100.5)
    assert reading.state == "playing" and reading.position_s == pytest.approx(10.5)
    assert not writer.publish(TRACK, 10.05, paused=False, speed=1.0, now=100.05)  # throttled
    writer.publish(TRACK, 12.0, paused=True, speed=1.0, now=103.0, force=True)
    assert follower.poll(now=110.0).position_s == 12.0
    writer.close()
    assert follower.poll(now=111.0).state == "closed"
    assert clock.newest(tmp_path) is None


# ------------------------------------------------------------------------------- shell


class _Entry:
    def __init__(self, asset: str, number: int) -> None:
        self.album = type("A", (), {"asset": asset})()
        self.track = type("T", (), {"number": number})()


def test_overlay_opens_only_for_tracks_with_a_score(tmp_path) -> None:
    """O on a track without a map says so; the overlay follows movement changes."""
    overlay = ScoreOverlay(feed_folder=tmp_path)
    assert overlay.show(_Entry("nurse-log-low-water-ward.html.gz", 1)) == catalog.NO_SCORE
    assert not overlay.active
    assert overlay.show(_Entry("nurse-log-low-water-ward.html.gz", 2)) is None
    assert overlay.active
    assert overlay.key("4").kind == "used"
    assert overlay.movement(_Entry("nurse-log-low-water-ward.html.gz", 3)) == catalog.NO_SCORE
    assert not overlay.active
    overlay.close()


def test_packaged_map_is_gzip_json(score) -> None:
    """The packaged map is compact gzip JSON with a fixed mtime (reproducible bytes)."""
    raw = (build.MAPS_DIR / build.map_filename(TRACK)).read_bytes()
    assert raw[4:8] == b"\x00\x00\x00\x00"
    assert json.loads(gzip.decompress(raw))["track"]["id"] == TRACK
    assert engrave.measures(score)[-1].free


@pytest.mark.parametrize("width", [32, 40, 60, 80, 120])
def test_inferred_labels_survive_narrow_terminals(score, width) -> None:
    """Guitar frets and drum accents/ghosts say "inferred" at every width."""
    for tab in ("guitar", "drums"):
        view = tui.ScoreView(score, tab=tab)
        view.set_position(70.0, playing=True)
        header = tui.plain(view, width, 12).split("\n")[3]
        assert "inferred" in header and len(header) <= width, (tab, header)


@pytest.mark.parametrize(
    ("size", "verb"),
    [("120 40", "split-window -h"), ("80 40", "split-window -v"), ("40 16", "new-window")],
)
def test_tmux_score_window_keeps_both_views_readable(monkeypatch, size, verb) -> None:
    """Wide panes split side by side, tall ones stack, small ones get their own window."""
    calls = []

    def fake(*args):
        calls.append(" ".join(args))
        out = size if args[0] == "display-message" else "3"
        return type("Done", (), {"returncode": 0, "stdout": out})()

    monkeypatch.setattr(tui, "_tmux", fake)
    message = tui._tmux_window("cvm score view --follow feed.json")
    assert calls[-1].startswith(verb) and "-d" in calls[-1].split()
    assert "focus stays here" in message


# ------------------------------------------------------------------------------- import edge cases


def _xml(*measures: str) -> bytes:
    """A one-part MusicXML document from measure bodies (divisions 1, 4/4 in measure 1)."""
    body = "".join(
        f'<measure number="{number}">{content}</measure>'
        for number, content in enumerate(measures, start=1)
    )
    return (
        '<?xml version="1.0"?><score-partwise version="4.0"><part-list>'
        '<score-part id="P1"><part-name>Lead (Someone)</part-name></score-part></part-list>'
        f'<part id="P1">{body}</part></score-partwise>'
    ).encode()


def _note(step: str, duration: int, *, chord: bool = False, cue: bool = False) -> str:
    return (
        f"<note>{'<cue/>' if cue else ''}{'<chord/>' if chord else ''}"
        f"<pitch><step>{step}</step><octave>4</octave></pitch>"
        f"<duration>{duration}</duration><voice>1</voice></note>"
    )


START = (
    "<attributes><divisions>1</divisions>"
    "<time><beats>4</beats><beat-type>4</beat-type></time></attributes>"
)


def _onsets(imported: musicxml.Imported) -> list[tuple[float, int]]:
    return [(n.onset, n.sounding) for n in imported.parts[0].notes]


def test_import_chord_heads_of_unequal_length_keep_the_measure() -> None:
    """A half note with a quarter-note chord head still fills two beats of the bar."""
    imported = musicxml.read_bytes(
        _xml(START + _note("C", 2) + _note("E", 1, chord=True) + _note("D", 2), _note("F", 4))
    )
    assert _onsets(imported) == [(0.0, 60), (0.0, 64), (2.0, 62), (4.0, 65)]


def test_import_cue_notes_keep_their_time() -> None:
    """A cue note's pitch is skipped but the note after it still starts after it."""
    imported = musicxml.read_bytes(_xml(START + _note("C", 1, cue=True) + _note("D", 3)))
    assert _onsets(imported) == [(1.0, 62)]
    assert imported.grace_skipped == 1


def test_import_applies_each_notes_own_transposition() -> None:
    """A transposition change mid-score affects only the notes after it."""
    transpose = "<attributes><transpose><chromatic>{}</chromatic></transpose></attributes>"
    imported = musicxml.read_bytes(
        _xml(
            START + transpose.format(-2) + _note("C", 4),
            transpose.format(0) + _note("C", 4),
        )
    )
    assert _onsets(imported) == [(0.0, 58), (4.0, 60)]
    assert imported.parts[0].chromatic == -2  # the part's opening transposition


def test_import_unrolls_nested_repeats() -> None:
    """An outer repeat around bars 1-4 and an inner one around bars 2-3 both play twice."""
    forward = '<barline location="left"><repeat direction="forward"/></barline>'
    backward = '<barline location="right"><repeat direction="backward"/></barline>'
    imported = musicxml.read_bytes(
        _xml(
            START + forward + _note("C", 4),
            forward + _note("D", 4),
            _note("E", 4) + backward,
            _note("F", 4) + backward,
        )
    )
    played = [n.measure for n in imported.parts[0].notes]
    assert played == [1, 2, 3, 2, 3, 4, 1, 2, 3, 2, 3, 4]
