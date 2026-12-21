"""Check one Studio draft against its track docs and native painters before synthesis."""

import argparse
import re
from collections import Counter
from pathlib import Path

from check_album_submission import _card

from clangor_visualis_machina.studio.render import score_payload
from clangor_visualis_machina.studio.rig import BandRig
from clangor_visualis_machina.studio.score import PerformanceScore
from clangor_visualis_machina.viz.albums import build_scene
from clangor_visualis_machina.viz.scene import Movement
from clangor_visualis_machina.viz.score import Score


def check(album: Path, rig_path: Path, family: str) -> list[str]:
    """Load scores in render order, then resolve the scene each real sidecar will request."""
    card = _card(album / "album.md")["album"]
    rig = BandRig.load(rig_path)
    if rig.band != card["band"]:
        raise ValueError(f"expected a rig for {card['band']}, got {rig.band}")
    paths = sorted((album / "performance").glob("*.toml"))
    if not paths or len(paths) != len(card["tracks"]):
        raise ValueError(f"expected {len(card['tracks'])} performance scores, got {len(paths)}")
    summary = []
    reasons = Counter()
    for index, (path, doc) in enumerate(zip(paths, card["tracks"], strict=True)):
        track = _card(album / doc)["track"]
        score = PerformanceScore.load(path, rig)
        text = (album / doc).read_text(encoding="utf-8")
        picks = re.findall(r"^- Picked by .+?:[ \t]*Take [123][ \t]+—[ \t]+(.+)$", text, re.M)
        reasons.update(" ".join(reason.casefold().split()) for reason in picks)
        scene = re.search(r"^- \*\*Scene:\*\*[ \t]*(\S+)", text, re.M)
        if not scene:
            raise ValueError(f"{doc}: missing Scene line")
        for key, expected in (
            ("title", track["title"]),
            ("key", track["key"]),
            ("scene", scene[1]),
        ):
            actual = getattr(score, key)
            if actual != expected:
                raise ValueError(f"{path}: {key} is {actual!r}, expected {expected!r} from {doc}")
        minutes, seconds = map(int, track["length"].split(":"))
        if abs(score.duration - (minutes * 60 + seconds)) > 0.5:
            raise ValueError(f"{path}: duration {score.duration}s disagrees with {track['length']}")
        exported = Score.from_payload(score_payload(score))
        movement = Movement(
            family,
            index,
            len(paths),
            score.title,
            score.scene,
            score.title.upper(),
            score.duration,
            (),
            exported.bpm,
            exported.meter,
            score.seed,
        )
        try:
            painter = build_scene(movement)
        except ValueError as exc:
            raise ValueError(f"{path}: register {score.scene!r} with {family}: {exc}") from exc
        summary.append(
            f"{path.name} · {score.title} · {len(score.notes)} notes · "
            f"{score.scene} → {type(painter).__name__}"
        )
    # Shared choices can be intentional. Keep this advisory outside the release gate.
    for reason, count in reasons.most_common():
        if count > 1:
            summary.append(f"Review {count} picks with the same reason: {reason}")
    return summary


def main():
    """Report a focused error or the resolved painter for each movement."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("album", type=Path)
    parser.add_argument("--rig", type=Path, required=True)
    parser.add_argument("--family", required=True, help="Native album family used by viz.preview")
    args = parser.parse_args()
    try:
        print(*check(args.album, args.rig, args.family), sep="\n")
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
