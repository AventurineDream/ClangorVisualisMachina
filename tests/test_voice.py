"""Voicebank tools: recording list, guides, take checks, draft labels, singing, DiffSinger export.

Real takes are replaced by tests/synthetic_singer.py, which sings each line on the guide's beats, so
these tests check what a singer would see: complete coverage, findings that name the bad take,
labels on the true onsets, sung pitch on the score's pitch, and identical repeat renders.
"""

import json
import re
import shutil
from pathlib import Path

import numpy as np
import pytest

from clangor_visualis_machina.cli import main
from clangor_visualis_machina.studio.instruments import RATE
from clangor_visualis_machina.studio.rig import BandRig
from clangor_visualis_machina.studio.score import Note, PerformanceScore
from clangor_visualis_machina.voice.audio import (
    note_hz,
    parse_pitch,
    pitch_name,
    read_wav,
    track_pitch,
    write_wav,
)
from clangor_visualis_machina.voice.bank import Voicebank, VoicebankLibrary, parse_oto
from clangor_visualis_machina.voice.diffsinger import export
from clangor_visualis_machina.voice.label import expected_aliases, missing_aliases
from clangor_visualis_machina.voice.phonemes import ARPABET_EN, parse_syllable
from clangor_visualis_machina.voice.reclist import (
    Timing,
    build_reclist,
    format_reclist,
    line_beats,
    parse_reclist,
)
from clangor_visualis_machina.voice.recording import check_layer, init_voicebank
from clangor_visualis_machina.voice.sing import sing
from synthetic_singer import SMALL, record_bank, sing_line

TIMING = Timing()


def covered(lines, inventory) -> set[str]:
    aliases = set()
    for line in lines:
        previous = None
        for text in line.syllables:
            syllable = parse_syllable(text, inventory)
            if line.style == "sustain":
                aliases |= {f"- {syllable.vowel}", f"{syllable.vowel} -"}
                continue
            aliases.add(" ".join((*syllable.onset[-1:], syllable.vowel)))
            if previous is not None:
                aliases.add(f"{previous} {syllable.onset[0]}")
            if syllable.coda:
                aliases.add(f"{syllable.vowel} {syllable.coda[0]}")
            previous = syllable.vowel
    return aliases


@pytest.mark.parametrize("inventory", [ARPABET_EN, SMALL], ids=["english", "small"])
def test_reclist_covers_every_transition_and_round_trips(inventory) -> None:
    lines = build_reclist(inventory)
    assert missing_aliases(covered(lines, inventory), inventory) == []
    assert parse_reclist(format_reclist(lines)) == lines
    assert build_reclist(inventory) == lines


def test_published_reclist_matches_the_generator() -> None:
    published = Path(__file__).parents[1] / "docs" / "voice" / "reclist-arpabet-en-1.txt"
    assert published.read_text(encoding="utf-8") == format_reclist(build_reclist(ARPABET_EN))


def test_english_reclist_stays_a_single_session() -> None:
    lines = build_reclist(ARPABET_EN)
    minutes = sum(line_beats(line, TIMING) for line in lines) * TIMING.beat / 60
    assert len(lines) <= 75 and minutes < 12


def test_lyrics_need_one_vowel_and_legal_consonants() -> None:
    assert parse_syllable("s t r iy t", ARPABET_EN).phonemes == ("s", "t", "r", "iy", "t")
    for bad in ("s t", "aa iy", "ng aa", "aa hh"):
        with pytest.raises(ValueError):
            parse_syllable(bad, ARPABET_EN)


def test_pitch_names_and_tracking() -> None:
    assert (parse_pitch("A3"), parse_pitch("C#4"), parse_pitch("Eb4")) == (57, 61, 63)
    assert pitch_name(61) == "C#4"
    t = np.arange(RATE) / RATE
    f0 = track_pitch(0.3 * np.sin(2 * np.pi * 220 * t))
    assert abs(np.median(f0[f0 > 0]) - 220) < 0.5


@pytest.fixture
def bank(tmp_path: Path) -> Path:
    """A labelled synthetic voicebank, VB-90, with one A3 layer."""
    root = tmp_path / "voicebanks" / "synthetic"
    lines = init_voicebank(root, "VB-90", "Synthetic", ["A3"], SMALL, TIMING)
    record_bank(root, lines, SMALL, TIMING, "A3", 57)
    assert main(["voice", "label", str(root)]) == 0
    return root


def test_init_writes_guides_and_refuses_to_overwrite(tmp_path: Path) -> None:
    lines = init_voicebank(tmp_path / "b", "VB-91", 'Wren "Low" Reed', ["A3", "D4"], SMALL, TIMING)
    for pitch in ("A3", "D4"):
        guide = read_wav(tmp_path / "b" / "guide" / pitch / f"{lines[0].id}.wav")
        assert len(guide.mono) == round(line_beats(lines[0], TIMING) * TIMING.beat * RATE)
    loaded = Voicebank.load(tmp_path / "b", require_labels=False)
    assert (loaded.name, loaded.inventory) == ('Wren "Low" Reed', SMALL)
    with pytest.raises(FileExistsError):
        init_voicebank(tmp_path / "b", "VB-91", "B", ["A3"], SMALL, TIMING)


def test_check_passes_good_takes_and_names_bad_ones(bank: Path) -> None:
    lines = parse_reclist((bank / "reclist.txt").read_text())
    directory = bank / "A3"
    assert [str(f) for f in check_layer(directory, lines, SMALL, TIMING, 57)] == []
    write_wav(directory / "001.wav", 4 * sing_line(lines[0], SMALL, TIMING, 57), 24)
    write_wav(directory / "002.wav", sing_line(lines[1], SMALL, TIMING, 60), 16)
    (directory / "003.wav").unlink()
    findings = [str(f) for f in check_layer(directory, lines, SMALL, TIMING, 57)]
    assert "error: A3/001.wav: clipped; lower the input gain" in findings
    assert "warning: A3/002.wav: 16-bit; 24-bit leaves more headroom" in findings
    assert any(re.match(r"error: A3/002\.wav: sung \+(29\d|30\d) cents", f) for f in findings)
    assert "error: A3/003.wav: not recorded yet" in findings


def test_check_reports_a_late_start(bank: Path) -> None:
    lines = parse_reclist((bank / "reclist.txt").read_text())
    write_wav(bank / "A3" / "002.wav", sing_line(lines[1], SMALL, TIMING, 57, late=0.4), 24)
    findings = [str(f) for f in check_layer(bank / "A3", lines, SMALL, TIMING, 57)]
    assert any(re.search(r"starts \+0\.(3[5-9]|4[0-5]) s from the guide", f) for f in findings)


def test_draft_labels_cover_the_bank_and_sit_on_the_beat(bank: Path) -> None:
    voicebank = Voicebank.load(bank)
    assert missing_aliases(voicebank.aliases(), SMALL) == []
    assert expected_aliases(SMALL) - voicebank.aliases() <= {"l aa"}
    entries = {e.alias: e for e in parse_oto((bank / "A3" / "oto.ini").read_text())}
    # In line 002, "l iy" is the second syllable, so its vowel starts on beat 5.
    vowel = entries["l iy"].offset + entries["l iy"].preutterance
    assert abs(vowel - 5 * TIMING.beat) < 0.02


def test_label_keeps_hand_edits(bank: Path, capsys: pytest.CaptureFixture[str]) -> None:
    edited = (bank / "A3" / "oto.ini").read_text() + "# checked by ear\n"
    (bank / "A3" / "oto.ini").write_text(edited)
    assert main(["voice", "label", str(bank)]) == 0
    assert (bank / "A3" / "oto.ini").read_text() == edited
    assert (bank / "A3" / "oto.draft.ini").is_file()
    assert "pass --force" in capsys.readouterr().out


def sung(audio: np.ndarray, note: Note) -> float:
    """Median sung pitch in the middle of a note, as a MIDI number."""
    f0 = track_pitch(audio)
    middle = f0[round((note.onset + 0.15) * 200) : round((note.onset + note.gate - 0.1) * 200)]
    return 69 + 12 * np.log2(np.median(middle[middle > 0]) / 440)


def phrase(**extra) -> list[Note]:
    lyrics = [("l aa", 60), ("s iy", 62), ("t aa n", 64), ("aa", 65), ("s t iy", 55)]
    return [
        Note("Singer", "vocals", 0.5 + 0.6 * i, 0.55, midi=m, lyric=w, voicebank="VB-90", **extra)
        for i, (w, m) in enumerate(lyrics)
    ]


def mixdown(pieces) -> np.ndarray:
    audio = np.zeros(5 * RATE)
    for start, piece, _ in pieces:
        audio[start : start + len(piece)] += piece[: len(audio) - start]
    return audio


def test_sung_notes_hit_their_pitch_and_render_identically(bank: Path) -> None:
    notes = phrase()
    audio = mixdown(sing(notes, Voicebank.load(bank)))
    assert all(abs(sung(audio, note) - note.midi) < 0.1 for note in notes)
    assert np.array_equal(audio, mixdown(sing(notes, Voicebank.load(bank))))


def test_formant_shift_moves_the_vowel_not_the_pitch(bank: Path) -> None:
    def vowel(formant: float) -> np.ndarray:
        note = Note(
            "S", "vocals", 0.5, 1.0, midi=57, lyric="aa", voicebank="VB-90", formant=formant
        )
        return mixdown(sing([note], Voicebank.load(bank)))[round(0.8 * RATE) : round(1.3 * RATE)]

    def centroid(audio: np.ndarray) -> float:
        power = np.abs(np.fft.rfft(audio * np.hanning(len(audio)))) ** 2
        hz = np.fft.rfftfreq(len(audio), 1 / RATE)
        return float(np.sum((hz * power)[hz < 4000]) / np.sum(power[hz < 4000]))

    lower, plain, higher = (centroid(vowel(shift)) for shift in (-4, 0, 4))
    assert lower < plain / 1.1 and higher > plain * 1.15
    bright = mixdown(sing(phrase(formant=4), Voicebank.load(bank)))
    assert abs(sung(bright, phrase()[0]) - 60) < 0.1


def test_missing_samples_and_bad_lyrics_fail_clearly(bank: Path) -> None:
    oto = bank / "A3" / "oto.ini"
    oto.write_text(
        "".join(line for line in oto.read_text().splitlines(True) if "=aa n," not in line)
    )
    voicebank = Voicebank.load(bank)
    with pytest.raises(ValueError, match="no sample for 'aa n'"):
        sing([Note("S", "vocals", 0, 1, lyric="l aa n", voicebank="VB-90")], voicebank)
    with pytest.raises(ValueError, match="cannot start a syllable"):
        sing([Note("S", "vocals", 0, 1, lyric="n aa", voicebank="VB-90")], voicebank)
    with pytest.raises(ValueError, match="need a lyric and a voicebank"):
        Note("S", "vocals", 0, 1, voicebank="VB-90")
    with pytest.raises(ValueError, match="only vocals notes"):
        Note("S", "piano", 0, 1, lyric="aa")


def test_library_finds_banks_by_id_and_hash_tracks_content(bank: Path) -> None:
    library = VoicebankLibrary(bank.parent)
    digest = library.get("VB-90").sha256()
    with pytest.raises(ValueError, match="voicebank VB-99: no folder"):
        library.get("VB-99")
    oto = bank / "A3" / "oto.ini"
    oto.write_text(oto.read_text().replace(",30\n", ",31\n", 1))
    assert Voicebank.load(bank).sha256() != digest


def test_demo_writes_a_sung_wav(bank: Path, tmp_path: Path) -> None:
    out = tmp_path / "demo.wav"
    assert main(["voice", "demo", str(bank), str(out), "--lyrics", "l aa, s iy, t aa n"]) == 0
    audio = read_wav(out).mono
    assert np.max(np.abs(audio)) == pytest.approx(0.8, abs=0.01)


def test_rig_locks_a_singers_voicebank_and_formant(tmp_path: Path) -> None:
    rig = tmp_path / "rig.toml"
    rig.write_text(
        'version = 1\nband = "B-99"\nroom_seconds = 0.4\nroom_seed = 3\n\n'
        '[[members]]\nname = "Wren"\ninstrument = "vocals"\nvoicebank = "VB-90"\nformant = 2\n'
        'controls = ["vibrato_depth"]\nvelocity = [0.5, 0.9]\n'
    )
    loaded = BandRig.load(rig)
    note = loaded.note({"member": "Wren", "time": 0, "duration": 1, "midi": 60, "lyric": "l aa"})
    assert (note.voicebank, note.formant, note.lyric) == ("VB-90", 2, "l aa")
    with pytest.raises(ValueError, match="locked parameters: formant"):
        loaded.note({"member": "Wren", "time": 0, "duration": 1, "lyric": "aa", "formant": 0})


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg required for MP3 encoding")
def test_render_sings_and_records_the_voicebank_hash(bank: Path, tmp_path: Path) -> None:
    album = tmp_path / "album"
    (album / "performance").mkdir(parents=True)
    rows = "".join(
        f'\n[[notes]]\nmember = "Wren"\ninstrument = "vocals"\nvoicebank = "VB-90"\n'
        f'lyric = "{lyric}"\ntime = {time}\nduration = 0.55\nmidi = {midi}\n'
        for lyric, time, midi in (("l aa", 0.2, 60), ("s iy", 0.8, 62), ("t aa n", 1.4, 64))
    )
    rows += '\n[[notes]]\nmember = "Iris"\ninstrument = "piano"\ntime = 0.1\nduration = 2.5\n'
    (album / "performance" / "01.toml").write_text(f'title = "Sung"\nduration = 3\n{rows}')
    args = ["render", str(album), "--voicebanks", str(bank.parent)]
    assert main([*args, "--output", str(tmp_path / "one")]) == 0
    assert main([*args, "--output", str(tmp_path / "two")]) == 0
    for name in ("01.mp3", "01.score.json", "audio-qa.json"):
        assert (tmp_path / "one" / name).read_bytes() == (tmp_path / "two" / name).read_bytes()
    report = json.loads((tmp_path / "one" / "audio-qa.json").read_text())
    assert report[0]["voicebanks"] == {"VB-90": Voicebank.load(bank).sha256()}
    assert report[0]["member_rms"]["Wren"] > 0.005


def test_diffsinger_export_matches_the_score(tmp_path: Path) -> None:
    notes = phrase()
    notes.append(Note("Singer", "vocals", 5.0, 0.8, midi=60, lyric="l iy", voicebank="VB-90"))
    segments = export(notes, SMALL, prefix="en")
    assert len(segments) == 2
    first = segments[0]
    durations = [float(d) for d in first["note_dur"].split()]
    assert sum(float(d) for d in first["ph_dur"].split()) == pytest.approx(sum(durations))
    counts = [int(n) for n in first["ph_num"].split()]
    phonemes = first["ph_seq"].split()
    assert sum(counts) == len(phonemes) and len(counts) == len(first["note_seq"].split())
    assert phonemes[:3] == ["SP", "en/l", "en/aa"]
    assert first["note_seq"].split()[:3] == ["rest", "C4", "D4"]
    start = first["offset"]
    assert first["offset"] + durations[0] == pytest.approx(notes[0].onset)
    f0 = [float(v) for v in first["f0_seq"].split()]
    at = round((notes[1].onset + 0.2 - start) / 0.005)
    assert f0[at] == pytest.approx(note_hz(62), abs=0.1)
    assert len(f0) == round(sum(durations) / 0.005) + 1


def test_ds_command_exports_a_member(tmp_path: Path) -> None:
    score = tmp_path / "01.toml"
    score.write_text(
        'title = "Sung"\nduration = 3\n\n[[notes]]\nmember = "Wren"\ninstrument = "vocals"\n'
        'voicebank = "VB-90"\nlyric = "l aa"\ntime = 0.5\nduration = 1\nmidi = 60\n'
    )
    out = tmp_path / "wren.ds"
    assert main(["voice", "ds", str(score), "--member", "Wren", "-o", str(out)]) == 0
    assert json.loads(out.read_text())[0]["ph_seq"] == "SP l aa SP"
    assert PerformanceScore.load(score).notes[0].lyric == "l aa"
