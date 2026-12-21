"""Audition optional, speculative smoking and effort responses on both horns."""

import argparse
import tempfile
from dataclasses import replace
from pathlib import Path

from bank import BODIES, read_body, save_body
from play import match, prepare
from winds import ROOT, perform_line, read_line, record


def replay(out, name="ember", folder=BODIES, score=ROOT / "reserve.toml"):
    """Keep anatomy and exposure fixed. Switch one or both mappings off for controls."""
    out = prepare(out)
    line = read_line(score)
    body = read_body(name, folder)
    takes = {}
    for mode, settings in (
        ("off", dict(smoke_response=0, fatigue_response=0)),
        ("smoke", dict(fatigue_response=0)),
        ("effort", dict(smoke_response=0)),
        ("both", {}),
    ):
        with tempfile.TemporaryDirectory() as temp:
            bank = Path(temp) if settings else folder
            if settings:
                save_body(name, replace(body, **settings), bank)
            for horn in ["trumpet", "tenor"]:

                def play(which=horn, source=bank):
                    return perform_line(read_line(score), name, which, source)

                record(out, takes, f"{horn}-{mode}", line, play)
    return match(out, dict(sample_rate=line.rate, takes=takes))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--body", default="ember")
    parser.add_argument("--bank", type=Path, default=BODIES)
    parser.add_argument("--line", type=Path, default=ROOT / "reserve.toml")
    args = parser.parse_args()
    replay(args.out, args.body, args.bank, args.line)
