"""Exercise light presets, transfers between artists' cards and reload boundaries."""

import sys
import tomllib
from pathlib import Path

import numpy as np
import pytest
from plates import Card, Plates
from shelf import BANK, save_symbol, start_card
from show import main


@pytest.mark.parametrize("name", BANK["look"])
def test_starter(name, tmp_path):
    """A one-command starter moves with time and sound and holds still on demand."""
    file = tmp_path / "scene.toml"
    start_card([name], "ion", file)
    scene = Plates(Card.load(file))

    def frame(t, low=0, mode="full"):
        return scene.paint(t, [low, 0, 0], 120, 40, mode).tobytes()

    initial = frame(1)
    assert frame(3) != initial
    assert frame(1, 1) != initial
    assert frame(1) == initial
    assert frame(1, 1, "still") == frame(9, 0, "still")
    assert frame(1, 1, "reduced") != frame(1, 1)
    assert np.std(np.frombuffer(initial, dtype="uint8")) > 5


def test_cli(tmp_path, monkeypatch, capsys):
    """Check the public commands with an exported, animated character."""

    def run(*args):
        monkeypatch.setattr(sys, "argv", ["show.py", *map(str, args)])
        main()
        return capsys.readouterr().out

    whale = Path(__file__).with_name("above.toml")
    assert "whale" in run(whale, "--symbols").splitlines()
    names = run("--presets").split()
    assert set(BANK["look"]) | set(BANK["palette"]) <= set(names)
    file = tmp_path / "lights.toml"
    run("--new", "tunnel", "silk", "--palette", "ember", "--out", file)
    assert "OK" in run(file, "--check")
    export = tmp_path / "whale.toml"
    run(whale, "--save-symbol", "whale", "--out", export, "--credit", "Study A")
    assert set(tomllib.loads(export.read_text())["symbols"]) == {"whale", "fin", "fluke", "spark"}
    assert Card.load(export).credits == ("Astra · Above the Timberline", "Study A")
    with pytest.raises(FileExistsError):
        save_symbol(whale, "whale", export)
    card = tmp_path / "new.toml"
    card.write_text(
        'scene="canvas"\npalette="acid"\nlibrary.a="whale.toml"\n'
        'layers=[{use="a.whale",x=320,y=180}]'
    )

    def pose(path):
        return Plates(Card.load(path)).paint(1, [0.5, 0, 0], 640, 180)

    original = pose(export)
    # Mask the two papers and verify every visible ink in the shared region.
    a, b = map(np.asarray, (original, pose(card)))
    mask = np.any(a != a[0, 0], axis=2)
    assert mask.sum() > 2000
    assert np.array_equal(a[mask], b[mask])


def test_linked_and_frozen(tmp_path):
    """A live link tracks art changes and per-use ink swaps leave the source alone."""
    source = tmp_path / "art.toml"
    source.write_text(
        'scene="canvas"\ncredits=["Artist"]\nlayers=[{use="face"}]\n'
        '[symbols]\nface=[{use="eye"}]\neye=[{box=[6,6],ink=2}]'
    )
    saved = tmp_path / "copy.toml"
    save_symbol(source, "face", saved, "Arrangement")
    assert Card.load(saved).credits == ("Artist", "Arrangement")
    show = tmp_path / "mix.toml"
    show.write_text(
        'scene="canvas"\nlibrary.a="art.toml"\n'
        'library.b={file="art.toml",recolor={2="#fedcba"}}\n'
        'layers=[{light="lotus"},{use="a.face",x=30,y=90},{use="b.face",x=90,y=90}]'
    )

    def pixel(path, x, y):
        return Plates(Card.load(path)).paint(0, [0, 0, 0], 640, 180).getpixel((x, y))

    assert pixel(show, 90, 90) == (254, 220, 186)
    assert pixel(show, 30, 90) == pixel(saved, 320, 180)
    source.write_text(source.read_text().replace("ink=2", "ink=3"))
    assert pixel(show, 30, 90) != pixel(saved, 320, 180)


@pytest.mark.parametrize(
    ("row", "error"),
    [
        ('light="silk",pulse=1.1', "pulse"),
        ('light="silk",pulse=-1.1', "pulse"),
        ('light="silk",pulse=true', "pulse"),
        ('light="bogus"', "unknown light"),
        ('light="lotus",use="fin"', "unknown light property"),
        ('light="coral",depth=7', "depth"),
        ('light="silk",detail=true', "detail"),
        ('light="julia",width=1', "width"),
        ('light="harp",gain=1.3', "gain"),
        ('light="coast",palette="bogus"', "palette"),
        ('light="crossfire",colors=[1,1,2,99]', "colors"),
    ],
)
def test_typo(row, error, tmp_path):
    """Reject invalid optics before replacing the playing scene."""
    file = tmp_path / "bad.toml"
    file.write_text('scene="canvas"\nlayers=[{' + row + "}]")
    with pytest.raises(ValueError, match=error):
        Card.load(file)


def test_file_boundary(tmp_path):
    """Links cannot leave the card folder via a parent or a symlink."""
    outside = tmp_path / "art.toml"
    outside.write_text('scene="canvas"')
    folder = tmp_path / "show"
    folder.mkdir()
    (folder / "link.toml").symlink_to(outside)
    card = folder / "test.toml"
    for target in ("link.toml", "../art.toml", str(outside)):
        card.write_text(f'scene="canvas"\nlibrary.a="{target}"\nlayers=[{{light="lotus"}}]')
        with pytest.raises(ValueError, match="TOML"):
            Card.load(card)


def test_offset_keeps_cue_on_time(tmp_path):
    """A phase offset must leave the authored beam opening on the song clock."""
    f = tmp_path / "cue.toml"

    def sample(offset):
        f.write_text(
            'scene="canvas"\nlayers=[{light="crossfire",rate=0,'
            "spread=[[0,0],[4,1]],offset=" + str(offset) + "}]"
        )
        return Plates(Card.load(f)).paint(4, [0, 0, 0], 120, 40).tobytes()

    assert sample(-4) == sample(0)


def test_pulse_changes_light_independently_of_geometry(tmp_path):
    """Compare visible output with a fixed light and the same written exposure."""
    path = tmp_path / "pulse.toml"

    def draw(gain, pulse="", bass=1, mode="full"):
        path.write_text(
            'scene="canvas"\npalette="ion"\nlayers=[{light="silk",drive="low",'
            f"amount=0,rate=0,gain={gain}{pulse}}}]"
        )
        return Plates(Card.load(path)).paint(0, [bass, 0, 0], 160, 45, mode).tobytes()

    base = draw(0.5)
    assert base == draw(0.5, bass=0) == draw(0.5, ",pulse=0.5", bass=0)
    assert draw(0.5, ",pulse=0.5") == draw(0.75) != base
    assert draw(0.5, ",pulse=-0.5") == draw(0.25) != base
    assert draw(0.5, ",pulse=0.5", mode="reduced") == draw(0.56)
    assert draw(0.5, ",pulse=0.5", mode="still") == base
    assert draw(0, ",pulse=1") == draw(0)
    assert draw(0.8, ",pulse=1") == draw(1)
