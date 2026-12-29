"""One-command replay entry point for ``experiments/flute-carbon`` (#99)."""

from __future__ import annotations

import sys
from pathlib import Path


def _run() -> int:
    """Add ``experiments/flute-carbon`` to ``sys.path`` and invoke CLI."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from flute_carbon.cli import main

    return main()


if __name__ == "__main__":
    raise SystemExit(_run())
