import json
from pathlib import Path

import numpy as np
import pytest

from clangor_visualis_machina.viz import preview
from clangor_visualis_machina.viz.color import hue_rotate_oklch, linear, to_oklab
from clangor_visualis_machina.viz.fractals import (
    branch_segments,
    elastic_travel,
    escape_contours,
    voronoi_faults,
    warped_fbm,
)
from clangor_visualis_machina.viz.scene import Movement
from clangor_visualis_machina.viz.score import Score

STYLES = Path(__file__).resolve().parents[1] / "visual-groups" / "styles"


def test_hue_rotation_preserves_lightness_and_bounds_luminance():
    original = linear("#b96e6d")
    rotated = hue_rotate_oklch(original, np.linspace(-np.pi, np.pi, 25))
    np.testing.assert_allclose(to_oklab(rotated)[:, 0], to_oklab(original)[0], atol=2e-6)
    assert np.all((rotated >= 0) & (rotated <= 1))
    luma = np.array([0.2126, 0.7152, 0.0722])
    assert np.max(np.abs((rotated - original) @ luma)) <= 0.025001
    assert np.max(np.abs(rotated - original)) > 0.1


def test_fields_and_turnarounds_are_deterministic_and_finite():
    x, y = np.meshgrid(np.linspace(-2, 2, 21), np.linspace(-1, 1, 17))
    for field in (
        lambda: warped_fbm(x, y, 0.4),
        lambda: escape_contours(x, y, julia=-0.1 + 0.7j),
        lambda: voronoi_faults(x, y, 0.4),
    ):
        first = field()
        np.testing.assert_array_equal(first, field())
        assert np.isfinite(first).all() and first.std() > 0
    assert branch_segments(4).shape == (31, 2, 2)
    assert elastic_travel(4 - 1e-6, period=8) == pytest.approx(
        elastic_travel(4 + 1e-6, period=8), abs=1e-6
    )


@pytest.mark.parametrize("group", ["V-01", "V-02", "V-03", "V-04"])
@pytest.mark.parametrize(("motion", "color"), [("full", "truecolor"), ("still", "none")])
def test_style_preview_audit_in_silent_fallback(monkeypatch, capsys, group, motion, color):
    def source(album, movement):
        index = int(movement) - 1
        desc = Movement("style", index, 2, movement, "style", "Style", 0.3, (), None, None, 1)
        return preview._Source(desc, None, Score.from_payload({}))

    monkeypatch.setattr(preview, "_load", source)
    assert (
        preview.main(
            [
                "fixture",
                "all",
                "--audit",
                "--style",
                str(STYLES / f"{group}.toml"),
                "--size",
                "20x8",
                "--motion",
                motion,
                "--color",
                color,
            ]
        )
        == 0
    )
    report = json.loads(capsys.readouterr().out)
    assert len(report["tracks"]) == 2
    assert report["cross_track_distances"][0]["distance"] > 0
    assert all(track["flash"]["passed"] for track in report["tracks"])
    if motion == "still":
        assert all(track["mean_motion_delta"] == 0 for track in report["tracks"])
        assert all(track["hue_spread"] == 0 for track in report["tracks"])


def test_a_new_visual_groups_style_previews_and_audits(tmp_path, monkeypatch, capsys):
    style = tmp_path / "V-07.toml"
    style.write_text((STYLES / "V-01.toml").read_text().replace('"V-01"', '"V-07"'))

    def source(album, movement):
        index = int(movement) - 1
        desc = Movement("style", index, 2, movement, "style", "Style", 0.3, (), None, None, 1)
        return preview._Source(desc, None, Score.from_payload({}))

    monkeypatch.setattr(preview, "_load", source)
    arguments = ["fixture", "all", "--audit", "--style", str(style), "--size", "20x8"]
    assert preview.main(arguments) == 0
    report = json.loads(capsys.readouterr().out)
    assert all(track["flash"]["passed"] for track in report["tracks"])


@pytest.mark.parametrize("ident", ["V-1", "V-0001", "B-07", "v-07"])
def test_style_rejects_malformed_visual_group_ids(tmp_path, ident):
    from clangor_visualis_machina.viz.styles import Style

    style = tmp_path / "style.toml"
    style.write_text((STYLES / "V-01.toml").read_text().replace('"V-01"', f'"{ident}"'))
    with pytest.raises(ValueError, match="visual group ID"):
        Style.load(style)
