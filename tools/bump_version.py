"""Advance CVM's overhaul, patch or catalog number in the source tree."""

import argparse
import re
from pathlib import Path

_SOURCE = Path(__file__).resolve().parents[1] / "src/clangor_visualis_machina/__init__.py"
_FIELDS = ("major", "patch", "catalog")
_RELEASE = re.compile(r'^VERSION_LABEL = "V([0-9]+\.[0-9]+\.[0-9]+)"$', re.MULTILINE)


def next_version(version: str, field: str) -> str:
    """Increment one decimal field, retaining widths and zeroing fields to its right."""
    if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version):
        raise ValueError(f"Invalid CVM version {version!r}")
    parts = version.split(".")
    index = _FIELDS.index(field)
    parts[index] = str(int(parts[index]) + 1).zfill(len(parts[index]))
    for pos in range(index + 1, len(parts)):
        parts[pos] = "0" * len(parts[pos])
    return ".".join(parts)


def bump_version(field: str, *, dry_run: bool = False) -> str:
    """Update only the release literal, refusing missing or ambiguous declarations."""
    source = _SOURCE.read_text(encoding="utf-8")
    matches = list(_RELEASE.finditer(source))
    if len(matches) != 1:
        raise ValueError(f"Expected exactly one CVM version in {_SOURCE}")
    match = matches[0]
    result = next_version(match[1], field)
    if not dry_run:
        start, end = match.span(1)
        _SOURCE.write_text(source[:start] + result + source[end:], encoding="utf-8")
    return f"V{result}"


def main() -> None:
    """Print the next public label and write it unless previewing."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("field", choices=_FIELDS)
    parser.add_argument("--dry-run", action="store_true", help="Only print the proposed release")
    args = parser.parse_args()
    print(bump_version(args.field, dry_run=args.dry_run))


if __name__ == "__main__":
    main()
