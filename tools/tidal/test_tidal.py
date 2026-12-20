"""Check seek, resize, held frames, palette validation and both encoder routes."""

from pathlib import Path

import numpy as np
import pytest
from plates import Card, Plates
from show import FrameEncoder, cells


@pytest.mark.parametrize("name", ["water", "till", "porch"])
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
