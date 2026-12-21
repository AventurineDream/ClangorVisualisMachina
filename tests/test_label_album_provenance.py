"""Album PRs carry the custom-steered label exactly while a card records custom steering."""

import base64
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
CARD = '# Album\n\n```toml\n[album]\nid = "A-01"\n\n[provenance]\n{body}```\n\n## Concept\n'


def _labeller(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "tools"))
    import label_album_provenance

    return label_album_provenance


def _card(steering: bool) -> str:
    interaction = "custom-steered" if steering else "one-shot"
    body = f'interaction = "{interaction}"\ncustom_steering = {str(steering).lower()}\n'
    return CARD.format(body=body)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        (_card(True), True),
        (_card(False), False),
        (CARD.format(body='interaction = "one-shot"\n'), False),
        (CARD.format(body='custom_steering = "true"\n'), False),
        ("# Album\n\nNo card at all.\n", False),
        ("```toml\n[provenance\ncustom_steering = true\n```\n", False),
        (_card(True).replace("\n", "\r\n"), True),
        (_card(False).replace("\n", "\r\n"), False),
    ],
)
def test_only_a_card_that_records_custom_steering_counts(monkeypatch, text, expected):
    assert _labeller(monkeypatch).custom_steered(text) is expected


def test_only_album_docs_are_read(monkeypatch):
    labeller = _labeller(monkeypatch)
    assert labeller.is_album_card("albums/B-07-new-band/A-01-debut/album.md")
    assert not labeller.is_album_card("albums/B-07-new-band/A-01-debut/tracks/01-open.md")
    assert not labeller.is_album_card("albums/B-07-new-band/A-01-debut/album.md.bak")
    assert not labeller.is_album_card("docs/spec/worked-test/album.md")


def _run(monkeypatch, tmp_path, *, steered: bool, labelled: bool):
    """Run the labeller against a fake pull request and return the gh calls it made."""
    labeller = _labeller(monkeypatch)
    path = "albums/B-07-new-band/A-01-debut/album.md"
    pr = {
        "number": 7,
        "head": {"sha": "abc123", "repo": {"full_name": "fork/repo"}},
        "labels": [{"name": labeller.LABEL}] if labelled else [],
    }
    event = tmp_path / "event.json"
    event.write_text(json.dumps({"pull_request": pr}))
    monkeypatch.setenv("GITHUB_EVENT_PATH", str(event))
    monkeypatch.setenv("GITHUB_REPOSITORY", "owner/repo")
    files = [
        [
            {"filename": path, "status": "added"},
            {"filename": "albums/B-07-new-band/A-01-debut/tracks/01.md", "status": "added"},
        ]
    ]
    encoded = base64.b64encode(_card(steered).encode()).decode()
    calls: list[tuple[str, ...]] = []

    def api(*args):
        calls.append(("api", *args))
        if "/files" in args[0]:
            return json.dumps(files).encode()
        if "/contents/" in args[0]:
            assert (
                args[0].startswith("repos/fork/repo/contents/albums/") and "ref=abc123" in args[0]
            )
            return json.dumps({"encoding": "base64", "content": encoded}).encode()
        return b"{}"

    monkeypatch.setattr(labeller, "_api", api)
    monkeypatch.setattr(labeller.subprocess, "run", lambda args, **_: calls.append(tuple(args)))
    assert labeller.main() == 0
    return calls


def test_a_custom_steered_submission_gets_the_label(monkeypatch, tmp_path):
    calls = _run(monkeypatch, tmp_path, steered=True, labelled=False)
    assert ("api", "repos/owner/repo/issues/7/labels", "--method", "POST", "-f",
            "labels[]=custom-steered") in calls  # fmt: skip
    assert sum("/contents/" in call[1] for call in calls if call[0] == "api") == 1


def test_the_label_follows_the_card_when_steering_is_cleared(monkeypatch, tmp_path):
    calls = _run(monkeypatch, tmp_path, steered=False, labelled=True)
    assert calls[-1] == (
        "api",
        "repos/owner/repo/issues/7/labels/custom-steered",
        "--method",
        "DELETE",
    )


def test_a_steady_label_makes_no_changes(monkeypatch, tmp_path):
    for steered in (True, False):
        calls = _run(monkeypatch, tmp_path, steered=steered, labelled=steered)
        assert not any("--method" in call for call in calls)


def test_the_privileged_workflow_never_checks_out_the_pull_request():
    workflow = (ROOT / ".github/workflows/label-album-provenance.yml").read_text()
    assert "pull_request_target" in workflow
    assert "github.event.pull_request.head" not in workflow
    assert "ref:" not in workflow
    assert "run: python3 tools/label_album_provenance.py" in workflow
