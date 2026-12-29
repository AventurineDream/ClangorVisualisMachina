"""Download the immutable archive fixtures before running the offline test suite."""

import sys
from pathlib import Path

from clangor_visualis_machina.releases import install, parse_index


def main() -> None:
    """Populate a test-only XDG fixture directory using the shipped digest pins."""
    output = Path(sys.argv[1])
    index = parse_index(Path("catalog-index.json").read_bytes())
    fixed = {
        "nurse-log-the-forest-has-a-pocket.html.gz",
        "nurse-log-low-water-ward.html.gz",
        "drowning-collective-lanterns-under-load.html.gz",
        "quiet-machinery-soft-ground-overhead.html.gz",
        "drowning-collective-the-shape-that-stays.html.gz",
        "coupon-seance-buy-one-haunt-one-free.html.gz",
        "drowning-collective-buoyant.html.gz",
        "coupon-seance-more-room-to-move.html.gz",
        "quiet-machinery-instruments-for-measuring-dusk.html.gz",
        "coupon-seance-antiphons-for-heavy-shoes.html.gz",
    }
    # Exercise the V2 catalog's multipart transport before native playback tests.
    fixed.update(name for name, row in index.items() if row.bundle.url.endswith(".part000"))
    for asset in sorted(fixed):
        install(index[asset], root=output)


if __name__ == "__main__":
    main()
