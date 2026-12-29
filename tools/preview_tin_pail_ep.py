"""Create native Stage contact sheets for The Quiet Buoy using its rendered audio."""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
from PIL import Image

from clangor_visualis_machina.viz.preview import _load_rendered, _raster
from clangor_visualis_machina.viz.stage import Stage


def main():
    """Paint six spaced frames for each selected movement."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rendered", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--movement", default="all")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    sources = _load_rendered(args.rendered, "tin_pail_hepcats", args.movement)
    for source in sources:
        stage = Stage(80, 24, tier="quadrant", color_mode="truecolor", cell_aspect=2.0)
        stage.open(source.movement, source.features, source.score)
        frames = []
        for t in np.linspace(0, source.movement.duration_s - 1, 6):
            stage.frame(float(t), float(t), motion="full")
            frames.append(Image.fromarray(_raster(stage)))
        w, h = frames[0].size
        sheet = Image.new("RGB", (3 * w, 2 * h))
        for i, frame in enumerate(frames):
            sheet.paste(frame, ((i % 3) * w, (i // 3) * h))
        path = args.output / f"{source.movement.index + 1:02d}-sheet.png"
        sheet.save(path)
        print(path, flush=True)


if __name__ == "__main__":
    main()
