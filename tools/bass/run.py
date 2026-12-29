"""Run this isolated adapter against the verified #88 snapshot without a checkout."""

import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

SUBMISSION = "0c48109c4ba54b31c2b99d65987647972c1885da"
HERE = Path(__file__).resolve().parent


def main():
    """Expose only the needed Python package from the pinned local object."""
    entry, *args = sys.argv[1:] or ["play"]
    commands = {
        "play": [str(HERE / "play.py")],
        "tour": [str(HERE / "tour.py")],
        "review": [str(HERE / "review.py")],
        "measure": [str(HERE / "measure.py")],
        "test": ["-m", "pytest", str(HERE / "test_bass.py")],
    }
    if entry not in commands:
        raise SystemExit("choose play, tour, review, measure or test")
    with TemporaryDirectory(prefix="cvm94-") as folder:
        archive = Path(folder) / "submission.zip"
        package = "src/clangor_visualis_machina/"
        with archive.open("wb") as f:
            subprocess.run(
                [
                    "git",
                    "archive",
                    "--format=zip",
                    SUBMISSION,
                    package + "__init__.py",
                    package + "playalong",
                    package + "studio",
                ],
                cwd=HERE.parents[1],
                stdout=f,
                check=True,
            )
        env = dict(os.environ, PYTHONPATH=str(archive / "src"))
        status = subprocess.run([sys.executable, *commands[entry], *args], env=env, check=False)
        return status.returncode


if __name__ == "__main__":
    sys.exit(main())
