"""Check seek, resize, held frames, palette validation and both encoder routes."""

from pathlib import Path

import numpy as np
import pytest
from PIL import Image
from plates import Card, Plates
from scorelight import Curve, controls, overlay, playhead, read_events
from show import FrameEncoder, cells


@pytest.mark.parametrize(
    "name",
    ["water", "till", "porch", "tram", "loom", "above", "twelve", "bloom", "receipt", "sounding"],
)
def test_hold_resize_and_repeat(name):
    """Recreate a large held picture after a narrow seek and check both glyph paths."""
    plate = Plates(Card.load(Path(__file__).with_name(name + ".toml")))
    levels = [0.1, 0.5, 0.3]
    first = plate.paint(6.2, levels, 120, 40)
    small = plate.paint(0.3, levels, 40, 16)
    assert small.size == (40, 32)
    assert first.tobytes() == plate.paint(6.2, levels, 120, 40).tobytes()
    assert first.tobytes() != plate.paint(6.2, [1, 0, 0], 120, 40).tobytes()
    assert (
        plate.paint(9, levels, 80, 24, "still").tobytes()
        == plate.paint(0, [0, 0, 0], 80, 24, "still").tobytes()
    )
    encoder = FrameEncoder("truecolor")
    assert b"\x1b[38;2" in encoder.encode(cells(first))
    assert not encoder.encode(cells(first))
    mono = encoder.encode(cells(small, True))
    assert b"38;2" not in mono and mono.isascii()
    assert np.std(first) > 15


def test_control_diagnostic(tmp_path):
    """Reject boolean motion amounts and identify the control."""
    card = tmp_path / "bad.toml"
    card.write_text('scene="water"\nmotion=true\n')
    with pytest.raises(ValueError, match="motion"):
        Card.load(card)


def test_easing_and_diagnostics():
    """Check endpoint holds, exact keyframes, bounds and useful errors for live editing."""
    points = [[1, 0.2], [1.25, 1], [2, 0.5]]
    curve = Curve.read("fold", points, (0, 1))
    assert [curve(t) for t in (0, 1.25, 3)] == pytest.approx([0.2, 1, 0.5])
    assert max(curve(t) for t in np.linspace(1, 2, 90)) <= 1
    for bad in (True, [[1, 0], [1, 1]], [[2, 0], [1, 1]], float("nan"), -0.1):
        with pytest.raises(ValueError, match="fold"):
            Curve.read("fold", bad, (0, 1))
    with pytest.raises(ValueError, match="curves"):
        controls("tram", {"tilt": 1}, [])


def test_polygon_trail():
    """A custom layer should leave a tapering trail without requiring preceding frames."""
    triangle = {
        "shape": "polygon",
        "ink": 1,
        "x": [[0, 0], [1, 300]],
        "y": 20,
        "size": 9,
        "points": [[-1, -1], [1, 0], [-1, 1]],
        "trail": 4,
    }
    _, layers = controls("loom", {}, [triangle])
    img = Image.new("RGB", (320, 40))
    overlay(img, 1, [(0, 0, 0), (255, 0, 0)], layers, {})
    assert 0 < img.getpixel((245, 20))[0] < img.getpixel((300, 20))[0] == 255
    with pytest.raises(ValueError, match="points"):
        controls("loom", {}, [dict(triangle, points=[[0, 1]])])


@pytest.mark.parametrize("name", ["tram", "loom"])
def test_member_controls_and_hold(name, tmp_path):
    """An isolated pitch or velocity edit should move the picture with fixed audio bands."""
    plate = Plates(Card.load(Path(__file__).with_name(name + ".toml")))
    cues = tmp_path / "cues.json"
    cues.write_text('{"Ticket": [[6.0, 1, 70, 0.8], [6.1, 0.7, 60, 0.1]]}')
    events = read_events(cues)
    assert playhead(events, 6.2)["Ticket"][1] == 70
    assert playhead(events, 7.3)["Ticket"][0] == 0

    def frame(key, velocity, mode="full"):
        return plate.paint(6.2, [0, 0, 0], 640, 180, mode, {"Ticket": (velocity, key)}).tobytes()

    assert frame(52, 1) != frame(70, 1)
    assert frame(70, 1) != frame(70, 0.1)
    assert frame(52, 1, "still") == frame(70, 0.1, "still")
    cues.write_text('{"Ticket": [[6.0, 1, 70, -1]]}')
    with pytest.raises(ValueError, match="Ticket"):
        read_events(cues)


def test_new_drawing_from_empty_paper(tmp_path):
    """Create an original two-arm sign from a string and exercise its shared pivot."""
    f = tmp_path / "new.toml"
    f.write_text("""
scene="canvas"
motion=1
response=1
seed=11
ink=["#000","#fff","#f00","#0f0","#00f","#aaa"]
layers=[{use="arm", x=200,y=100,count=2,step=90,turn=[[0,0],[1,90]]}]
[symbols]
arm=[{box=[10,10], x={base=40,drive="Rail",amount=20},ink=1}]
""")
    plate = Plates(Card.load(f))

    def pose(t, velocity=0):
        return plate.paint(t, [0, 0, 0], 640, 180, notes={"Rail": (velocity, 63)})

    assert pose(0).getpixel((240, 100)) == pose(0).getpixel((200, 140)) == (255, 255, 255)
    assert pose(1).getpixel((240, 100)) == (0, 0, 0)
    assert pose(1).getpixel((160, 100)) == pose(0, 1).getpixel((260, 100)) == (255, 255, 255)


@pytest.mark.parametrize(
    ("data", "error"),
    [
        ({"layers": [{"use": "other"}]}, "unknown symbol"),
        ({"layers": [{"use": "loop"}], "symbols": {"loop": [{"use": "loop"}]}}, "circular"),
        (
            {
                "layers": [{"use": "dot", "count": 128}],
                "symbols": {"dot": [{"oval": [2, 2], "count": 128, "ink": 0}]},
            },
            "reduce copies",
        ),
        ({"layers": [{"path": "M0 0 C1 2", "ink": 1}]}, "coordinates"),
        ({"layers": [{"path": "M0 0 L10 4", "edge": 2, "turn": {"period": 0}}]}, "period"),
        ({"layers": [{"oval": [10, 5], "ink": 22}]}, "ink index"),
        ({"layers": [{"box": [1, 2], "ink": 1, "sclae": 0}]}, "sclae"),
    ],
)
def test_canvas_errors(data, error):
    """Reject ambiguous or excessive input before a live reload can replace good art."""
    from canvas import compile_scene

    with pytest.raises(ValueError, match=error):
        compile_scene(data, [(0, 0, 0)] * 6)


def test_silent_preview(tmp_path, monkeypatch, capsys):
    """Validate a card and export a silent still with no player or external assets."""
    import sys

    from show import main

    path = Path(__file__).with_name("above.toml")
    monkeypatch.setattr(sys, "argv", ["show.py", str(path), "--check"])
    main()
    assert "OK" in capsys.readouterr().out
    dest = tmp_path / "image.png"
    monkeypatch.setattr(sys, "argv", ["show.py", str(path), "--frame", "7", "--png", str(dest)])
    main()
    with Image.open(dest) as img:
        assert img.tobytes() == Plates(Card.load(path)).paint(7, [0, 0, 0], 640, 180).tobytes()
