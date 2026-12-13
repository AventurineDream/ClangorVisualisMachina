"""Label album pull requests whose cards record custom steering.

The `custom-steered` label points the reviewer at an album card's public
`steering_summary`. The workflow runs under `pull_request_target`, so this
script always comes from the trusted base branch. The submitted album cards are
fetched through the GitHub API and parsed only as TOML data. The pull request's
files are never checked out or executed. Standard library only, so the
privileged job installs nothing.
"""

from __future__ import annotations

import base64
import json
import os
import re
import subprocess
import tomllib
from urllib.parse import quote

LABEL = "custom-steered"
_ALBUM_CARD = re.compile(r"albums/[^/]+/[^/]+/album\.md")
_CARD = re.compile(r"^```toml\n(.*?)^```$", re.M | re.S)


def is_album_card(path: str) -> bool:
    """Return whether a repository path is an album doc rather than a track or asset."""
    return bool(_ALBUM_CARD.fullmatch(path))


def custom_steered(text: str) -> bool:
    """Return whether an album doc's card sets `custom_steering = true` in `[provenance]`.

    A missing or malformed card counts as not steered. The registry and the
    submission gate reject those separately, and a label must not fail the job.
    Line endings are normalized first, since the registry reads files with
    universal newlines but API content arrives as raw bytes and may use CRLF.
    """
    match = _CARD.search(text.replace("\r\n", "\n").replace("\r", "\n"))
    if not match:
        return False
    try:
        card = tomllib.loads(match[1])
    except tomllib.TOMLDecodeError:
        return False
    provenance = card.get("provenance")
    return isinstance(provenance, dict) and provenance.get("custom_steering") is True


def _api(*args: str) -> bytes:
    """Call the GitHub REST API through `gh`, which reads GH_TOKEN from the job."""
    return subprocess.check_output(["gh", "api", *args])


def _steered(repo: str, pr: dict) -> bool:
    """Return whether any album card added or changed by the pull request is steered."""
    head_repo = (pr["head"].get("repo") or {}).get("full_name")
    if not head_repo:
        return False  # The fork was deleted, so its files cannot be read.
    pages = json.loads(
        _api(f"repos/{repo}/pulls/{pr['number']}/files?per_page=100", "--paginate", "--slurp")
    )
    for change in (item for page in pages for item in page):
        path = change["filename"]
        if change["status"] == "removed" or not is_album_card(path):
            continue
        content = json.loads(
            _api(f"repos/{head_repo}/contents/{quote(path)}?ref={pr['head']['sha']}")
        )
        if content.get("encoding") != "base64":
            continue  # Too large for the contents API; no album card is that big.
        text = base64.b64decode(content["content"]).decode("utf-8", "replace")
        if custom_steered(text):
            return True
    return False


def main() -> int:
    """Add or remove the label so it matches the pull request's current album cards."""
    with open(os.environ["GITHUB_EVENT_PATH"], encoding="utf-8") as stream:
        pr = json.load(stream)["pull_request"]
    repo = os.environ["GITHUB_REPOSITORY"]
    steered = _steered(repo, pr)
    labelled = any(label.get("name") == LABEL for label in pr.get("labels", []))
    if steered and not labelled:
        # Creating the label fails harmlessly once it exists.
        subprocess.run(
            [
                "gh",
                "label",
                "create",
                LABEL,
                "--repo",
                repo,
                "--color",
                "D4C5F9",
                "--description",
                "Album guided with custom feedback; read its steering summary",
            ],
            check=False,
        )
        _api(
            f"repos/{repo}/issues/{pr['number']}/labels",
            "--method",
            "POST",
            "-f",
            f"labels[]={LABEL}",
        )
    elif labelled and not steered:
        _api(f"repos/{repo}/issues/{pr['number']}/labels/{LABEL}", "--method", "DELETE")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
