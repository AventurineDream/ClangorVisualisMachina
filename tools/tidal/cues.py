"""Run using the instruments checkout's Studio to export a simple visual cue sheet."""

import argparse
import json
from pathlib import Path


def main():
    """Keep Studio entirely optional in the visual player."""
    from clangor_visualis_machina.studio.score import PerformanceScore

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("score", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    cues = {}
    for n in PerformanceScore.load(args.score).notes:
        line = n.line
        steps = line.steps if line and line.steps else [(0, n.sounding_midi)]
        for i, (at, key) in enumerate(steps):
            end = steps[i + 1][0] if i + 1 < len(steps) else n.gate
            velocity = line.velocities[i] if line and line.velocities else n.velocity
            cues.setdefault(n.member, []).append([n.onset + at, end - at, key, velocity])
    with args.output.open("x") as out:
        json.dump(cues, out, indent=1)
        out.write("\n")


if __name__ == "__main__":
    main()
