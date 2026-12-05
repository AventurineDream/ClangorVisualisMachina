"""Build a ready-to-paste Spec v2 commission from interactive selections."""

from __future__ import annotations

import argparse
import base64
import difflib
import re
import shutil
import subprocess
import sys
import termios
import tomllib
import tty
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from importlib.metadata import PackageNotFoundError, distribution
from pathlib import Path

from .registry import _MODEL, DIRECTION_LIMIT
from .releases import load_catalog

_HARNESSES = ("Claude Code", "Codex CLI", "Gemini CLI", "Antigravity", "Other single-model harness")
_SCOPES = ("EP", "LP", "2LP", "test")
_DATA = "share/clangor-visualis-machina"


@dataclass(frozen=True, slots=True)
class Choice:
    """A searchable option with separate machine value and display label."""

    value: str
    label: str


@dataclass(frozen=True, slots=True)
class Commission:
    """Visible inputs that fill the stock swarm prompt."""

    band: str
    visual_group: str
    album: str
    scope: str
    harness: str
    model: str
    band_seed: str = ""
    group_seed: str = ""
    direction: str = ""
    visual_direction: str = ""
    reviews: str = ""
    visual_reviews: str = ""


def _root() -> Path:
    candidate = Path(__file__).resolve().parents[2]
    if (candidate / "prompts" / "swarm.md").is_file():
        return candidate
    try:
        package = distribution("clangor-visualis-machina")
        for file in package.files or ():
            if file.as_posix().endswith(f"{_DATA}/prompts/swarm.md"):
                return Path(package.locate_file(file)).resolve().parents[1]
    except PackageNotFoundError:
        pass
    raise ValueError("the stock commission prompt is missing from this installation")


def _documents(root: Path, folder: str, key: str) -> dict[str, tuple[dict, str]]:
    documents = {}
    for path in sorted((root / folder).glob("*.md")):
        if path.name == "README.md":
            continue
        text = path.read_text(encoding="utf-8")
        match = re.search(r"^\x60\x60\x60toml\n(.*?)^\x60\x60\x60$", text, re.M | re.S)
        if match:
            card = tomllib.loads(match[1])[key]
            documents[card["id"]] = (card, text)
    return documents


def _rank(query: str, options: list[Choice]) -> list[Choice]:
    words = query.lower().split()
    if not words:
        return options
    exact = [choice for choice in options if all(word in choice.label.lower() for word in words)]
    if exact:
        return exact
    scored = [
        (
            max(
                difflib.SequenceMatcher(None, query.lower(), part).ratio()
                for part in choice.label.lower().split()
            ),
            choice,
        )
        for choice in options
    ]
    return [choice for score, choice in sorted(scored, key=lambda item: -item[0]) if score >= 0.55]


def _choose(
    title: str,
    options: list[Choice],
    default: str = "",
    *,
    accept: Callable[[str], object] | None = None,
) -> str:
    print(f"\n{title}")
    visible = options
    while True:
        for index, choice in enumerate(visible[:9], 1):
            print(f"  {index}. {choice.label}")
        if not visible:
            print("  No matches. Enter another search.")
        hint = f" · Enter for {default}" if default else ""
        query = input(f"Number or search{hint}: ").strip()
        if not query and default:
            return default
        if query.isascii() and query.isdigit() and 1 <= int(query) <= min(9, len(visible)):
            return visible[int(query) - 1].value
        if accept is not None and accept(query):
            return query
        visible = _rank(query, options)


def _short_text(label: str) -> str:
    """Read a one-line field with a live count on interactive terminals."""
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        text = input(f"{label} (up to {DIRECTION_LIMIT} characters): ").strip()
        if len(text) > DIRECTION_LIMIT:
            raise ValueError(f"{label} exceeds {DIRECTION_LIMIT} characters")
        return text
    fd = sys.stdin.fileno()
    original = termios.tcgetattr(fd)
    value = ""
    try:
        tty.setcbreak(fd)
        while True:
            print(f"\r\x1b[2K{label} [{len(value)}/{DIRECTION_LIMIT}] {value}", end="", flush=True)
            key = sys.stdin.read(1)
            if key in ("\n", "\r"):
                return value.strip()
            if not key or key == "\x04":
                raise EOFError
            if key in ("\x7f", "\b"):
                value = value[:-1]
            elif key.isprintable() and len(value) < DIRECTION_LIMIT:
                value += key
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, original)
        print()


def _review_notes(works: list[Choice], title: str) -> str:
    previous = list(works)
    notes = []
    while previous:
        selection = _choose(title, [*previous, Choice("", "Continue")], default="Continue")
        if selection in ("", "Continue"):
            break
        text = _short_text(f"{selection} review")
        if text:
            notes.append(f"{selection}: {text.replace('|', '¦')}")
        previous = [work for work in previous if work.value != selection]
    return " | ".join(notes)


def build_prompt(
    template: str, request: Commission, band_doc: str = "", group_doc: str = ""
) -> str:
    """Fill labeled input lines and attach the two selected public reference docs."""
    if request.scope == "test":
        template = template.replace("albums/", "docs/spec/worked-test/")
        template = (
            "This is a local test commission. Keep all generated files under "
            "docs/spec/worked-test/. Do not update public discographies or submit a release.\n\n"
            + template
        )
    lines = {
        "BAND": request.band,
        "BAND SEED": request.band_seed,
        "VISUAL GROUP": request.visual_group,
        "VISUAL GROUP SEED": request.group_seed,
        "ALBUM": request.album,
        "SCOPE": request.scope,
        "HARNESS": request.harness,
        "MODEL": request.model
        or "Identify your actual provider/model and use it in the generated files.",
        "DIRECTION": request.direction,
        "VISUAL DIRECTION": request.visual_direction,
        "REVIEWS": request.reviews,
        "VISUAL REVIEWS": request.visual_reviews,
        "DATE": date.today().isoformat(),
    }
    for label, value in lines.items():
        if "\n" in value or "\r" in value:
            raise ValueError(f"{label} must fit on one line")
        template, count = re.subn(
            rf"^{re.escape(label)}:.*$",
            lambda _, line=f"{label}: {value}": line,
            template,
            count=1,
            flags=re.M,
        )
        if count != 1:
            raise ValueError(f"stock prompt is missing {label}")
    for heading, doc in (("Band doc", band_doc), ("Visual group doc", group_doc)):
        pattern = r"(^\x60\x60\x60\x60markdown\n)(?=\x60\x60\x60\x60$)"
        start = template.index(heading)
        template = template[:start] + re.sub(
            pattern,
            lambda match, body=doc: match[1] + (body.rstrip() + "\n" if body else ""),
            template[start:],
            count=1,
            flags=re.M,
        )
    return template


def _clipboard(prompt: str) -> None:
    candidates = (("wl-copy",), ("xclip", "-selection", "clipboard"), ("pbcopy",))
    for command in candidates:
        if shutil.which(command[0]):
            try:
                subprocess.run(
                    command,
                    input=prompt,
                    text=True,
                    check=True,
                    timeout=4,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
            except (OSError, subprocess.SubprocessError):
                continue
            return
    if not sys.stdout.isatty():
        raise ValueError("clipboard unavailable")
    encoded = base64.b64encode(prompt.encode()).decode()
    print(f"\x1b]52;c;{encoded}\x07", end="", flush=True)


def _next_id(prefix: str, used: list[str]) -> str:
    number = 1 + max((int(item.split("-")[1]) for item in used), default=0)
    return f"{prefix}-{number:02d}"


def _wizard(root: Path) -> None:
    bands = _documents(root, "bands", "band")
    groups = _documents(root, "visual-groups", "visual_group")
    releases_by_band: dict[str, list[Choice]] = {}
    releases_by_group: dict[str, list[Choice]] = {}
    for release in load_catalog().values():
        record = release.record
        ident = record["album_id"]
        releases_by_band.setdefault(record["band_id"], []).append(
            Choice(ident, release.album.title)
        )
        releases_by_group.setdefault(record["visual_group_id"], []).append(
            Choice(ident, f"{release.album.title} · {release.album.band}")
        )
    choices = [
        Choice(
            band,
            f"{band} {card['name']} · {', '.join(card['genres'])} · "
            f"{len(releases_by_band.get(band, []))} albums",
        )
        for band, (card, _) in bands.items()
    ]
    band = _choose("1. Band", [*choices, Choice("NEW", "+ New Band")])
    band_doc = group_doc = band_seed = group_seed = ""
    if band == "NEW":
        band_seed = _short_text("New band seed")
        band_id = _next_id("B", [*bands, *releases_by_band])
        band_value = f"NEW {band_id}"
        default_group = "NEW"
    else:
        card, band_doc = bands[band]
        band_value = band
        default_group = card.get("house_visual_group", "NEW")
    group = _choose(
        "2. Visual group",
        [
            *[Choice(key, f"{key} {card['name']}") for key, (card, _) in groups.items()],
            Choice("NEW", "+ New Visual Group"),
        ],
        default=default_group,
    )
    if group == "NEW":
        group_seed = _short_text("New visual group seed")
        group_value = f"NEW {_next_id('V', [*groups, *releases_by_group])}"
    else:
        _, group_doc = groups[group]
        group_value = group

    scope = _choose(
        "3. Release format",
        [Choice(item, "Local test" if item == "test" else item) for item in _SCOPES],
        default="LP",
    )
    print("Use a native single-model harness. Avoid model routers such as OMP and T3.")
    harness = _choose("Target harness", [Choice(item, item) for item in _HARNESSES])
    model = _choose(
        "Model ID · Search by name or enter a full provider/model ID",
        [
            Choice("openai-codex/gpt-6.1-sol", "GPT-6.1 Sol · openai-codex/gpt-6.1-sol"),
            Choice("openai/gpt-5", "GPT-5 · openai/gpt-5"),
            Choice("anthropic/claude-opus-5-5", "Claude Opus 5.5 · anthropic/claude-opus-5-5"),
            Choice("google/gemini-2.5-pro", "Gemini 2.5 Pro · google/gemini-2.5-pro"),
            Choice("Agent identifies model", "Let your agent identify its model"),
        ],
        default="Agent identifies model",
        accept=_MODEL.fullmatch,
    )
    if model == "Agent identifies model":
        model = ""
    recordings = releases_by_band.get(band, [])
    local_albums = re.findall(r"^\|\s*(A-\d{2,3})\s*\|", band_doc, re.M)
    for directory in (root / "albums").glob(f"{band}-*/A-*"):
        match = re.match(r"^(A-\d{2,3})-", directory.name)
        if directory.is_dir() and match:
            local_albums.append(match[1])
    album = _next_id("A", [*local_albums, *(work.value for work in recordings)])
    direction = _short_text("4. Musical direction (optional)")
    reviews = _review_notes(recordings, "Review previous work (optional)")
    visual_direction = _short_text("5. Visual direction (optional)")
    visual_works = [work for work in releases_by_group.get(group, []) if work.value < album]
    visual_reviews = _review_notes(visual_works, "Previous visuals (optional)")
    work = Commission(
        band_value,
        group_value,
        album,
        scope,
        harness,
        model,
        band_seed,
        group_seed,
        direction,
        visual_direction,
        reviews,
        visual_reviews,
    )
    prompt = build_prompt((root / "prompts" / "swarm.md").read_text(), work, band_doc, group_doc)
    print(f"\n{work.album} · {work.band} / {work.visual_group} · {work.scope}")
    print(f"{work.harness} · {work.model or 'model identified by your agent'}")
    while True:
        action = (
            input("[Enter/y] Copy prompt   [p] Print prompt   [s] Save to file   [q] Quit: ")
            .strip()
            .lower()
        )
        if action in ("", "y"):
            try:
                _clipboard(prompt)
            except ValueError:
                print("Clipboard unavailable. Print the prompt or save it to a file.")
                continue
            print("Prompt copied.")
            return
        if action == "p":
            print(prompt, end="")
            return
        if action == "s":
            target = Path(input("Save as: ").strip()).expanduser()
            with target.open("x", encoding="utf-8") as output:
                output.write(prompt)
            print(f"Saved {target}")
            return
        if action == "q":
            return


def main(argv: list[str] | None = None) -> int:
    """Run the interactive commission wizard."""
    parser = argparse.ArgumentParser(prog="cvm commission", description=__doc__)
    parser.add_argument(
        "--root", type=Path, help="checkout with local public band and visual group docs"
    )
    args = parser.parse_args(argv)
    try:
        _wizard(args.root or _root())
    except (EOFError, KeyboardInterrupt):
        return 130
    except (OSError, KeyError, ValueError) as error:
        print(f"cvm commission: {error}", file=sys.stderr)
        return 2
    return 0
