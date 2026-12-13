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
from dataclasses import dataclass, replace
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


def _clipboard(prompt: str) -> bool:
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
            return True
    if not sys.stdout.isatty():
        raise ValueError("clipboard unavailable")
    encoded = base64.b64encode(prompt.encode()).decode()
    print(f"\x1b]52;c;{encoded}\x07", end="", flush=True)
    return False


def _next_id(prefix: str, used: list[str]) -> str:
    number = 1 + max((int(item.split("-")[1]) for item in used), default=0)
    return f"{prefix}-{number:02d}"


def _choose_model(current: str = "") -> str:
    model = _choose(
        "Model ID · Search by name or enter a full provider/model ID",
        [
            Choice("openai-codex/gpt-6.1-sol", "GPT-6.1 Sol · openai-codex/gpt-6.1-sol"),
            Choice("openai/gpt-5", "GPT-5 · openai/gpt-5"),
            Choice("anthropic/claude-opus-5-5", "Claude Opus 5.5 · anthropic/claude-opus-5-5"),
            Choice("google/gemini-2.5-pro", "Gemini 2.5 Pro · google/gemini-2.5-pro"),
            Choice("Agent identifies model", "Let your agent identify its model"),
        ],
        default=current or "Agent identifies model",
        accept=_MODEL.fullmatch,
    )
    return "" if model == "Agent identifies model" else model


def _wizard(root: Path, *, pause_on_finish: bool) -> None:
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
    band_options = [*choices, Choice("NEW", "+ New Band")]
    group_options = [
        *[Choice(key, f"{key} {card['name']}") for key, (card, _) in groups.items()],
        Choice("NEW", "+ New Visual Group"),
    ]
    scope_options = [Choice(item, "Local test" if item == "test" else item) for item in _SCOPES]
    harness_options = [Choice(item, item) for item in _HARNESSES]
    band_id = _next_id("B", [*bands, *releases_by_band])
    group_id = _next_id("V", [*groups, *releases_by_group])

    def choose_band() -> tuple[str, str, str]:
        band = _choose("1. Band", band_options)
        if band == "NEW":
            return f"NEW {band_id}", _short_text("New band seed"), "NEW"
        return band, "", bands[band][0].get("house_visual_group", "NEW")

    def choose_group(default: str) -> tuple[str, str]:
        group = _choose("2. Visual group", group_options, default=default)
        if group == "NEW":
            return f"NEW {group_id}", _short_text("New visual group seed")
        return group, ""

    def next_album(band: str) -> str:
        band_doc = bands.get(band, ({}, ""))[1]
        used = re.findall(r"^\|\s*(A-\d{2,3})\s*\|", band_doc, re.M)
        for directory in (root / "albums").glob(f"{band}-*/A-*"):
            match = re.match(r"^(A-\d{2,3})-", directory.name)
            if directory.is_dir() and match:
                used.append(match[1])
        return _next_id("A", [*used, *(work.value for work in releases_by_band.get(band, []))])

    def recording_reviews(band: str) -> str:
        return _review_notes(releases_by_band.get(band, []), "Review previous work (optional)")

    def visual_reviews(group: str, album: str) -> str:
        works = [work for work in releases_by_group.get(group, []) if work.value < album]
        return _review_notes(works, "Previous visuals (optional)")

    band, band_seed, default_group = choose_band()
    group, group_seed = choose_group(default_group)
    scope = _choose("3. Release format", scope_options, default="LP")
    print("Use a native single-model harness. Avoid model routers such as OMP and T3.")
    harness = _choose("Target harness", harness_options)
    model = _choose_model()
    album = next_album(band)
    direction = _short_text("4. Musical direction (optional)")
    reviews = recording_reviews(band)
    visual_direction = _short_text("5. Visual direction (optional)")
    work = Commission(
        band,
        group,
        album,
        scope,
        harness,
        model,
        band_seed,
        group_seed,
        direction,
        visual_direction,
        reviews,
        visual_reviews(group, album),
    )
    template = (root / "prompts" / "swarm.md").read_text()

    def edit(work: Commission) -> Commission:
        fields = [
            Choice("band", f"Band · {work.band} {work.band_seed}".rstrip()),
            Choice("group", f"Visual group · {work.visual_group} {work.group_seed}".rstrip()),
            Choice("scope", f"Release format · {work.scope}"),
            Choice("harness", f"Target harness · {work.harness}"),
            Choice("model", f"Model · {work.model or 'Agent identifies model'}"),
            Choice("direction", f"Musical direction · {work.direction or 'None'}"),
            Choice("reviews", f"Previous work reviews · {work.reviews or 'None'}"),
            Choice("visual_direction", f"Visual direction · {work.visual_direction or 'None'}"),
            Choice("visual_reviews", f"Previous visual reviews · {work.visual_reviews or 'None'}"),
        ]
        # The picker displays nine numbered items, so Enter provides the way back.
        field = _choose("Edit a response", fields, default="return to summary")
        match field:
            case "band":
                band, seed, _ = choose_band()
                album = next_album(band)
                if band != work.band and work.reviews:
                    print("Previous work reviews were cleared because the band changed.")
                kept_visual_reviews = " | ".join(
                    review
                    for review in work.visual_reviews.split(" | ")
                    if review and review.split(":", 1)[0] < album
                )
                if kept_visual_reviews != work.visual_reviews:
                    print("Visual reviews outside the new album's discography were cleared.")
                return replace(
                    work,
                    band=band,
                    band_seed=seed,
                    album=album,
                    reviews=work.reviews if band == work.band else "",
                    visual_reviews=kept_visual_reviews,
                )
            case "group":
                default = "NEW" if work.visual_group.startswith("NEW ") else work.visual_group
                group, seed = choose_group(default)
                if group != work.visual_group and work.visual_reviews:
                    print("Previous visual reviews were cleared because the visual group changed.")
                return replace(
                    work,
                    visual_group=group,
                    group_seed=seed,
                    visual_reviews=work.visual_reviews if group == work.visual_group else "",
                )
            case "scope":
                return replace(work, scope=_choose("Release format", scope_options, work.scope))
            case "harness":
                return replace(
                    work, harness=_choose("Target harness", harness_options, work.harness)
                )
            case "model":
                return replace(work, model=_choose_model(work.model))
            case "direction":
                return replace(work, direction=_short_text("Musical direction (blank clears)"))
            case "reviews":
                print("Replace previous work reviews. Choose Continue to end the replacement.")
                return replace(work, reviews=recording_reviews(work.band))
            case "visual_direction":
                return replace(
                    work, visual_direction=_short_text("Visual direction (blank clears)")
                )
            case "visual_reviews":
                print("Replace previous visual reviews. Choose Continue to end the replacement.")
                return replace(work, visual_reviews=visual_reviews(work.visual_group, work.album))
        return work

    while True:
        print(f"\n{work.album} · {work.band} / {work.visual_group} · {work.scope}")
        print(f"{work.harness} · {work.model or 'model identified by your agent'}")
        action = (
            input("[Enter/y] Copy prompt   [e] Edit answers   [p] Print   [s] Save   [q] Quit: ")
            .strip()
            .lower()
        )
        if action == "q":
            return
        if action == "e":
            work = edit(work)
            continue
        if action not in ("", "y", "p", "s"):
            continue

        band_doc = bands.get(work.band, ({}, ""))[1]
        group_doc = groups.get(work.visual_group, ({}, ""))[1]
        prompt = build_prompt(template, work, band_doc, group_doc)
        if action in ("", "y"):
            try:
                copied = _clipboard(prompt)
            except ValueError:
                print("Clipboard unavailable. Print the prompt or save it to a file.")
                continue
            if copied:
                print("Prompt copied. Paste it into your agent and send it.")
            else:
                print("Clipboard copy requested. Paste the prompt into your agent and send it.")
                print("If pasting fails, print or save the prompt instead.")
                continue
        elif action == "p":
            print(prompt, end="")
            print("\nCopy the prompt above, paste it into your agent, and send it.")
        else:
            target = Path(input("Save as: ").strip()).expanduser()
            try:
                with target.open("x", encoding="utf-8") as output:
                    output.write(prompt)
            except OSError as error:
                print(f"Could not save the prompt: {error}")
                continue
            print(f"Saved {target}. Open it, then paste the prompt into your agent and send it.")
        if pause_on_finish:
            input("Press Enter to return to the library.")
        return


def main(argv: list[str] | None = None, *, pause_on_finish: bool = False) -> int:
    """Run the interactive commission wizard."""
    parser = argparse.ArgumentParser(prog="cvm commission", description=__doc__)
    parser.add_argument(
        "--root", type=Path, help="checkout with local public band and visual group docs"
    )
    args = parser.parse_args(argv)
    try:
        _wizard(args.root or _root(), pause_on_finish=pause_on_finish)
    except (EOFError, KeyboardInterrupt):
        return 130
    except (OSError, KeyError, ValueError) as error:
        print(f"cvm commission: {error}", file=sys.stderr)
        return 2
    return 0
