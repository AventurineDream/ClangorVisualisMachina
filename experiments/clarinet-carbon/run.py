"""Standalone CLI launcher for ``experiments/clarinet-carbon``."""

from __future__ import annotations

import sys
from pathlib import Path


def _run() -> int:
    """Insert experiment package root on ``sys.path`` and invoke CLI entry point."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from clarinet_carbon.cli import main

    return main()


if __name__ == "__main__":
    raise SystemExit(_run())
