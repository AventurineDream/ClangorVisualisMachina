from pathlib import Path

import numpy as np
import pytest

from clangor_visualis_machina.registry import validate_roots
from clangor_visualis_machina.studio.instruments import synthesize
from clangor_visualis_machina.studio.rig import BandRig

ROOT = Path(__file__).resolve().parents[1]


def test_canonical_band_rigs_have_distinct_bass_and_fixed_controls():
    rigs = [
        BandRig.load(path) for path in sorted((ROOT / "bands" / "rigs").glob("B-0[1-4]-*.toml"))
    ]
    assert [rig.band for rig in rigs] == ["B-01", "B-02", "B-03", "B-04"]
    spectra = []
    for rig, member in zip(rigs[1:], ["Mica Low", "Briar Root", "Noor Low"], strict=True):
        event = dict(member=member, time=0.1, duration=0.6, midi=41)
        note = rig.note(event)
        assert note.instrument == "sub-bass"
        assert note.onset != event["time"]
        sample = synthesize(note, np.random.default_rng(3), 10)
        spectrum = np.abs(np.fft.rfft(sample))
        spectra.append(spectrum / np.linalg.norm(spectrum))
        with pytest.raises(ValueError, match="locked parameters: instrument"):
            rig.note(event | {"instrument": "piano"})
    assert all(
        np.linalg.norm(left - right) > 0.01
        for index, left in enumerate(spectra)
        for right in spectra[index + 1 :]
    )


def test_registry_reports_invalid_new_band_rig(tmp_path):
    source = ROOT / "bands"
    bands = tmp_path / "bands"
    rigs = bands / "rigs"
    rigs.mkdir(parents=True)
    name = "B-01-coupon-seance"
    (bands / f"{name}.md").write_bytes((source / f"{name}.md").read_bytes())
    text = (source / "rigs" / f"{name}.toml").read_text().replace("pan = -0.25", "pan = -2")
    (rigs / f"{name}.toml").write_text(text)
    assert any("note pan must be in" in str(problem) for problem in validate_roots([tmp_path]))
