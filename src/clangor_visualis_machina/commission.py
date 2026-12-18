"""Interactive album commission wizard with themed UI and plain-language guidance.

`cvm commission` and the `N` shortcut (or `Commission` button) in the library walk a
listener through commissioning a Spec v2 album without assuming terminal familiarity:

- On an interactive TTY, `run_commission` renders a fixed-grid, theme-aware wizard
  using the same CVM letter badge header, theme ornaments and borders, high-
  contrast palette roles, mouse selection, and clickable bottom action bar as the
  album library. Every question explains technical terms (such as "seed", "musical
  direction", "visual direction", "release format", and "model ID") in everyday
  language with concrete examples.
- When standard input or output is not a TTY (for example, piped input), `main`
  falls back to the line-oriented prompt reader while keeping the explanatory copy.
"""

from __future__ import annotations

import argparse
import base64
import difflib
import os
import re
import select
import shutil
import signal
import subprocess
import sys
import tomllib
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field, replace
from datetime import date
from importlib.metadata import PackageNotFoundError, distribution
from pathlib import Path

from clangor_visualis_machina import releases
from clangor_visualis_machina.library import (
    _TTY,
    _WHEEL_DOWN,
    _WHEEL_UP,
    _atomic_write,
    _Button,
    _framed_rows,
    _ornamented,
    _stamp_cvm_badge,
    _window_start,
)
from clangor_visualis_machina.paint import (
    Cell,
    _put,
    _single_column,
    _text_row,
    render_ansi,
)
from clangor_visualis_machina.palette import Palette, PaletteError
from clangor_visualis_machina.registry import _MODEL, DIRECTION_LIMIT
from clangor_visualis_machina.releases import load_catalog
from clangor_visualis_machina.themes import describe, find_theme, next_theme, theme_cycle
from clangor_visualis_machina.tty import (
    KeyDecoder,
    MouseEvent,
    _on_sigterm,
    _PlayerTerminatedError,
    _size,
    _terminal_frame,
)
from clangor_visualis_machina.viz.encode import SYNC_BEGIN, SYNC_END

_HARNESSES = ("Claude Code", "Codex CLI", "Gemini CLI", "Antigravity", "Other single-model harness")
_SCOPES = ("EP", "LP", "2LP", "test")
_DATA = "share/clangor-visualis-machina"
_PAGE_STEP = 5
_PATH_LIMIT = 160

_STEP_NAMES: tuple[tuple[str, str], ...] = (
    ("Band", "Band"),
    ("Visuals", "Visuals"),
    ("Length", "Length"),
    ("AI", "AI App"),
    ("Music", "Music"),
    ("Art", "Art"),
    ("Ready", "Ready"),
)

_STEP_INDEX: dict[str, int] = {
    "band": 0,
    "band_seed": 0,
    "group": 1,
    "group_seed": 1,
    "scope": 2,
    "harness": 3,
    "model": 3,
    "custom_model": 3,
    "direction": 4,
    "reviews": 4,
    "review_input": 4,
    "visual_direction": 5,
    "visual_reviews": 5,
    "visual_review_input": 5,
    "summary": 6,
    "save": 6,
    "preview": 6,
    "done": 6,
}

_TEXT_STEPS = frozenset(
    {
        "band_seed",
        "group_seed",
        "custom_model",
        "direction",
        "review_input",
        "visual_direction",
        "visual_review_input",
        "save",
    }
)


@dataclass(frozen=True, slots=True)
class Choice:
    """A searchable option with machine value, display label, and plain-language card.

    Attributes:
        value: Machine identifier stored on the commission (for example ``B-01`` or ``LP``).
        label: Primary row text shown in menus.
        summary: Short right-hand or secondary note shown alongside `label`.
        detail_title: Heading for the explanation panel when this option is highlighted.
        detail_meta: Short factual lines (instruments, track counts, durations).
        detail_body: Plain-English paragraph explaining what choosing this option means.
        search_text: Extra keywords matched by `_rank` during `/` search.
    """

    value: str
    label: str
    summary: str = ""
    detail_title: str = ""
    detail_meta: tuple[str, ...] = ()
    detail_body: str = ""
    search_text: str = ""


@dataclass(frozen=True, slots=True)
class Commission:
    """Visible inputs that fill the stock school prompt."""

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


# Click target: (1-based terminal row, 0-based start col, 0-based end col, (kind, value)).
_Hit = tuple[int, int, int, tuple[str, object]]


def _root() -> Path:
    """Locate the checkout or installed share folder holding `prompts/school.md`."""
    # The portable build (packaging/pyinstaller/cvm.spec) bundles the share folder in the app.
    bundle = getattr(sys, "_MEIPASS", None)
    if getattr(sys, "frozen", False) and bundle:
        candidate = Path(bundle) / _DATA
        if (candidate / "prompts" / "school.md").is_file():
            return candidate
    candidate = Path(__file__).resolve().parents[2]
    if (candidate / "prompts" / "school.md").is_file():
        return candidate
    try:
        package = distribution("clangor-visualis-machina")
        for file in package.files or ():
            if file.as_posix().endswith(f"{_DATA}/prompts/school.md"):
                return Path(package.locate_file(file)).resolve().parents[1]
    except PackageNotFoundError:
        pass
    raise ValueError("the stock commission prompt is missing from this installation")


def _extract_section(markdown: str, heading: str) -> str:
    """Extract cleaned prose under a `## Heading` section, dropping HTML comments."""
    cleaned = re.sub(r"<!--.*?-->", "", markdown, flags=re.S)
    pattern = rf"^##\s+{re.escape(heading)}\s*$\n(.*?)(?=^##\s+|\Z)"
    match = re.search(pattern, cleaned, flags=re.M | re.S)
    if not match:
        return ""
    return " ".join(match[1].strip().split())


def _documents(root: Path, folder: str, key: str) -> dict[str, tuple[dict, list[dict], str]]:
    """Load public band or visual-group cards, member tables, and raw Markdown text."""
    documents: dict[str, tuple[dict, list[dict], str]] = {}
    for path in sorted((root / folder).glob("*.md")):
        if path.name == "README.md":
            continue
        text = path.read_text(encoding="utf-8")
        match = re.search(r"^\x60\x60\x60toml\n(.*?)^\x60\x60\x60$", text, re.M | re.S)
        if match:
            parsed = tomllib.loads(match[1])
            card = parsed[key]
            members = list(parsed.get("members", ()))
            documents[card["id"]] = (card, members, text)
    return documents


def _memory(root: Path, *idents: str) -> str:
    """Join what earlier albums recorded about these bands or groups; new ones have none."""
    pages = [path for ident in idents for path in sorted((root / "memory").glob(f"{ident}-*.md"))]
    return "\n".join(page.read_text(encoding="utf-8") for page in pages)


def _rank(query: str, options: list[Choice]) -> list[Choice]:
    """Filter and rank `options` by substring words first, then fuzzy word similarity."""
    words = query.lower().split()
    if not words:
        return options

    def haystack(choice: Choice) -> str:
        return f"{choice.label} {choice.summary} {choice.search_text}".strip().lower()

    exact = [choice for choice in options if all(word in haystack(choice) for word in words)]
    if exact:
        return exact
    scored = [
        (
            max(
                (
                    difflib.SequenceMatcher(None, query.lower(), part).ratio()
                    for part in haystack(choice).split()
                ),
                default=0.0,
            ),
            choice,
        )
        for choice in options
    ]
    return [choice for score, choice in sorted(scored, key=lambda item: -item[0]) if score >= 0.55]


def _next_id(prefix: str, used: list[str]) -> str:
    """Reserve the next two-digit `B-NN`, `V-NN`, or `A-NN` identifier."""
    number = 1 + max((int(item.split("-")[1]) for item in used), default=0)
    return f"{prefix}-{number:02d}"


@dataclass(slots=True)
class CommissionCatalog:
    """Loaded bands, visual groups, release history, and rich menu choices."""

    root: Path
    bands: dict[str, tuple[dict, list[dict], str]]
    groups: dict[str, tuple[dict, list[dict], str]]
    releases_by_band: dict[str, list[Choice]]
    releases_by_group: dict[str, list[Choice]]
    next_band_id: str
    next_group_id: str
    band_options: tuple[Choice, ...]
    scope_options: tuple[Choice, ...]
    harness_options: tuple[Choice, ...]
    model_options: tuple[Choice, ...]

    def next_album(self, band_id: str) -> str:
        """Return the next unused `A-NN` album ID for `band_id` across catalog and disk."""
        band_doc = self.bands.get(band_id, ({}, [], ""))[2]
        used = re.findall(r"^\|\s*(A-\d{2,3})\s*\|", band_doc, re.M)
        for directory in (self.root / "albums").glob(f"{band_id}-*/A-*"):
            match = re.match(r"^(A-\d{2,3})-", directory.name)
            if directory.is_dir() and match:
                used.append(match[1])
        return _next_id(
            "A", [*used, *(work.value for work in self.releases_by_band.get(band_id, []))]
        )

    def house_group_for(self, band_id: str) -> str:
        """Return the usual visual group ID for `band_id`, or `NEW` for new/unpaired bands."""
        if band_id not in self.bands:
            return "NEW"
        group_id = self.bands[band_id][0].get("house_visual_group", "NEW")
        return group_id if group_id in self.groups else "NEW"

    def group_options_for(self, band_id: str) -> tuple[Choice, ...]:
        """Build visual-group options, marking the chosen band's usual team clearly."""
        house_id = self.house_group_for(band_id)
        band_name = self.bands[band_id][0]["name"] if band_id in self.bands else ""
        items: list[Choice] = []
        for group_id, (card, members, doc) in self.groups.items():
            paired_band_id = card.get("house_band", "")
            paired_band = (
                self.bands[paired_band_id][0]["name"]
                if paired_band_id in self.bands
                else paired_band_id
            )
            is_house = group_id == house_id and bool(band_name)
            summary = (
                f"Usual team for {band_name}"
                if is_house
                else (f"Paired with {paired_band}" if paired_band else f"{len(members)} artists")
            )
            artists = ", ".join(
                f"{m['name']} ({m.get('medium', m.get('responsibility', 'visuals'))})"
                for m in members
                if m.get("name")
            )
            past = ", ".join(work.label for work in self.releases_by_group.get(group_id, []))
            meta: list[str] = []
            if is_house:
                meta.append(f"Recommended match: {band_name}'s usual visual art team")
            elif paired_band:
                meta.append(f"Usual band pairing: {paired_band} (can also draw for any band)")
            if artists:
                meta.append(f"Visual artists: {artists}")
            if past:
                meta.append(f"Earlier visual albums: {past}")
            description = _extract_section(doc, "Description") or (
                "Designs animated mosaic scenes that move with each track's instruments."
            )
            items.append(
                Choice(
                    group_id,
                    f"{group_id} · {card['name']}",
                    summary=summary,
                    detail_title=f"{card['name']} ({group_id})",
                    detail_meta=tuple(meta),
                    detail_body=description,
                    search_text=f"{group_id} {card['name']} {paired_band} {artists}",
                )
            )
        items.append(
            Choice(
                "NEW",
                f"+ Invent a new visual team ({self.next_group_id})",
                summary="Write a short visual idea",
                detail_title=f"Invent a New Visual Team ({self.next_group_id})",
                detail_meta=(
                    "Team size: 2 or 3 fictional visual artists",
                    "What you write next: A 1-2 sentence starting spark (called a 'seed')",
                ),
                detail_body=(
                    "Every track in this player has an animated mosaic picture that responds to "
                    "the music. Pick this option to invent a brand-new visual art team: on the "
                    "next screen, describe colors, textures, shapes, or scenery in plain words, "
                    "and the AI will create the visual artists and their style."
                ),
                search_text="new visual group team invent create custom",
            )
        )
        return tuple(items)

    def band_display(self, band: str, seed: str = "") -> str:
        """Format a human-friendly band summary line."""
        if band in self.bands:
            return f"{self.bands[band][0]['name']} ({band})"
        if seed:
            return f'New band ({band.removeprefix("NEW ").strip()}) — "{seed}"'
        return f"New band ({band.removeprefix('NEW ').strip()}) — AI's surprise concept"

    def group_display(self, group: str, seed: str = "") -> str:
        """Format a human-friendly visual-team summary line."""
        if group in self.groups:
            return f"{self.groups[group][0]['name']} ({group})"
        if seed:
            return f'New visual team ({group.removeprefix("NEW ").strip()}) — "{seed}"'
        return f"New visual team ({group.removeprefix('NEW ').strip()}) — AI's surprise concept"


def load_commission_catalog(root: Path) -> CommissionCatalog:
    """Load public bands, visual groups, release history, and beginner-friendly choices."""
    bands = _documents(root, "bands", "band")
    groups = _documents(root, "visual-groups", "visual_group")
    releases_by_band: dict[str, list[Choice]] = {}
    releases_by_group: dict[str, list[Choice]] = {}
    for release in load_catalog().values():
        record = release.record
        ident = record["album_id"]
        releases_by_band.setdefault(record["band_id"], []).append(
            Choice(
                ident,
                release.album.title,
                summary=ident,
                detail_title=f"{ident} · {release.album.title}",
                detail_meta=(f"Band: {release.album.band}",),
                detail_body=release.album.description
                or "Select this album to leave a short note on what to keep or change.",
            )
        )
        releases_by_group.setdefault(record["visual_group_id"], []).append(
            Choice(
                ident,
                f"{release.album.title} · {release.album.band}",
                summary=ident,
                detail_title=f"{ident} · {release.album.title}",
                detail_meta=(f"Music by: {release.album.band}",),
                detail_body=release.album.description
                or "Select this album to leave a short note on its animated visuals.",
            )
        )

    next_band_id = _next_id("B", [*bands, *releases_by_band])
    next_group_id = _next_id("V", [*groups, *releases_by_group])

    band_choices: list[Choice] = []
    for band_id, (card, members, doc) in bands.items():
        genres = list(card.get("genres", ()))
        past_works = releases_by_band.get(band_id, [])
        count = len(past_works)
        album_word = "1 album" if count == 1 else f"{count} albums"
        roster = ", ".join(
            f"{m['name']} ({', '.join(m.get('instruments', ()))})" for m in members if m.get("name")
        )
        meta: list[str] = []
        if genres:
            meta.append(f"Genres: {', '.join(genres)}")
        if roster:
            meta.append(f"Musicians: {roster}")
        if past_works:
            meta.append(f"Albums ({count}): {', '.join(work.label for work in past_works)}")
        else:
            meta.append("Albums: Debut recording")
        description = _extract_section(doc, "Description") or (
            "Instrumental ensemble in the ClangorVisualisMachina catalog."
        )
        band_choices.append(
            Choice(
                band_id,
                f"{band_id} · {card['name']}",
                summary=f"{', '.join(genres[:2])} · {album_word}" if genres else album_word,
                detail_title=f"{card['name']} ({band_id})",
                detail_meta=tuple(meta),
                detail_body=description,
                search_text=f"{band_id} {card['name']} {' '.join(genres)} {roster}",
            )
        )
    band_choices.append(
        Choice(
            "NEW",
            f"+ Invent a new band ({next_band_id})",
            summary="Write a short starting idea",
            detail_title=f"Invent a New Band ({next_band_id})",
            detail_meta=(
                "Format: Instrumental ensemble (2 or more musicians, no vocals)",
                "What you write next: A 1-2 sentence starting spark (called a 'seed')",
            ),
            detail_body=(
                "Choose this to dream up a brand-new band. On the next screen, you'll describe "
                "the instruments, styles, or mood you want in everyday words, and the AI will "
                "invent the musicians, their personalities, and how they play together."
            ),
            search_text="new band invent create custom",
        )
    )

    scope_options = (
        Choice(
            "EP",
            "EP · Short record",
            summary="2-5 tracks · 20-30 min",
            detail_title="EP · Short Record (20 to 30 minutes)",
            detail_meta=(
                "Tracks: 2 to 5 instrumental movements",
                "Sides: 2 vinyl sides (up to 22 minutes per side)",
            ),
            detail_body=(
                "A compact, focused release — great when you want one tight mood or a shorter "
                "listening session without committing to a full-length album."
            ),
            search_text="ep short record extended play",
        ),
        Choice(
            "LP",
            "LP · Full album (recommended)",
            summary="2-10 tracks · 30-44 min",
            detail_title="LP · Standard Full-Length Album (Recommended)",
            detail_meta=(
                "Tracks: 2 to 10 instrumental movements",
                "Sides: Sides A and B (30 to 44 minutes total, up to 22 minutes per side)",
            ),
            detail_body=(
                "The classic single-record album length and the default choice. Gives the band "
                "plenty of room for contrasting tempos, solos, and a full arc from opener to close."
            ),
            search_text="lp full album standard recommended",
        ),
        Choice(
            "2LP",
            "2LP · Double album",
            summary="4-20 tracks · 44-88 min",
            detail_title="2LP · Double Album (44 to 88 minutes)",
            detail_meta=(
                "Tracks: 4 to 20 instrumental movements",
                "Sides: Four vinyl sides A through D (up to 22 minutes per side)",
            ),
            detail_body=(
                "An expansive two-record journey with four sides. Best for wide-ranging concepts "
                "or large ensembles that need lots of room to stretch out."
            ),
            search_text="2lp double album long",
        ),
        Choice(
            "test",
            "Local test · 1-track practice run",
            summary="1 track · test folder only",
            detail_title="Local Test · Quick 1-Track Practice Run",
            detail_meta=(
                "Tracks: 1 test track of any length",
                "Where it saves: docs/spec/worked-test/ (never touches public albums)",
            ),
            detail_body=(
                "A quick, low-stakes trial run to see how commissioning works before making a "
                "full record. Everything stays in a private practice folder."
            ),
            search_text="local test practice trial single",
        ),
    )

    harness_options = (
        Choice(
            "Claude Code",
            "Claude Code",
            summary="Anthropic coding agent",
            detail_title="Claude Code",
            detail_meta=(
                "Type: AI coding assistant that can build and render the album locally",
                "Tip: Run directly on one Claude model rather than a model-switching router",
            ),
            detail_body=(
                "Open Claude Code in this project folder, paste your finished commission prompt, "
                "and press Enter. It will compose the music, paint the visuals, render the audio, "
                "and ask whether you want a local preview."
            ),
        ),
        Choice(
            "Codex CLI",
            "Codex CLI",
            summary="OpenAI coding agent",
            detail_title="Codex CLI",
            detail_meta=(
                "Type: AI coding assistant that can build and render the album locally",
                "Tip: Run directly on one OpenAI / Codex model",
            ),
            detail_body=(
                "Open Codex CLI in this project folder, paste your finished commission prompt, "
                "and press Enter so it can compose, render, and verify the album."
            ),
        ),
        Choice(
            "Gemini CLI",
            "Gemini CLI",
            summary="Google coding agent",
            detail_title="Gemini CLI",
            detail_meta=(
                "Type: AI coding assistant that can build and render the album locally",
                "Tip: Run directly on one Gemini model",
            ),
            detail_body=(
                "Open Gemini CLI in this project folder, paste your finished commission prompt, "
                "and press Enter so it can compose, render, and verify the album."
            ),
        ),
        Choice(
            "Antigravity",
            "Antigravity",
            summary="Google DeepMind coding assistant",
            detail_title="Antigravity",
            detail_meta=(
                "Type: AI coding assistant with workspace access",
                "Tip: Paste into a single-model workspace conversation",
            ),
            detail_body=(
                "Paste your finished commission prompt straight into Antigravity in this "
                "project workspace. It will write the docs, render and audit the album, and "
                "offer a local preview."
            ),
        ),
        Choice(
            "Other single-model harness",
            "Other AI chat or coding app",
            summary="Any single-model tool",
            detail_title="Other Single-Model AI App",
            detail_meta=(
                "Important: Avoid automatic model routers (such as OMP or T3)",
                "Works in: Web chat apps or other coding assistants",
            ),
            detail_body=(
                "Use any AI app that sticks to one model for the whole session. Tools connected "
                "to this folder will render the audio; web-only chats will give you the finished "
                "files and the exact commands to render them."
            ),
            search_text="other single-model harness chat web",
        ),
    )

    model_options = (
        Choice(
            "Agent identifies model",
            "Let your AI identify its model",
            summary="Recommended",
            detail_title="Automatic Model Credit (Recommended)",
            detail_meta=("How it works: Your AI assistant writes in its own exact model name",),
            detail_body=(
                "Not sure which model version your AI app uses? Pick this default! Every track "
                "credits the AI model in its liner notes (like musicians on an album sleeve), "
                "and this tells the AI to report its own model ID."
            ),
            search_text="agent identifies model automatic auto default fill",
        ),
        Choice(
            "openai-codex/gpt-6.1-sol",
            "GPT-6.1 Sol",
            summary="openai-codex/gpt-6.1-sol",
            detail_title="GPT-6.1 Sol",
            detail_meta=("Liner-notes credit: openai-codex/gpt-6.1-sol",),
            detail_body=(
                "Credits OpenAI Codex GPT-6.1 Sol on each track's composition and performance."
            ),
            search_text="openai-codex/gpt-6.1-sol gpt 6.1 sol codex",
        ),
        Choice(
            "openai/gpt-5",
            "GPT-5",
            summary="openai/gpt-5",
            detail_title="GPT-5",
            detail_meta=("Liner-notes credit: openai/gpt-5",),
            detail_body="Credits OpenAI GPT-5 on each track's composition and performance.",
            search_text="openai/gpt-5 gpt 5",
        ),
        Choice(
            "anthropic/claude-opus-5-5",
            "Claude Opus 5.5",
            summary="anthropic/claude-opus-5-5",
            detail_title="Claude Opus 5.5",
            detail_meta=("Liner-notes credit: anthropic/claude-opus-5-5",),
            detail_body=(
                "Credits Anthropic Claude Opus 5.5 on each track's composition and performance."
            ),
            search_text="anthropic/claude-opus-5-5 claude opus",
        ),
        Choice(
            "google/gemini-2.5-pro",
            "Gemini 2.5 Pro",
            summary="google/gemini-2.5-pro",
            detail_title="Gemini 2.5 Pro",
            detail_meta=("Liner-notes credit: google/gemini-2.5-pro",),
            detail_body=(
                "Credits Google Gemini 2.5 Pro on each track's composition and performance."
            ),
            search_text="google/gemini-2.5-pro gemini pro",
        ),
        Choice(
            "CUSTOM",
            "+ Enter a different model ID…",
            summary="provider/model",
            detail_title="Enter a Custom Model ID",
            detail_meta=(
                "Format: provider/model-name",
                "Examples: anthropic/claude-sonnet-4-5, openai/o3",
            ),
            detail_body=(
                "Choose this only if you know the exact provider/model identifier of another "
                "AI model that is not listed above."
            ),
            search_text="custom other provider model id",
        ),
    )

    return CommissionCatalog(
        root=root,
        bands=bands,
        groups=groups,
        releases_by_band=releases_by_band,
        releases_by_group=releases_by_group,
        next_band_id=next_band_id,
        next_group_id=next_group_id,
        band_options=tuple(band_choices),
        scope_options=scope_options,
        harness_options=harness_options,
        model_options=model_options,
    )


def build_prompt(
    template: str,
    request: Commission,
    band_doc: str = "",
    group_doc: str = "",
    memory: str = "",
) -> str:
    """Fill labeled input lines and attach the two public docs and the members' memory."""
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
    for heading, doc in (
        ("Band doc (paste", band_doc),
        ("Visual group doc (paste", group_doc),
        ("School memory (paste", memory),
    ):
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
    """Copy `prompt` with a system clipboard helper, or fall back to OSC-52."""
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


# ---------------------------------------------------------------------------
# Interactive fixed-grid TUI state, composer, and key/mouse controller
# ---------------------------------------------------------------------------


@dataclass(slots=True)
class _TextPromptSpec:
    """Plain-language copy, character limit, and concrete examples for a text field."""

    title: str
    intro: str
    placeholder: str
    optional_skip_label: str
    card_title: str
    card_intro: str
    examples: tuple[str, ...]
    limit: int = DIRECTION_LIMIT


_TEXT_SPECS: dict[str, _TextPromptSpec] = {
    "band_seed": _TextPromptSpec(
        title='Describe your new band ("seed")',
        intro=(
            'A "seed" is a 1-2 sentence starting spark: describe the instruments, styles, '
            "or mood you want (instrumental only — no vocals)."
        ),
        placeholder=(
            "Type a short band idea, or press Enter while blank to let the AI surprise you…"
        ),
        optional_skip_label="Surprise me",
        card_title="WHAT IS A BAND SEED?",
        card_intro=(
            "You don't need to invent musician names or music theory — the AI creates the "
            "band members, their personalities, and their sound from your idea."
        ),
        examples=(
            (
                '"A late-night trio with bass clarinet, vibraphone, and upright bass playing '
                'slow desert jazz."'
            ),
            (
                '"Upbeat street brass and percussion mixing Balkan odd rhythms with deep dub '
                'basslines."'
            ),
            '"Acoustic harp, cello, and warm synth pads inspired by foggy Pacific coastlines."',
        ),
    ),
    "group_seed": _TextPromptSpec(
        title='Describe your new visual team ("seed")',
        intro=(
            'A visual "seed" is a 1-2 sentence spark for the artists who animate each track: '
            "describe colors, shapes, textures, or scenery."
        ),
        placeholder=(
            "Type a short visual idea, or press Enter while blank to let the AI surprise you…"
        ),
        optional_skip_label="Surprise me",
        card_title="WHAT IS A VISUAL SEED?",
        card_intro=(
            "Every movement plays with an animated mosaic scene that moves with the instruments. "
            "Your seed shapes the visual team's signature style and medium."
        ),
        examples=(
            (
                '"Glowing tidepool creatures, ink ripples, and paper-cut coral over deep indigo '
                'water."'
            ),
            (
                '"Warm brass clockwork, swinging pendulums, and sunbeams drifting through '
                'stained glass."'
            ),
            (
                '"Hand-drawn botanical maps, floating spores, and soft lantern light along a '
                'forest trail."'
            ),
        ),
    ),
    "custom_model": _TextPromptSpec(
        title="Enter a custom AI model ID",
        intro=(
            "Write the model ID as provider/model-name for the album credits. "
            "Not sure? Press Esc and pick automatic detection."
        ),
        placeholder="provider/model-name  (for example: anthropic/claude-sonnet-4-5)",
        optional_skip_label="",
        card_title="HOW MODEL CREDITS WORK",
        card_intro=(
            "Just like a vinyl record lists who played piano or bass, each commissioned track "
            "records which AI model composed and performed it."
        ),
        examples=(
            "anthropic/claude-opus-5-5",
            "openai/gpt-5",
            "google/gemini-2.5-pro",
        ),
        limit=_PATH_LIMIT,
    ),
    "direction": _TextPromptSpec(
        title="Musical direction (optional)",
        intro=(
            "Your wish list for the band, like a producer setting the mood before recording. "
            "Use everyday words — or leave blank so the band decides!"
        ),
        placeholder=(
            "Optional — leave blank and press Enter to give the band full creative freedom…"
        ),
        optional_skip_label="Skip (band decides)",
        card_title="IDEAS FOR MUSICAL DIRECTION",
        card_intro=(
            "Mention a feeling, energy, tempo, story, or which instruments should step forward. "
            "No music-theory terms needed. The band may ask to change an idea that doesn't fit."
        ),
        examples=(
            '"Warm late-night groove you can nod your head to, with room for the bass to sing."',
            (
                '"Playful and danceable even when the rhythms get weird — faster tracks in the '
                'middle."'
            ),
            '"Rainy midnight train ride: start spare and hushed, build to a storm, end at dawn."',
        ),
    ),
    "review_input": _TextPromptSpec(
        title="Note on earlier album (optional)",
        intro=(
            "Tell the band what you loved on this album or what to change on the new record. "
            "Leave blank to clear this note."
        ),
        placeholder="Type a short note on this album, or leave blank and press Enter to clear…",
        optional_skip_label="Leave blank",
        card_title="EXAMPLE ALBUM FEEDBACK",
        card_intro="Short listener impressions help the band evolve from one album to the next.",
        examples=(
            '"Loved the spacious marimba intros — bring more tonal variety and punchier drums."',
            '"Keep the tender piano interplay, but vary the tempos more from track to track."',
        ),
    ),
    "visual_direction": _TextPromptSpec(
        title="Visual direction (optional)",
        intro=(
            "Tell the visual artists how the animated scenes should look and feel while the "
            "music plays, or leave blank so they decide!"
        ),
        placeholder="Optional — leave blank and press Enter so the visual team designs the look…",
        optional_skip_label="Skip (artists decide)",
        card_title="IDEAS FOR VISUAL DIRECTION",
        card_intro=(
            "Suggest colors, lighting, shapes, scenery, or how calm or lively the motion should "
            "feel. Scenes never strobe to the beat. The artists may ask to change an idea."
        ),
        examples=(
            '"Deep ocean teals and warm amber lantern light, with currents that widen on solos."',
            '"Bright microscope colors — tiny glowing organisms drifting across dark velvet."',
            '"Worn parchment paper, ink lines, and gold leaf like an illuminated manuscript."',
        ),
    ),
    "visual_review_input": _TextPromptSpec(
        title="Note on earlier visuals (optional)",
        intro=(
            "Share what you enjoyed or want changed from these earlier visuals. "
            "Leave blank to clear this note."
        ),
        placeholder="Type a short note on these visuals, or leave blank and press Enter to clear…",
        optional_skip_label="Leave blank",
        card_title="EXAMPLE VISUAL FEEDBACK",
        card_intro="You can mention color contrast, sense of depth, or favorite visual motifs.",
        examples=(
            '"Loved the warm brass gears — add deeper background layers and brighter highlights."',
            '"Keep the flowing ribbon traces, with calmer motion during quiet passages."',
        ),
    ),
    "save": _TextPromptSpec(
        title="Save commission prompt to a file",
        intro=(
            "Press Enter to save with the suggested filename below, or edit the path first. "
            "Existing files are never overwritten."
        ),
        placeholder="commission.md",
        optional_skip_label="",
        card_title="WHAT TO DO AFTER SAVING",
        card_intro=(
            "Open the saved .md file in any text editor, select all of its text, copy it, "
            "and paste it into your AI assistant's message box."
        ),
        examples=(
            "Press Enter right away to save in your current folder.",
            "Or type a path such as ~/Desktop/my-album-commission.md",
        ),
        limit=_PATH_LIMIT,
    ),
}


@dataclass(slots=True)
class CommissionState:
    """Complete UI and draft state for the interactive commission wizard."""

    catalog: CommissionCatalog
    template: str
    step: str = "band"
    band: str = ""
    band_seed: str = ""
    visual_group: str = ""
    group_seed: str = ""
    album: str = ""
    scope: str = "LP"
    harness: str = "Claude Code"
    model: str = ""
    direction: str = ""
    visual_direction: str = ""
    review_map: dict[str, str] = field(default_factory=dict)
    visual_review_map: dict[str, str] = field(default_factory=dict)
    focus: int = 0
    filter_active: bool = False
    filter_query: str = ""
    text_draft: str = ""
    cursor: int = 0
    active_review_id: str = ""
    active_review_title: str = ""
    editing_from_summary: bool = False
    reached_summary: bool = False
    preview_scroll: int = 0
    done_headline: str = ""
    done_detail: str = ""
    saved_path: str = ""
    pause_on_finish: bool = False
    show_help: bool = False
    help_scroll: int = 0
    note: str = ""


def new_commission_state(root: Path, *, pause_on_finish: bool = False) -> CommissionState:
    """Create a fresh interactive `CommissionState` loaded from `root`."""
    catalog = load_commission_catalog(root)
    template = (root / "prompts" / "school.md").read_text(encoding="utf-8")
    first_band = catalog.band_options[0].value
    band = f"NEW {catalog.next_band_id}" if first_band == "NEW" else first_band
    house = catalog.house_group_for(band)
    visual_group = f"NEW {catalog.next_group_id}" if house == "NEW" else house
    return CommissionState(
        catalog=catalog,
        template=template,
        band=band,
        visual_group=visual_group,
        album=catalog.next_album(band),
        pause_on_finish=pause_on_finish,
    )


def _format_reviews(works: Sequence[Choice], notes: dict[str, str]) -> str:
    """Join per-album notes in catalog order using Spec v2 `ID: note | ID: note` syntax."""
    ordered_ids = [work.value for work in works if notes.get(work.value)]
    extra_ids = [key for key in notes if notes[key] and key not in ordered_ids]
    return " | ".join(
        f"{ident}: {notes[ident].replace('|', '¦')}" for ident in [*ordered_ids, *extra_ids]
    )


def _qualifying_visual_works(state: CommissionState) -> list[Choice]:
    """Return past visual-group works older than `state.album`."""
    if state.visual_group not in state.catalog.groups:
        return []
    return [
        work
        for work in state.catalog.releases_by_group.get(state.visual_group, [])
        if work.value < state.album
    ]


def _band_works(state: CommissionState) -> list[Choice]:
    """Return past recordings by `state.band`."""
    if state.band not in state.catalog.bands:
        return []
    return list(state.catalog.releases_by_band.get(state.band, []))


def to_commission(state: CommissionState) -> Commission:
    """Snapshot `state` into an immutable `Commission` ready for `build_prompt`."""
    return Commission(
        band=state.band,
        visual_group=state.visual_group,
        album=state.album,
        scope=state.scope,
        harness=state.harness,
        model=state.model,
        band_seed=state.band_seed if state.band.startswith("NEW ") else "",
        group_seed=state.group_seed if state.visual_group.startswith("NEW ") else "",
        direction=state.direction,
        visual_direction=state.visual_direction,
        reviews=_format_reviews(_band_works(state), state.review_map),
        visual_reviews=_format_reviews(_qualifying_visual_works(state), state.visual_review_map),
    )


def rendered_prompt(state: CommissionState) -> str:
    """Render the complete ready-to-paste Spec v2 prompt for `state`."""
    band_doc = state.catalog.bands.get(state.band, ({}, [], ""))[2]
    group_doc = state.catalog.groups.get(state.visual_group, ({}, [], ""))[2]
    memory = _memory(state.catalog.root, state.band, state.visual_group)
    return build_prompt(state.template, to_commission(state), band_doc, group_doc, memory)


def _suggested_filename(state: CommissionState, directory: Path | None = None) -> str:
    """Suggest a non-colliding `.md` filename so beginners can save with one Enter."""
    folder = Path.cwd() if directory is None else directory
    if state.band in state.catalog.bands:
        slug = state.catalog.bands[state.band][0].get("slug", state.band.lower())
    else:
        slug = f"new-band-{state.band.removeprefix('NEW ').strip().lower()}"
    stem = f"commission-{slug}-{state.album.lower()}"
    candidate = f"{stem}.md"
    counter = 2
    while (folder / candidate).exists():
        candidate = f"{stem}-{counter}.md"
        counter += 1
    return candidate


def _open_text_step(state: CommissionState, step: str, initial: str) -> None:
    """Enter `step` with `initial` loaded into the single-line cursor buffer."""
    state.step = step
    state.filter_active = False
    state.filter_query = ""
    state.text_draft = initial
    state.cursor = len(initial)


def _open_choice_step(state: CommissionState, step: str, preferred_value: str = "") -> None:
    """Enter a list-selection `step` and focus `preferred_value` when present."""
    state.step = step
    state.filter_active = False
    state.filter_query = ""
    options = _visible_choices(state)
    state.focus = next(
        (idx for idx, choice in enumerate(options) if choice.value == preferred_value),
        0,
    )


def _summary_choices(state: CommissionState) -> list[Choice]:
    """Build the interactive action + editable-answer rows on the Summary screen."""
    work = to_commission(state)
    scope_label = next(
        (c.label for c in state.catalog.scope_options if c.value == state.scope),
        state.scope,
    )
    model_label = state.model or "Filled in automatically by your AI"
    how_to_paste = (
        f"1. Press Enter here to copy your commission prompt.\n"
        f"2. Open {state.harness} and click its message box.\n"
        f"3. Paste (Ctrl+V, Ctrl+Shift+V, or Cmd+V on Mac) and press Enter to send."
    )
    rows = [
        Choice(
            "action:copy",
            "Copy commission prompt to clipboard",
            summary="Recommended · press Enter",
            detail_title="READY TO SEND · HOW IT WORKS",
            detail_meta=(
                f"Album ID reserved: {state.album} ({scope_label})",
                f"Target AI app: {state.harness}",
            ),
            detail_body=how_to_paste,
        ),
        Choice(
            "action:save",
            "Save prompt to a file…",
            summary="Creates a .md file",
            detail_title="SAVE PROMPT AS A FILE",
            detail_meta=(f"Suggested filename: {_suggested_filename(state)}",),
            detail_body=(
                "Saves the complete prompt as a Markdown file on your computer so you can "
                "open it, keep it for later, or attach/paste it into any AI assistant."
            ),
        ),
        Choice(
            "action:preview",
            "Preview full prompt on screen",
            summary="Read before sending",
            detail_title="PREVIEW GENERATED PROMPT",
            detail_meta=("Scroll with ↑/↓, PgUp/PgDn, or the mouse wheel",),
            detail_body=(
                "Inspect the exact instructions, band and visual team dossiers, what their "
                "members remember from earlier albums, and the templates your AI will receive."
            ),
        ),
    ]
    if not state.pause_on_finish:
        rows.append(
            Choice(
                "action:print",
                "Print prompt to terminal and close",
                summary="Raw text output",
                detail_title="PRINT TO TERMINAL",
                detail_meta=("Writes the full prompt to standard output on exit",),
                detail_body=(
                    "Closes this window and prints the raw prompt text directly into your "
                    "terminal scrollback."
                ),
            )
        )
    rows.extend(
        [
            Choice(
                "edit:band",
                f"Band · {state.catalog.band_display(state.band, state.band_seed)}",
                summary="Enter to change",
                detail_title="CHANGE BAND OR BAND SEED",
                detail_meta=(f"Current album slot: {state.album}",),
                detail_body=(
                    f"Currently set to {state.catalog.band_display(state.band, state.band_seed)}. "
                    "Press Enter (or click again) to pick a different band or edit its seed."
                ),
            ),
            Choice(
                "edit:group",
                (
                    "Visual team · "
                    f"{state.catalog.group_display(state.visual_group, state.group_seed)}"
                ),
                summary="Enter to change",
                detail_title="CHANGE VISUAL ART TEAM",
                detail_meta=("Designs the animated mosaic scenes for every track",),
                detail_body=(
                    "Currently set to "
                    f"{state.catalog.group_display(state.visual_group, state.group_seed)}. "
                    "Press Enter (or click again) to switch visual artists or edit their seed."
                ),
            ),
            Choice(
                "edit:scope",
                f"Record length · {scope_label}",
                summary="Enter to change",
                detail_title="CHANGE RECORD LENGTH",
                detail_meta=("Options: EP, LP (standard album), 2LP, or 1-track Local test",),
                detail_body="Press Enter (or click again) to pick a different record length.",
            ),
            Choice(
                "edit:harness",
                f"AI assistant · {state.harness}",
                summary="Enter to change",
                detail_title="CHANGE TARGET AI APP",
                detail_meta=("Options: Claude Code, Codex CLI, Gemini CLI, Antigravity, Other",),
                detail_body="Press Enter (or click again) to change which AI app you plan to use.",
            ),
            Choice(
                "edit:model",
                f"AI model · {model_label}",
                summary="Enter to change",
                detail_title="CHANGE AI MODEL CREDIT",
                detail_meta=("Used in each track's public liner-notes credits",),
                detail_body=(
                    "Press Enter (or click again) to choose a model ID or automatic detection."
                ),
            ),
            Choice(
                "edit:direction",
                f"Musical direction · {state.direction or 'Band chooses its own direction'}",
                summary="Enter to edit",
                detail_title="EDIT MUSICAL DIRECTION",
                detail_meta=("Optional brief up to 220 characters",),
                detail_body=(
                    f"Current musical direction: {state.direction!r}"
                    if state.direction
                    else "Currently left open so the band has full creative freedom. "
                    "Press Enter to add a mood, tempo, or groove suggestion."
                ),
            ),
        ]
    )
    if _band_works(state) or work.reviews:
        count = sum(1 for v in state.review_map.values() if v)
        label = f"{count} album note{'s' if count != 1 else ''}" if count else "None"
        rows.append(
            Choice(
                "edit:reviews",
                f"Earlier album notes · {label}",
                summary="Enter to edit",
                detail_title="EDIT EARLIER ALBUM FEEDBACK",
                detail_meta=("Optional notes on the band's past albums",),
                detail_body=work.reviews
                or "No notes added on earlier albums. Press Enter to add one.",
            )
        )
    rows.append(
        Choice(
            "edit:visual_direction",
            f"Visual direction · {state.visual_direction or 'Visual team chooses the look'}",
            summary="Enter to edit",
            detail_title="EDIT VISUAL DIRECTION",
            detail_meta=("Optional visual brief up to 220 characters",),
            detail_body=(
                f"Current visual direction: {state.visual_direction!r}"
                if state.visual_direction
                else "Currently left open so the visual artists design the look from the music. "
                "Press Enter to suggest colors, shapes, lighting, or atmosphere."
            ),
        )
    )
    if _qualifying_visual_works(state) or work.visual_reviews:
        count = sum(1 for v in state.visual_review_map.values() if v)
        label = f"{count} visual note{'s' if count != 1 else ''}" if count else "None"
        rows.append(
            Choice(
                "edit:visual_reviews",
                f"Earlier visual notes · {label}",
                summary="Enter to edit",
                detail_title="EDIT EARLIER VISUAL FEEDBACK",
                detail_meta=("Optional notes on this visual team's past albums",),
                detail_body=work.visual_reviews
                or "No notes added on earlier visuals. Press Enter to add one.",
            )
        )
    return rows


def _review_choices(
    works: Sequence[Choice], notes: dict[str, str], next_label: str
) -> list[Choice]:
    """Build the album-feedback menu with Continue pre-positioned at the top."""
    done_count = sum(1 for work in works if notes.get(work.value))
    continue_label = (
        f"Done ({done_count} note{'s' if done_count != 1 else ''} saved) — {next_label}"
        if done_count
        else f"Skip — {next_label} without notes"
    )
    items = [
        Choice(
            "",
            continue_label,
            summary="Recommended · press Enter",
            detail_title="OPTIONAL STEP · EASY TO SKIP",
            detail_meta=("Press Enter right now to move on",),
            detail_body=(
                "Notes on past releases are completely optional. If you haven't heard the "
                "earlier albums yet — or don't have specific requests — just press Enter here."
            ),
        )
    ]
    for work in works:
        existing = notes.get(work.value, "")
        badge = f'Note saved: "{existing[:28]}{"…" if len(existing) > 28 else ""}"'
        items.append(
            Choice(
                work.value,
                f"{work.value} · {work.label}",
                summary=badge if existing else "Press Enter to add note",
                detail_title=work.detail_title or f"{work.value} · {work.label}",
                detail_meta=(
                    *work.detail_meta,
                    f"Your note: {existing}" if existing else "Your note: None yet",
                ),
                detail_body=work.detail_body,
            )
        )
    return items


def _done_choices(state: CommissionState) -> list[Choice]:
    """Build follow-up options shown after copying or saving the finished prompt."""
    finish_label = (
        "Return to the album library" if state.pause_on_finish else "Finish and close wizard"
    )
    paste_steps = (
        f"1. Open {state.harness}.\n"
        "2. Click its chat / message box and paste (Ctrl+V, Ctrl+Shift+V, or Cmd+V on Mac).\n"
        "3. Press Enter to send — your commissioned band and visual team will take it from there!"
    )
    return [
        Choice(
            "done:finish",
            finish_label,
            summary="Press Enter",
            detail_title="NEXT STEPS IN YOUR AI ASSISTANT",
            detail_meta=(
                *((f"Saved file: {state.saved_path}",) if state.saved_path else ()),
                f"Commission: {state.album} · {state.scope} · {state.harness}",
            ),
            detail_body=paste_steps,
        ),
        Choice(
            "done:copy",
            "Copy prompt to clipboard again",
            summary="Re-copy",
            detail_title="COPY AGAIN",
            detail_meta=("Puts the finished prompt back on your clipboard",),
            detail_body=paste_steps,
        ),
        Choice(
            "done:save",
            "Also save a copy to a file…",
            summary=".md backup",
            detail_title="SAVE A BACKUP FILE",
            detail_meta=(f"Suggested filename: {_suggested_filename(state)}",),
            detail_body=(
                "Save the prompt as a Markdown file in case clipboard pasting is unavailable."
            ),
        ),
        Choice(
            "done:preview",
            "Preview the full prompt text",
            summary="Read on screen",
            detail_title="READ GENERATED PROMPT",
            detail_meta=("Opens the scrollable prompt viewer",),
            detail_body="Read through the complete generated commission document.",
        ),
        Choice(
            "done:summary",
            "Go back and edit an answer",
            summary="Return to summary",
            detail_title="EDIT YOUR COMMISSION",
            detail_meta=("All your current answers are preserved",),
            detail_body="Return to the summary screen to tweak any choice and copy again.",
        ),
    ]


def _all_choices_for_step(state: CommissionState) -> list[Choice]:
    """Return unfiltered choices for the active list step."""
    match state.step:
        case "band":
            return list(state.catalog.band_options)
        case "group":
            return list(state.catalog.group_options_for(state.band))
        case "scope":
            return list(state.catalog.scope_options)
        case "harness":
            return list(state.catalog.harness_options)
        case "model":
            return list(state.catalog.model_options)
        case "reviews":
            next_label = (
                "return to summary" if state.editing_from_summary else "continue to visuals"
            )
            return _review_choices(_band_works(state), state.review_map, next_label)
        case "visual_reviews":
            next_label = (
                "return to summary" if state.editing_from_summary else "continue to summary"
            )
            return _review_choices(
                _qualifying_visual_works(state), state.visual_review_map, next_label
            )
        case "summary":
            return _summary_choices(state)
        case "done":
            return _done_choices(state)
    return []


def _visible_choices(state: CommissionState) -> list[Choice]:
    """Return choices for `state.step`, applying any active `/` search query."""
    options = _all_choices_for_step(state)
    if state.filter_query and state.step in {"band", "group", "model"}:
        return _rank(state.filter_query, options)
    return options


def _commit_band_change(state: CommissionState, new_band: str, new_seed: str) -> None:
    """Apply a newly chosen band, updating album number and clearing mismatched notes."""
    old_band = state.band
    state.band = new_band
    state.band_seed = new_seed
    state.album = state.catalog.next_album(new_band)
    notes: list[str] = []
    if new_band != old_band and state.review_map:
        state.review_map.clear()
        notes.append("Previous album notes were cleared because you picked a different band.")
    dropped = [key for key in state.visual_review_map if key >= state.album]
    if dropped:
        for key in dropped:
            state.visual_review_map.pop(key, None)
        notes.append("Visual notes outside the new album's numbering were cleared.")
    if not state.reached_summary and not state.editing_from_summary:
        house = state.catalog.house_group_for(new_band)
        state.visual_group = f"NEW {state.catalog.next_group_id}" if house == "NEW" else house
        if house != "NEW":
            state.group_seed = ""
    if notes:
        state.note = " ".join(notes)


def _commit_group_change(state: CommissionState, new_group: str, new_seed: str) -> None:
    """Apply a newly chosen visual group, clearing notes if the group changed."""
    old_group = state.visual_group
    state.visual_group = new_group
    state.group_seed = new_seed
    if new_group != old_group and state.visual_review_map:
        state.visual_review_map.clear()
        state.note = "Previous visual notes were cleared because the visual team changed."


def _enter_summary(state: CommissionState) -> None:
    """Transition to the Step 7 summary screen with Copy highlighted."""
    state.reached_summary = True
    state.editing_from_summary = False
    _open_choice_step(state, "summary", "action:copy")


def _perform_copy(state: CommissionState) -> None:
    """Copy the rendered prompt to clipboard and move to the confirmation screen."""
    prompt = rendered_prompt(state)
    try:
        copied = _clipboard(prompt)
    except ValueError:
        state.note = "Clipboard unavailable here — choose 'Save prompt to a file' instead."
        _open_choice_step(state, "summary", "action:save")
        return
    if copied:
        state.done_headline = "Commission prompt copied to your clipboard!"
        state.done_detail = (
            f"Open {state.harness}, paste into its chat box, and press Enter to send."
        )
    else:
        state.done_headline = "Clipboard copy sent to your terminal!"
        state.done_detail = (
            f"Try pasting into {state.harness}. If nothing pastes, save a file copy below."
        )
    state.note = ""
    _open_choice_step(state, "done", "done:finish")


def _jump_to_step_index(state: CommissionState, index: int) -> None:
    """Jump to one of the 7 top-level steps when clicked on the progress bar."""
    state.note = ""
    state.editing_from_summary = state.reached_summary and index < 6
    match index:
        case 0:
            pref = "NEW" if state.band.startswith("NEW ") else state.band
            _open_choice_step(state, "band", pref)
        case 1:
            pref = "NEW" if state.visual_group.startswith("NEW ") else state.visual_group
            _open_choice_step(state, "group", pref)
        case 2:
            _open_choice_step(state, "scope", state.scope)
        case 3:
            _open_choice_step(state, "harness", state.harness)
        case 4:
            _open_text_step(state, "direction", state.direction)
        case 5:
            _open_text_step(state, "visual_direction", state.visual_direction)
        case 6:
            _enter_summary(state)


def _go_back(state: CommissionState) -> str:
    """Handle `Esc` / Back button across every step without losing typed drafts."""
    state.note = ""
    if state.step == "preview":
        _enter_summary(state)
        return "stay"
    if state.step == "done":
        _enter_summary(state)
        return "stay"
    if state.step == "save":
        _enter_summary(state)
        return "stay"
    if state.step == "review_input":
        _open_choice_step(state, "reviews", state.active_review_id)
        return "stay"
    if state.step == "visual_review_input":
        _open_choice_step(state, "visual_reviews", state.active_review_id)
        return "stay"
    if state.step == "band_seed":
        _open_choice_step(state, "band", "NEW")
        return "stay"
    if state.step == "group_seed":
        _open_choice_step(state, "group", "NEW")
        return "stay"
    if state.step == "custom_model":
        _open_choice_step(state, "model", "CUSTOM")
        return "stay"
    if state.editing_from_summary:
        _enter_summary(state)
        return "stay"
    match state.step:
        case "band":
            return "quit"
        case "group":
            if state.band.startswith("NEW "):
                _open_text_step(state, "band_seed", state.band_seed)
            else:
                _open_choice_step(state, "band", state.band)
        case "scope":
            if state.visual_group.startswith("NEW "):
                _open_text_step(state, "group_seed", state.group_seed)
            else:
                _open_choice_step(state, "group", state.visual_group)
        case "harness":
            _open_choice_step(state, "scope", state.scope)
        case "model":
            _open_choice_step(state, "harness", state.harness)
        case "direction":
            pref = (
                (state.model or "Agent identifies model")
                if any(c.value == state.model for c in state.catalog.model_options)
                or not state.model
                else "CUSTOM"
            )
            _open_choice_step(state, "model", pref)
        case "reviews":
            _open_text_step(state, "direction", state.direction)
        case "visual_direction":
            if _band_works(state):
                _open_choice_step(state, "reviews", "")
            else:
                _open_text_step(state, "direction", state.direction)
        case "visual_reviews":
            _open_text_step(state, "visual_direction", state.visual_direction)
        case "summary":
            if _qualifying_visual_works(state):
                _open_choice_step(state, "visual_reviews", "")
            else:
                _open_text_step(state, "visual_direction", state.visual_direction)
    return "stay"


def _submit_text_step(state: CommissionState) -> str:
    """Validate and save `state.text_draft`, advancing to the next wizard step."""
    value = state.text_draft.strip()
    state.note = ""
    match state.step:
        case "band_seed":
            _commit_band_change(state, f"NEW {state.catalog.next_band_id}", value)
            if state.editing_from_summary:
                _enter_summary(state)
            else:
                pref = "NEW" if state.visual_group.startswith("NEW ") else state.visual_group
                _open_choice_step(state, "group", pref)
        case "group_seed":
            _commit_group_change(state, f"NEW {state.catalog.next_group_id}", value)
            if state.editing_from_summary:
                _enter_summary(state)
            else:
                _open_choice_step(state, "scope", state.scope)
        case "custom_model":
            if not _MODEL.fullmatch(value):
                state.note = (
                    "Use provider/model format (for example: anthropic/claude-sonnet-4-5), "
                    "or press Esc."
                )
                return "stay"
            state.model = value
            if state.editing_from_summary:
                _enter_summary(state)
            else:
                _open_text_step(state, "direction", state.direction)
        case "direction":
            state.direction = value
            if state.editing_from_summary:
                _enter_summary(state)
            elif _band_works(state):
                _open_choice_step(state, "reviews", "")
            else:
                _open_text_step(state, "visual_direction", state.visual_direction)
        case "review_input":
            if value:
                state.review_map[state.active_review_id] = value
            else:
                state.review_map.pop(state.active_review_id, None)
            _open_choice_step(state, "reviews", "")
        case "visual_direction":
            state.visual_direction = value
            if state.editing_from_summary:
                _enter_summary(state)
            elif _qualifying_visual_works(state):
                _open_choice_step(state, "visual_reviews", "")
            else:
                _enter_summary(state)
        case "visual_review_input":
            if value:
                state.visual_review_map[state.active_review_id] = value
            else:
                state.visual_review_map.pop(state.active_review_id, None)
            _open_choice_step(state, "visual_reviews", "")
        case "save":
            if not value:
                state.note = "Enter a filename (such as commission.md), or press Esc to go back."
                return "stay"
            target = Path(value).expanduser()
            prompt = rendered_prompt(state)
            try:
                target.parent.mkdir(parents=True, exist_ok=True)
                with target.open("x", encoding="utf-8") as handle:
                    handle.write(prompt)
            except OSError as error:
                state.note = f"Could not save {target}: {error}"
                return "stay"
            state.saved_path = str(target)
            state.done_headline = f"Saved commission prompt to {target}!"
            state.done_detail = (
                f"Open {target}, copy its text, paste it into {state.harness}, and press Enter."
            )
            _open_choice_step(state, "done", "done:finish")
    return "stay"


def _submit_choice_step(state: CommissionState, chosen: Choice) -> str:
    """Commit the highlighted `chosen` option and advance the state machine."""
    state.note = ""
    value = chosen.value
    match state.step:
        case "band":
            if value == "NEW":
                _open_text_step(state, "band_seed", state.band_seed)
            else:
                _commit_band_change(state, value, "")
                if state.editing_from_summary:
                    _enter_summary(state)
                else:
                    pref = "NEW" if state.visual_group.startswith("NEW ") else state.visual_group
                    _open_choice_step(state, "group", pref)
        case "group":
            if value == "NEW":
                _open_text_step(state, "group_seed", state.group_seed)
            else:
                _commit_group_change(state, value, "")
                if state.editing_from_summary:
                    _enter_summary(state)
                else:
                    _open_choice_step(state, "scope", state.scope)
        case "scope":
            state.scope = value
            if state.editing_from_summary:
                _enter_summary(state)
            else:
                _open_choice_step(state, "harness", state.harness)
        case "harness":
            state.harness = value
            if state.editing_from_summary:
                _enter_summary(state)
            else:
                pref = (
                    (state.model or "Agent identifies model")
                    if any(c.value == state.model for c in state.catalog.model_options)
                    or not state.model
                    else "CUSTOM"
                )
                _open_choice_step(state, "model", pref)
        case "model":
            if value == "CUSTOM":
                initial = (
                    ""
                    if any(c.value == state.model for c in state.catalog.model_options)
                    else state.model
                )
                _open_text_step(state, "custom_model", initial)
            else:
                state.model = "" if value == "Agent identifies model" else value
                if state.editing_from_summary:
                    _enter_summary(state)
                else:
                    _open_text_step(state, "direction", state.direction)
        case "reviews":
            if not value:
                if state.editing_from_summary:
                    _enter_summary(state)
                else:
                    _open_text_step(state, "visual_direction", state.visual_direction)
            else:
                state.active_review_id = value
                state.active_review_title = chosen.label
                _open_text_step(state, "review_input", state.review_map.get(value, ""))
        case "visual_reviews":
            if not value:
                _enter_summary(state)
            else:
                state.active_review_id = value
                state.active_review_title = chosen.label
                _open_text_step(
                    state, "visual_review_input", state.visual_review_map.get(value, "")
                )
        case "summary":
            if value == "action:copy":
                _perform_copy(state)
            elif value == "action:save":
                _open_text_step(state, "save", _suggested_filename(state))
            elif value == "action:preview":
                state.step = "preview"
                state.preview_scroll = 0
            elif value == "action:print":
                return "print_exit"
            elif value.startswith("edit:"):
                field_name = value.removeprefix("edit:")
                state.editing_from_summary = True
                if field_name == "band":
                    pref = "NEW" if state.band.startswith("NEW ") else state.band
                    _open_choice_step(state, "band", pref)
                elif field_name == "group":
                    pref = "NEW" if state.visual_group.startswith("NEW ") else state.visual_group
                    _open_choice_step(state, "group", pref)
                elif field_name == "scope":
                    _open_choice_step(state, "scope", state.scope)
                elif field_name == "harness":
                    _open_choice_step(state, "harness", state.harness)
                elif field_name == "model":
                    pref = (
                        (state.model or "Agent identifies model")
                        if any(c.value == state.model for c in state.catalog.model_options)
                        or not state.model
                        else "CUSTOM"
                    )
                    _open_choice_step(state, "model", pref)
                elif field_name == "direction":
                    _open_text_step(state, "direction", state.direction)
                elif field_name == "reviews":
                    _open_choice_step(state, "reviews", "")
                elif field_name == "visual_direction":
                    _open_text_step(state, "visual_direction", state.visual_direction)
                elif field_name == "visual_reviews":
                    _open_choice_step(state, "visual_reviews", "")
        case "done":
            if value == "done:finish":
                return "quit"
            if value == "done:copy":
                _perform_copy(state)
            elif value == "done:save":
                _open_text_step(state, "save", _suggested_filename(state))
            elif value == "done:preview":
                state.step = "preview"
                state.preview_scroll = 0
            elif value == "done:summary":
                _enter_summary(state)
    return "stay"


def apply_commission_key(state: CommissionState, key: str) -> str:
    """Apply one decoded key or synthetic button action to `state`.

    Args:
        state: Commission wizard state, mutated in place.
        key: Decoded key name from `KeyDecoder` or action-bar button target.

    Returns:
        ``stay``, ``theme``, ``print_exit``, or ``quit``.
    """
    if key == "quit":
        return "quit"

    # Help guide overlay intercepts navigation until closed, except when typing text.
    if state.show_help:
        if key in ("q", "Q"):
            return "quit"
        if key in ("t", "T"):
            return "theme"
        if key in ("esc", "?", "f1"):
            state.show_help = False
            state.help_scroll = 0
        elif key in ("down", "j", "J"):
            state.help_scroll += 1
        elif key in ("up", "k", "K"):
            state.help_scroll = max(0, state.help_scroll - 1)
        elif key == "pgdn":
            state.help_scroll += _PAGE_STEP
        elif key == "pgup":
            state.help_scroll = max(0, state.help_scroll - _PAGE_STEP)
        elif key in ("home", "g"):
            state.help_scroll = 0
        elif key in ("end", "G"):
            state.help_scroll = 1 << 16
        return "stay"

    # Single-line text editor steps (seeds, musical/visual directions, reviews, save path).
    if state.step in _TEXT_STEPS:
        spec = _TEXT_SPECS[state.step]
        if key == "esc":
            return _go_back(state)
        if key == "enter":
            return _submit_text_step(state)
        if key == "clear":
            state.text_draft = ""
            state.cursor = 0
            state.note = ""
            return "stay"
        if key == "left":
            state.cursor = max(0, state.cursor - 1)
        elif key == "right":
            state.cursor = min(len(state.text_draft), state.cursor + 1)
        elif key == "home":
            state.cursor = 0
        elif key == "end":
            state.cursor = len(state.text_draft)
        elif key == "backspace":
            if state.cursor > 0:
                state.text_draft = (
                    state.text_draft[: state.cursor - 1] + state.text_draft[state.cursor :]
                )
                state.cursor -= 1
                state.note = ""
        elif key == "delete":
            if state.cursor < len(state.text_draft):
                state.text_draft = (
                    state.text_draft[: state.cursor] + state.text_draft[state.cursor + 1 :]
                )
                state.note = ""
        elif len(key) == 1 and key.isprintable():
            if len(state.text_draft) < spec.limit:
                state.text_draft = (
                    state.text_draft[: state.cursor] + key + state.text_draft[state.cursor :]
                )
                state.cursor += 1
                state.note = ""
            else:
                state.note = f"Reached the {spec.limit}-character limit."
        return "stay"

    # Scrollable full-prompt preview screen.
    if state.step == "preview":
        if key in ("q", "Q"):
            return "quit"
        if key in ("t", "T"):
            return "theme"
        if key in ("?", "f1"):
            state.show_help = True
            state.help_scroll = 0
            return "stay"
        if key == "esc":
            return _go_back(state)
        if key in ("c", "C"):
            _perform_copy(state)
            return "stay"
        if key in ("s", "S"):
            _open_text_step(state, "save", _suggested_filename(state))
            return "stay"
        if key in ("down", "j", "J"):
            state.preview_scroll += 1
        elif key in ("up", "k", "K"):
            state.preview_scroll = max(0, state.preview_scroll - 1)
        elif key == "pgdn":
            state.preview_scroll += _PAGE_STEP * 2
        elif key == "pgup":
            state.preview_scroll = max(0, state.preview_scroll - _PAGE_STEP * 2)
        elif key in ("home", "g"):
            state.preview_scroll = 0
        elif key in ("end", "G"):
            state.preview_scroll = 1 << 16
        return "stay"

    # Interactive `/` search filter inside Band, Visual Group, and Model pickers.
    if state.filter_active:
        if key == "esc":
            state.filter_active = False
            state.filter_query = ""
            state.focus = 0
            return "stay"
        if key == "enter":
            state.filter_active = False
            options = _visible_choices(state)
            if len(options) == 1:
                return _submit_choice_step(state, options[0])
            return "stay"
        if key == "backspace":
            state.filter_query = state.filter_query[:-1]
            state.focus = 0
            return "stay"
        if key in ("down", "up"):
            options = _visible_choices(state)
            if options:
                delta = 1 if key == "down" else -1
                state.focus = (state.focus + delta) % len(options)
            return "stay"
        if len(key) == 1 and key.isprintable() and len(state.filter_query) < 60:
            state.filter_query += key
            state.focus = 0
        return "stay"

    # Choice-list steps (band, group, scope, harness, model, reviews, summary, done).
    if key in ("q", "Q"):
        return "quit"
    if key in ("t", "T"):
        return "theme"
    if key in ("?", "f1"):
        state.show_help = True
        state.help_scroll = 0
        return "stay"
    if key == "esc":
        if state.filter_query:
            state.filter_query = ""
            state.focus = 0
            return "stay"
        return _go_back(state)
    if key == "/" and state.step in {"band", "group", "model"}:
        state.filter_active = True
        state.note = ""
        return "stay"

    if state.step in {"summary", "done"}:
        if key in ("c", "C"):
            _perform_copy(state)
            return "stay"
        if key in ("s", "S"):
            _open_text_step(state, "save", _suggested_filename(state))
            return "stay"
        if key in ("p", "P"):
            state.step = "preview"
            state.preview_scroll = 0
            return "stay"
        if state.step == "summary" and key in ("e", "E"):
            options = _visible_choices(state)
            first_edit = next(
                (i for i, item in enumerate(options) if item.value.startswith("edit:")),
                0,
            )
            state.focus = first_edit
            return "stay"

    options = _visible_choices(state)
    if not options:
        return "stay"
    state.focus %= len(options)

    if key in ("down", "j", "J"):
        state.focus = (state.focus + 1) % len(options)
    elif key in ("up", "k", "K"):
        state.focus = (state.focus - 1) % len(options)
    elif key == "pgdn":
        state.focus = min(len(options) - 1, state.focus + _PAGE_STEP)
    elif key == "pgup":
        state.focus = max(0, state.focus - _PAGE_STEP)
    elif key in ("home", "g"):
        state.focus = 0
    elif key in ("end", "G"):
        state.focus = len(options) - 1
    elif key == "enter":
        return _submit_choice_step(state, options[state.focus])
    elif (
        state.step not in {"summary", "done"}
        and len(key) == 1
        and key.isascii()
        and key.isdigit()
        and 1 <= int(key) <= min(9, len(options))
    ):
        state.focus = int(key) - 1
        return _submit_choice_step(state, options[state.focus])
    return "stay"


def _commission_buttons(state: CommissionState) -> tuple[_Button, ...]:
    """Choose context-sensitive clickable action-bar buttons for the current step."""
    if state.show_help:
        return (
            _Button("esc", "Esc", "Close guide", True),
            _Button("down", "↑↓", "Scroll"),
            _Button("t", "t", "Theme"),
            _Button("q", "q", "Leave", True),
        )
    if state.filter_active:
        return (
            _Button("enter", "Enter", "Done filtering", True),
            _Button("esc", "Esc", "Clear filter", True),
            _Button("backspace", "⌫", "Delete"),
        )
    if state.step in _TEXT_STEPS:
        spec = _TEXT_SPECS[state.step]
        empty = not state.text_draft.strip()
        enter_label = (
            spec.optional_skip_label
            if empty and spec.optional_skip_label
            else ("Save file" if state.step == "save" else "Continue")
        )
        buttons: list[_Button] = [_Button("enter", "Enter", enter_label, True)]
        if state.text_draft:
            buttons.append(_Button("clear", "Clear", "Clear text", rank=1))
        buttons.append(_Button("esc", "Esc", "Back", True))
        return tuple(buttons)
    if state.step == "preview":
        return (
            _Button("c", "c", "Copy prompt", True),
            _Button("s", "s", "Save file"),
            _Button("down", "↑↓", "Scroll"),
            _Button("esc", "Esc", "Back", True),
            _Button("t", "t", "Theme", rank=2),
            _Button("q", "q", "Leave", True),
        )
    if state.step == "done":
        finish_label = "Back to library" if state.pause_on_finish else "Done"
        return (
            _Button("enter", "Enter", finish_label, True),
            _Button("c", "c", "Copy again", rank=1),
            _Button("s", "s", "Save file", rank=2),
            _Button("esc", "Esc", "Edit answers", True),
            _Button("t", "t", "Theme", rank=3),
        )
    if state.step == "summary":
        options = _visible_choices(state)
        focused = options[state.focus % len(options)] if options else None
        primary = (
            "Copy prompt"
            if focused is None or focused.value == "action:copy"
            else ("Change answer" if focused.value.startswith("edit:") else "Choose")
        )
        return (
            _Button("enter", "Enter", primary, True),
            _Button("down", "↑↓", "Move", rank=1),
            _Button("c", "c", "Copy", rank=2),
            _Button("s", "s", "Save file", rank=3),
            _Button("p", "p", "Preview", rank=4),
            _Button("t", "t", "Theme", rank=0),
            _Button("?", "?", "Help", True),
            _Button("q", "q", "Leave", True),
        )
    back_label = (
        "Summary" if state.editing_from_summary else ("Cancel" if state.step == "band" else "Back")
    )
    middle: list[_Button] = [_Button("down", "↑↓", "Move", rank=1)]
    if state.step in {"band", "group", "model"}:
        middle.append(_Button("/", "/", "Search", rank=2))
    return (
        _Button("enter", "Enter", "Choose", True),
        *middle,
        _Button("esc", "Esc", back_label, True),
        _Button("t", "t", "Theme", rank=0),
        _Button("?", "?", "Help", True),
        _Button("q", "q", "Leave", True),
    )


def commission_action_bar(
    state: CommissionState, width: int, color_mode: str
) -> list[tuple[int, int, _Button]]:
    """Lay out the bottom action bar: `(start_col, end_col, button)` in display order."""
    buttons = _commission_buttons(state)

    def size(button: _Button) -> int:
        cap = f"[{button.cap}]" if color_mode == "none" else f" {button.cap} "
        return len(cap) + 1 + len(button.label) + 2

    chosen = {button for button in buttons if button.essential}
    used = 1 + sum(size(button) for button in chosen)
    for button in sorted(buttons, key=lambda item: item.rank):
        if button not in chosen and used + size(button) <= width:
            chosen.add(button)
            used += size(button)
    spans: list[tuple[int, int, _Button]] = []
    col = 1
    for button in buttons:
        if button in chosen:
            end = col + size(button) - 2
            if end > width:
                break
            spans.append((col, end, button))
            col += size(button)
    return spans


def _paint_action_row(
    state: CommissionState, width: int, palette: Palette, color_mode: str
) -> list[Cell]:
    """Paint the clickable key-cap action bar along the bottom row."""
    bg = palette.background
    row = _text_row("", width, palette.muted, bg)
    for col, _end, button in commission_action_bar(state, width, color_mode):
        if color_mode == "none":
            cap = f"[{button.cap}]"
            _put(row, col, cap, palette.foreground, bg)
        else:
            cap = f" {button.cap} "
            _put(row, col, cap, palette.background, palette.accent)
        _put(row, col + len(cap) + 1, button.label, palette.foreground, bg)
    return row


def _blank(width: int, palette: Palette) -> list[Cell]:
    return _text_row("", width, palette.foreground, palette.background)


def _record(
    hits: list[_Hit] | None, row: int, start: int, end: int, target: tuple[str, object]
) -> None:
    if hits is not None and end > start:
        hits.append((row, start, end, target))


def _wrap_paragraphs(text: str, width: int) -> list[str]:
    """Wrap newline-separated paragraphs cleanly to `width` columns."""
    import textwrap

    cols = max(8, width)
    lines: list[str] = []
    for paragraph in text.split("\n"):
        stripped = paragraph.strip()
        if not stripped:
            lines.append("")
            continue
        lines.extend(textwrap.wrap(stripped, width=cols) or [""])
    return lines


def _wrap_with_cursor(text: str, cursor: int, width: int) -> tuple[list[str], int, int]:
    """Wrap `text` within `width` while mapping `cursor` to `(line_index, col_index)`."""
    max_cols = max(4, width - 1)
    safe_text = _single_column(text)
    clamped = max(0, min(cursor, len(safe_text)))
    if not safe_text:
        return [""], 0, 0
    spans: list[tuple[int, str]] = []
    pos = 0
    while pos < len(safe_text):
        chunk = safe_text[pos : pos + max_cols]
        if pos + max_cols < len(safe_text) and " " in chunk:
            cut = chunk.rfind(" ") + 1
        else:
            cut = len(chunk)
        spans.append((pos, safe_text[pos : pos + cut]))
        pos += cut
    cursor_row = len(spans) - 1
    cursor_col = len(spans[-1][1])
    for idx, (start, line) in enumerate(spans):
        if start <= clamped < start + len(line):
            cursor_row = idx
            cursor_col = clamped - start
            break
    return [line for _, line in spans], cursor_row, cursor_col


_COMMISSION_HELP: tuple[tuple[str, tuple[tuple[str, str], ...]], ...] = (
    (
        "PLAIN-ENGLISH GLOSSARY",
        (
            ("Commission", "Your creative brief for a new instrumental album"),
            ("Band & Visuals", "Fictional musicians and artists who make the record"),
            ("School", "The group of AI agents who make one album together"),
            ("Their say", "Members may state preferences or decline an idea"),
            ("Memory", "What members did and said before, added for you"),
            ("Seed", "A 1-2 sentence starting idea when inventing a group"),
            ("Record length", "EP (short), LP (full album), 2LP (double), or Test"),
            ("Music direction", "Optional mood, groove, or tempo ideas (or leave blank)"),
            ("Visual direction", "Optional color, shape, or scene ideas (or leave blank)"),
            ("AI model credit", "Lists which AI model performed on the album sleeve"),
        ),
    ),
    (
        "CONTROLS (MOUSE OR KEYBOARD)",
        (
            ("↑ / ↓ or mouse", "Highlight an option to read its explanation card"),
            ("Enter / 2nd click", "Confirm the highlighted choice or continue"),
            ("Esc", "Go back one step without losing your answers"),
            ("1 - 9", "Pick a numbered choice right away"),
            ("/", "Search bands, visual teams, or AI models by keyword"),
            ("T", "Switch visual themes (steampunk, botanical, dollhouse)"),
            ("? or F1", "Open or close this guide"),
            ("q", "Cancel and leave the commission wizard"),
        ),
    ),
)


def _commission_help_frame(
    width: int, height: int, palette: Palette, color_mode: str, scroll: int
) -> tuple[list[list[Cell]], int]:
    """Paint the scrollable beginner-friendly guide for the commission wizard."""
    bg = palette.background
    rows: list[list[Cell]] = []
    heading = _ornamented("WATCH MUSIC · HOW ALBUM COMMISSIONING WORKS", palette, color_mode)
    rows.append(_text_row(f" {heading}", width, palette.accent, bg))
    intro = (
        "You don't need any terminal or music-theory experience. Answer a few friendly "
        "multiple-choice questions, optionally describe a mood in everyday words, and at "
        "the end copy your finished prompt into an AI assistant."
    )
    for line in _wrap_paragraphs(intro, max(12, width - 3)):
        rows.append(_text_row(f" {line}", width, palette.foreground, bg))
    rows.append(_blank(width, palette))

    key_col = 18
    for title, items in _COMMISSION_HELP:
        rows.append(_text_row(f" {title}", width, palette.accent, bg))
        for term, explanation in items:
            row = _blank(width, palette)
            _put(row, 3, term[:key_col], palette.foreground, bg)
            _put(
                row,
                3 + key_col + 2,
                _shorten_line(explanation, max(0, width - key_col - 6)),
                palette.muted,
                bg,
            )
            rows.append(row)
        rows.append(_blank(width, palette))

    closing = "Press Esc or ? to return to your commission."
    window = max(0, height - 1)
    scroll = max(0, min(scroll, max(0, len(rows) - window)))
    body = rows[scroll : scroll + window]
    while len(body) < window:
        body.append(_blank(width, palette))
    if len(rows) > window:
        last = min(len(rows), scroll + window)
        closing = f"↑↓ scroll · lines {scroll + 1}-{last} of {len(rows)} · {closing}"
    if height >= 1:
        body.append(_text_row(f" {closing}", width, palette.warning, bg))
    return body[:height], scroll


def _commission_header(
    state: CommissionState,
    width: int,
    header_height: int,
    palette: Palette,
    color_mode: str,
    hits: list[_Hit] | None,
) -> list[list[Cell]]:
    """Paint the CVM letter badge, ornamented title, and 7-step progress bar."""
    if header_height <= 0:
        return []
    bg = palette.background
    rows = [_blank(width, palette) for _ in range(header_height)]
    if width < 10:
        _put(rows[0], 0, "COMMISSION"[:width], palette.accent, bg)
        return rows

    _stamp_cvm_badge(rows, palette, color_mode)
    offset = 8 if (header_height >= 3 and width >= 24) else (4 if width >= 20 else 0)

    title = _ornamented("WATCH MUSIC · COMMISSION AN ALBUM", palette, color_mode)
    _put(rows[0], offset, title[: max(0, width - offset)], palette.accent, bg)

    step_idx = _STEP_INDEX.get(state.step, 0)
    step_badge = "READY TO SEND" if step_idx == 6 else f"STEP {step_idx + 1} OF 7"
    theme_name = palette.name.split(" · ", 1)[0].upper()
    right_cluster = f"{step_badge}  ·  {theme_name}" if width >= 76 else step_badge
    right_at = width - len(right_cluster) - 1
    if right_at >= offset + len(title) + 2:
        _put(rows[0], right_at, step_badge, palette.foreground, bg)
        if width >= 76:
            _put(rows[0], right_at + len(step_badge), f"  ·  {theme_name}", palette.muted, bg)

    if header_height >= 3:
        # Row 1: interactive 7-step progress bar.
        col = offset
        use_long = width >= 96
        for idx, (short_name, long_name) in enumerate(_STEP_NAMES):
            name = long_name if use_long else short_name
            done = idx < step_idx or (state.reached_summary and idx != step_idx)
            current = idx == step_idx
            if color_mode == "none":
                marker = ">" if current else ("+" if done else ".")
            else:
                marker = "●" if current else ("✓" if done else "○")
            token = f"{marker}{idx + 1} {name}"
            if col + len(token) > width - 1:
                break
            fg = palette.accent if current else (palette.success if done else palette.muted)
            _put(rows[1], col, token, fg, bg)
            if done or state.reached_summary:
                _record(hits, 2, col, col + len(token), ("step", idx))
            col += len(token)
            if idx + 1 < len(_STEP_NAMES) and col + 3 <= width - 1:
                _put(rows[1], col, " · ", palette.muted, bg)
                col += 3

        # Row 2: calm orientation subtitle sized to fit 80-column screens without clipping.
        if state.step in _TEXT_STEPS:
            subtitle = "Type in plain words · Press Enter to continue, or Esc to go back"
        elif state.step == "preview":
            subtitle = "Scroll with ↑/↓ or wheel · Press C to copy, S to save, or Esc for back"
        elif state.step == "done":
            subtitle = "Ready to use — paste into your AI assistant and press Enter to send"
        elif state.step == "summary":
            subtitle = "Review your choices below · Enter copies prompt, or pick a row to edit"
        else:
            subtitle = "Arrow keys or mouse to explore · Press Enter (or click twice) to choose"
        _put(rows[2], offset, _shorten_line(subtitle, max(0, width - offset)), palette.muted, bg)
    return rows


_CHOICE_PROMPTS: dict[str, tuple[str, str]] = {
    "band": (
        "Who will play the music?",
        "Pick an existing instrumental band below, or invent a brand-new band.",
    ),
    "group": (
        "Who will paint the moving visuals?",
        "Every track has an animated picture. The band's usual team is pre-selected.",
    ),
    "scope": (
        "How long should the record be?",
        "Choose a record size — LP (full album) is recommended — or a 1-track test.",
    ),
    "harness": (
        "Which AI app will make this album?",
        "Pick the AI coding assistant or chat app where you will paste this prompt.",
    ),
    "model": (
        "Which AI model are you using?",
        "For album liner-notes credits. Not sure? Press Enter on the first choice.",
    ),
    "reviews": (
        "Earlier album feedback (optional)",
        "Press Enter on Skip/Done to move on, or pick a past album to add a note.",
    ),
    "visual_reviews": (
        "Earlier visual feedback (optional)",
        "Press Enter on Skip/Done to move on, or pick an album to add a visual note.",
    ),
    "summary": (
        "Review & copy your commission",
        "Press Enter to copy your prompt, or select any answer below to change it.",
    ),
}


def _shorten_line(text: str, width: int) -> str:
    """Clip a single line to `width` columns with an ellipsis when it overflows."""
    cleaned = _single_column(text)
    if width <= 0:
        return ""
    if len(cleaned) <= width:
        return cleaned
    if width == 1:
        return "…"
    return cleaned[: width - 1].rstrip() + "…"


def _compose_choice_panels(
    state: CommissionState,
    left_w: int,
    right_w: int,
    height: int,
    palette: Palette,
    color_mode: str,
    hits: list[_Hit] | None,
) -> tuple[list[list[Cell]], list[list[Cell]]]:
    """Compose left choice list and right plain-language detail card."""
    bg = palette.background
    left_rows: list[list[Cell]] = []
    if state.step == "done":
        prefix = "[OK]" if color_mode == "none" else "✓"
        title = f"{prefix} {state.done_headline}"
        intro = state.done_detail
    else:
        title, intro = _CHOICE_PROMPTS.get(state.step, ("Commission", ""))

    title_color = palette.success if state.step == "done" else palette.accent
    for t_line in _wrap_paragraphs(title, max(12, left_w - 2))[:2]:
        if len(left_rows) < height - 2:
            left_rows.append(_text_row(f" {t_line}", left_w, title_color, bg))
    intro_cap = 3 if height >= 14 else 2
    for wrapped in _wrap_paragraphs(intro, max(12, left_w - 2))[:intro_cap]:
        if len(left_rows) < height - 2:
            left_rows.append(_text_row(f" {wrapped}", left_w, palette.muted, bg))

    if state.filter_active or state.filter_query:
        cursor = "_" if state.filter_active else ""
        hint = " (Enter done · Esc clear)" if state.filter_active else " (/ edit · Esc clear)"
        bar = _shorten_line(f" Search: {state.filter_query}{cursor}{hint}", left_w - 1)
        if len(left_rows) < height - 1:
            left_rows.append(_text_row(bar, left_w, palette.accent, bg))
    elif len(left_rows) < height - 3:
        left_rows.append(_blank(left_w, palette))

    options = _visible_choices(state)
    focus = state.focus % len(options) if options else 0
    avail = max(1, height - len(left_rows))

    if not options:
        msg = _shorten_line("   No matches — press Esc to clear search.", left_w - 1)
        left_rows.append(_text_row(msg, left_w, palette.warning, bg))
    else:
        reserve_footer = 1 if len(options) > avail and avail >= 3 else 0
        list_slots = max(1, avail - reserve_footer)
        start = _window_start(focus, list_slots, len(options))
        numbered = state.step not in {"summary", "done"}
        for offset, choice in enumerate(options[start : start + list_slots]):
            idx = start + offset
            selected = idx == focus
            row_bg = palette.selection if selected else bg
            mark = ">" if selected else " "
            num = f"{idx + 1}. " if (numbered and idx < 9) else ""
            raw_prefix = f"{mark} {num}{choice.label}"
            row_idx = len(left_rows)
            _record(hits, row_idx, 0, left_w, ("option", idx))
            if choice.summary and left_w >= len(raw_prefix) + len(choice.summary) + 4:
                row = _text_row(raw_prefix, left_w, palette.foreground, row_bg)
                badge_fg = palette.accent if selected else palette.muted
                _put(row, left_w - len(choice.summary) - 1, choice.summary, badge_fg, row_bg)
            else:
                row = _text_row(
                    _shorten_line(raw_prefix, left_w - 1), left_w, palette.foreground, row_bg
                )
            left_rows.append(row)
        if reserve_footer and len(left_rows) < height:
            last = min(len(options), start + list_slots)
            more = f" ↑↓ more options ({start + 1}-{last} of {len(options)})"
            left_rows.append(_text_row(_shorten_line(more, left_w - 1), left_w, palette.muted, bg))

    while len(left_rows) < height:
        left_rows.append(_blank(left_w, palette))

    # Right panel: rich explanation card for the currently highlighted option.
    right_rows: list[list[Cell]] = []
    if right_w > 0:
        focused_choice = options[focus] if options else None
        if focused_choice is not None:
            heading = focused_choice.detail_title or focused_choice.label
            for h_line in _wrap_paragraphs(heading, max(10, right_w - 2))[:2]:
                if len(right_rows) < height:
                    right_rows.append(_text_row(f" {h_line}", right_w, palette.accent, bg))
            if len(right_rows) < height:
                right_rows.append(_blank(right_w, palette))
            for meta in focused_choice.detail_meta:
                for m_idx, line in enumerate(_wrap_paragraphs(meta, max(10, right_w - 4))):
                    if len(right_rows) < height - 1:
                        bullet = " • " if m_idx == 0 else "   "
                        right_rows.append(_text_row(f"{bullet}{line}", right_w, palette.muted, bg))
            if focused_choice.detail_meta and len(right_rows) < height - 1:
                right_rows.append(_blank(right_w, palette))
            for line in _wrap_paragraphs(focused_choice.detail_body, max(10, right_w - 2)):
                if len(right_rows) < height:
                    right_rows.append(_text_row(f" {line}", right_w, palette.foreground, bg))
        while len(right_rows) < height:
            right_rows.append(_blank(right_w, palette))

    return left_rows[:height], right_rows[:height]


def _compose_text_panels(
    state: CommissionState,
    left_w: int,
    right_w: int,
    height: int,
    palette: Palette,
    color_mode: str,
) -> tuple[list[list[Cell]], list[list[Cell]]]:
    """Compose left wrapped text input box and right plain-language examples card."""
    bg = palette.background
    spec = _TEXT_SPECS[state.step]
    title = spec.title
    if state.step in {"review_input", "visual_review_input"} and state.active_review_title:
        title = f"Note on {state.active_review_title}"

    left_rows: list[list[Cell]] = []
    for t_line in _wrap_paragraphs(title, max(12, left_w - 2))[:2]:
        if len(left_rows) < height - 4:
            left_rows.append(_text_row(f" {t_line}", left_w, palette.accent, bg))
    for line in _wrap_paragraphs(spec.intro, max(12, left_w - 2))[:4]:
        if len(left_rows) < height - 4:
            left_rows.append(_text_row(f" {line}", left_w, palette.foreground, bg))
    if len(left_rows) < height - 5:
        left_rows.append(_blank(left_w, palette))

    count = len(state.text_draft)
    counter_color = palette.warning if count >= spec.limit - 20 else palette.muted
    optional_tag = " · optional" if spec.optional_skip_label else ""
    counter_line = _shorten_line(
        f" Your entry ({count}/{spec.limit} chars{optional_tag}):", left_w - 1
    )
    if len(left_rows) < height - 3:
        left_rows.append(_text_row(counter_line, left_w, counter_color, bg))

    # Inner framed text box so terminal newcomers clearly see where their words go.
    box_w = max(8, left_w - 2)
    remaining = max(1, height - len(left_rows))
    box_h = min(max(3, remaining - 3), 6) if remaining >= 5 else max(1, remaining - 1)
    inner_w = max(4, box_w - 2)
    inner_h = max(1, box_h - 2) if box_h >= 3 else box_h
    box_bg = palette.panel if color_mode != "none" else bg

    box_inner: list[list[Cell]] = []
    if not state.text_draft:
        placeholder_lines = _wrap_paragraphs(spec.placeholder, max(6, inner_w - 2))
        for r_idx in range(inner_h):
            text = f" {placeholder_lines[r_idx]}" if r_idx < len(placeholder_lines) else ""
            row = _text_row(text, inner_w, palette.muted, box_bg)
            if r_idx == 0:
                if color_mode == "none":
                    _put(row, 1, "_", palette.foreground, box_bg)
                elif inner_w > 1:
                    row[1] = Cell(row[1].char, palette.background, palette.accent)
            box_inner.append(row)
    else:
        wrapped, cur_row, cur_col = _wrap_with_cursor(state.text_draft, state.cursor, inner_w - 1)
        start = _window_start(cur_row, inner_h, len(wrapped))
        for r_idx in range(inner_h):
            src_idx = start + r_idx
            line_text = wrapped[src_idx] if src_idx < len(wrapped) else ""
            row = _text_row(f" {line_text}", inner_w, palette.foreground, box_bg)
            if src_idx == cur_row:
                col_at = min(inner_w - 1, 1 + cur_col)
                if color_mode == "none":
                    if cur_col >= len(line_text):
                        row[col_at] = Cell("_", palette.foreground, box_bg)
                else:
                    under = row[col_at].char
                    row[col_at] = Cell(under, palette.background, palette.accent)
            box_inner.append(row)

    if box_h >= 3 and left_w >= 12:
        framed_box = _framed_rows(box_inner, box_w, box_h, palette, color_mode)
        for f_row in framed_box:
            if len(left_rows) < height:
                padded = [
                    Cell(" ", palette.foreground, bg),
                    *f_row,
                    Cell(" ", palette.foreground, bg),
                ]
                left_rows.append(padded[:left_w])
    else:
        for b_row in box_inner:
            if len(left_rows) < height:
                left_rows.append((b_row + [Cell(" ", palette.foreground, bg)] * left_w)[:left_w])

    if len(left_rows) < height - 2:
        left_rows.append(_blank(left_w, palette))
    tip = (
        f"Tip: Leave blank and press Enter for '{spec.optional_skip_label}'."
        if not state.text_draft.strip() and spec.optional_skip_label
        else "Tip: ←/→ moves cursor, Backspace edits, Enter continues."
    )
    for tip_line in _wrap_paragraphs(tip, max(10, left_w - 2))[:2]:
        if len(left_rows) < height:
            left_rows.append(_text_row(f" {tip_line}", left_w, palette.muted, bg))

    while len(left_rows) < height:
        left_rows.append(_blank(left_w, palette))

    # Right panel: plain-English explanation + inspiring examples.
    right_rows: list[list[Cell]] = []
    if right_w > 0:
        for c_line in _wrap_paragraphs(spec.card_title, max(10, right_w - 2))[:2]:
            if len(right_rows) < height:
                right_rows.append(_text_row(f" {c_line}", right_w, palette.accent, bg))
        if len(right_rows) < height:
            right_rows.append(_blank(right_w, palette))
        for line in _wrap_paragraphs(spec.card_intro, max(10, right_w - 2)):
            if len(right_rows) < height - 2:
                right_rows.append(_text_row(f" {line}", right_w, palette.foreground, bg))
        if len(right_rows) < height - 2:
            right_rows.append(_blank(right_w, palette))
        if spec.examples and len(right_rows) < height - 1:
            right_rows.append(_text_row(" EXAMPLES YOU CAN TRY", right_w, palette.accent, bg))
        for example in spec.examples:
            for idx, line in enumerate(_wrap_paragraphs(example, max(10, right_w - 4))):
                if len(right_rows) < height:
                    prefix = " • " if idx == 0 else "   "
                    right_rows.append(_text_row(f"{prefix}{line}", right_w, palette.muted, bg))
        while len(right_rows) < height:
            right_rows.append(_blank(right_w, palette))

    return left_rows[:height], right_rows[:height]


def _compose_preview_body(
    state: CommissionState,
    width: int,
    height: int,
    palette: Palette,
) -> list[list[Cell]]:
    """Render the scrollable generated prompt preview inside the themed frame."""
    bg = palette.background
    if height <= 0:
        return []
    prompt_lines = rendered_prompt(state).splitlines() or [""]
    avail = max(1, height - 1)
    state.preview_scroll = max(0, min(state.preview_scroll, max(0, len(prompt_lines) - avail)))
    start = state.preview_scroll
    end = min(len(prompt_lines), start + avail)
    heading = (
        f" GENERATED PROMPT PREVIEW · lines {start + 1}-{end} of {len(prompt_lines)} "
        "· [C] Copy  [S] Save  [Esc] Back"
    )
    rows = [_text_row(heading, width, palette.accent, bg)]
    for raw in prompt_lines[start:end]:
        fg = (
            palette.accent
            if raw.startswith(("# ", "## "))
            else (palette.muted if raw.startswith("#") else palette.foreground)
        )
        rows.append(_text_row(f" {raw}", width, fg, bg))
    while len(rows) < height:
        rows.append(_blank(width, palette))
    return rows[:height]


def compose_commission(
    state: CommissionState,
    width: int,
    height: int,
    palette: Palette,
    *,
    color_mode: str = "truecolor",
    hits: list[_Hit] | None = None,
) -> list[list[Cell]]:
    """Compose an exact `height` by `width` themed frame for the commission wizard.

    Args:
        state: Active commission wizard state.
        width: Terminal columns.
        height: Terminal rows.
        palette: Active palette (looks up theme chrome automatically by name).
        color_mode: ``truecolor``, ``256``, or ``none``.
        hits: Optional list populated with 1-based terminal row click targets.

    Returns:
        A `height` by `width` grid of `Cell` items.
    """
    width, height = max(1, width), max(1, height)
    if state.show_help:
        if height < 2:
            guide, state.help_scroll = _commission_help_frame(
                width, height, palette, color_mode, state.help_scroll
            )
            return guide
        if hits is not None:
            hits.extend(
                (height, start, end, ("key", button.key))
                for start, end, button in commission_action_bar(state, width, color_mode)
            )
        guide, state.help_scroll = _commission_help_frame(
            width, height - 1, palette, color_mode, state.help_scroll
        )
        return [*guide, _paint_action_row(state, width, palette, color_mode)]

    has_note = bool(state.note)
    if height <= 1:
        header_h, note_rows, hint = 0, 0, 0
    else:
        spare = height - 1
        hint = 1 if spare >= 1 else 0
        spare -= hint
        header_h = 3 if spare >= 10 else (1 if spare >= 1 else 0)
        spare -= header_h
        note_rows = 1 if has_note and spare >= 1 else 0

    rows: list[list[Cell]] = []
    if header_h:
        rows.extend(_commission_header(state, width, header_h, palette, color_mode, hits))

    body_h = max(0, height - header_h - note_rows - hint)
    split = state.step != "preview" and width >= 72 and body_h >= 7
    framed = body_h >= 5 and width >= 24

    if state.step == "preview":
        inner_w = width - 2 if framed else width
        inner_h = body_h - 2 if framed else body_h
        preview_rows = _compose_preview_body(state, inner_w, inner_h, palette)
        rows.extend(
            _framed_rows(preview_rows, width, body_h, palette, color_mode)
            if framed
            else preview_rows
        )
    elif split:
        left_outer = max(36, (width * 11) // 20)
        right_outer = width - left_outer
        inner_h = body_h - 2
        left_inner_w = left_outer - 2
        right_inner_w = right_outer - 2
        local_hits: list[_Hit] = []
        if state.step in _TEXT_STEPS:
            left_body, right_body = _compose_text_panels(
                state, left_inner_w, right_inner_w, inner_h, palette, color_mode
            )
        else:
            left_body, right_body = _compose_choice_panels(
                state, left_inner_w, right_inner_w, inner_h, palette, color_mode, local_hits
            )
        body_top = len(rows) + 1
        if hits is not None:
            for r_off, start, end, target in local_hits:
                if r_off < inner_h:
                    hits.append(
                        (body_top + r_off + 1, start + 1, min(end + 1, left_outer - 1), target)
                    )
        left_framed = _framed_rows(left_body, left_outer, body_h, palette, color_mode)
        right_framed = _framed_rows(right_body, right_outer, body_h, palette, color_mode)
        rows.extend(l_row + r_row for l_row, r_row in zip(left_framed, right_framed, strict=True))
    elif body_h > 0:
        inner_w = width - 2 if framed else width
        inner_h = body_h - 2 if framed else body_h
        local_hits = []
        if state.step in _TEXT_STEPS:
            left_body, right_body = _compose_text_panels(
                state, inner_w, inner_w, inner_h, palette, color_mode
            )
            # Append a compact example line at the bottom when space allows on narrow screens.
            spec = _TEXT_SPECS[state.step]
            if spec.examples and inner_h >= 7:
                ex = f" Example: {spec.examples[0]}"
                left_body[-1] = _text_row(ex, inner_w, palette.muted, palette.background)
        else:
            left_body, _ = _compose_choice_panels(
                state, inner_w, 0, inner_h, palette, color_mode, local_hits
            )
        body_top = len(rows) + (1 if framed else 0)
        if hits is not None:
            shift = 1 if framed else 0
            limit = width - shift
            for r_off, start, end, target in local_hits:
                if r_off < inner_h:
                    hits.append(
                        (body_top + r_off + 1, start + shift, min(end + shift, limit), target)
                    )
        rows.extend(
            _framed_rows(left_body, width, body_h, palette, color_mode) if framed else left_body
        )

    while len(rows) < height - note_rows - hint:
        rows.append(_blank(width, palette))
    if note_rows:
        rows.append(_text_row(f" {state.note}", width, palette.warning, palette.background))
    if hint:
        rows.append(_paint_action_row(state, width, palette, color_mode))
        if hits is not None:
            hits.extend(
                (height, start, end, ("key", button.key))
                for start, end, button in commission_action_bar(state, width, color_mode)
            )
    pad = _blank(width, palette)
    rows = rows[:height]
    rows.extend(pad for _ in range(height - len(rows)))
    return rows


def _mouse_commission_key(
    event: str | MouseEvent,
    hits: Sequence[_Hit],
    state: CommissionState,
) -> str | None:
    """Translate an SGR mouse press or scroll-wheel tick into a commission action."""
    if not isinstance(event, MouseEvent):
        return event
    if event.pressed and event.button in (_WHEEL_UP, _WHEEL_DOWN):
        return "up" if event.button == _WHEEL_UP else "down"
    if not event.primary_click:
        return None
    col = event.col - 1
    target = next(
        (target for row, start, end, target in hits if row == event.row and start <= col < end),
        None,
    )
    if target is None:
        return None
    kind, value = target
    if kind == "key":
        return str(value)
    if kind == "step":
        _jump_to_step_index(state, int(value))
        return None
    if kind == "option":
        options = _visible_choices(state)
        idx = int(value)
        if options and state.focus % len(options) == idx:
            return "enter"
        state.focus = idx
        return None
    return None


def run_commission(
    root: Path,
    palette: Palette,
    color_mode: str,
    *,
    input_stream: object | None = None,
    output_stream: object | None = None,
    on_theme: Callable[[], Palette] | None = None,
    pause_on_finish: bool = False,
    manage_tty: bool = True,
) -> int:
    """Run the interactive themed commission wizard on an alternate-screen TTY.

    Args:
        root: Repository or installed data root holding `prompts/school.md` and docs.
        palette: Active palette (used for colors and theme chrome).
        color_mode: ``truecolor``, ``256``, or ``none``.
        input_stream: Optional TTY input stream (defaults to ``sys.stdin``).
        output_stream: Optional TTY output stream (defaults to ``sys.stdout``).
        on_theme: Optional theme-advance callback supplied by `run_library` so theme
            switches stay synchronized with the library.
        pause_on_finish: Whether returning exits back to the library instead of shell.
        manage_tty: Enter/leave raw alternate screen here; `run_library` passes False
            when its own `_TTY` is already active.

    Returns:
        Zero on completion or clean cancel.
    """
    source = input_stream or sys.stdin
    target = output_stream or sys.stdout
    state = new_commission_state(root, pause_on_finish=pause_on_finish)
    themes = theme_cycle(palette)
    preferences_path = releases.data_root().parent / "library.json"

    def step_theme() -> None:
        nonlocal palette
        if on_theme is not None:
            palette = on_theme()
            state.note = describe(palette)
            return
        palette = next_theme(palette, themes)
        state.note = describe(palette)
        _save_standalone_theme(
            preferences_path, palette.name if find_theme(palette.name) is not None else ""
        )

    mouse = os.environ.get("TERM") != "dumb"
    term = _TTY(source, target, mouse=mouse) if manage_tty else None
    previous = signal.getsignal(signal.SIGTERM) if manage_tty else None
    decoder = KeyDecoder(mouse=mouse)
    hits: list[_Hit] = []
    printed_prompt = ""
    try:
        if manage_tty and term is not None:
            signal.signal(signal.SIGTERM, _on_sigterm)
            term.enter()
        active = True
        dirty = True
        last_size = (-1, -1)
        while active:
            width, height = _size(source.fileno())
            if dirty or (width, height) != last_size:
                hits.clear()
                frame = render_ansi(
                    compose_commission(
                        state,
                        width,
                        height,
                        palette,
                        color_mode=color_mode,
                        hits=hits,
                    ),
                    color_mode,
                )
                target.write(
                    SYNC_BEGIN.decode()
                    + "\x1b[H"
                    + _terminal_frame(frame)
                    + "\x1b[J"
                    + SYNC_END.decode()
                )
                target.flush()
                dirty = False
                last_size = (width, height)
            remaining = decoder.hold_remaining()
            timeout = 0.25 if remaining is None else min(0.25, remaining)
            readable, _, _ = select.select([source.fileno()], [], [], timeout)
            keys = decoder.feed(os.read(source.fileno(), 1024)) if readable else decoder.flush()
            for event in keys:
                key = _mouse_commission_key(event, hits, state)
                if key is None:
                    dirty = True
                    continue
                action = apply_commission_key(state, key)
                if action == "theme":
                    step_theme()
                elif action == "print_exit":
                    printed_prompt = rendered_prompt(state)
                    active = False
                    break
                elif action == "quit":
                    active = False
                    break
                dirty = True
    except _PlayerTerminatedError:
        pass
    finally:
        if manage_tty and term is not None:
            signal.signal(signal.SIGTERM, signal.SIG_IGN)
            try:
                term.leave()
            finally:
                signal.signal(signal.SIGTERM, previous)
    if printed_prompt:
        target.write(printed_prompt)
        if not printed_prompt.endswith("\n"):
            target.write("\n")
        target.write("\nCopy the prompt above, paste it into your agent, and send it.\n")
        target.flush()
    return 0


def _save_standalone_theme(preferences_path: Path, theme_name: str) -> None:
    """Persist a theme switch from standalone `cvm commission` without losing ratings."""
    import contextlib
    import json

    data: dict[str, object] = {"ratings": {}, "playlists": {}}
    with contextlib.suppress(OSError, ValueError, TypeError):
        loaded = json.loads(preferences_path.read_bytes())
        if isinstance(loaded, dict):
            data.update(loaded)
    if theme_name:
        data["theme"] = theme_name
    else:
        data.pop("theme", None)
    with contextlib.suppress(OSError):
        _atomic_write(preferences_path, json.dumps(data).encode())


def _resolve_standalone_palette(theme_arg: str | None) -> Palette:
    """Resolve the palette for standalone `cvm commission`, honoring saved library themes."""
    import json

    from clangor_visualis_machina.cli import _resolve_theme

    explicit = theme_arg or os.environ.get("AAV_THEME")
    if explicit:
        palette, *_ = _resolve_theme(explicit)
        return palette
    preferences_path = releases.data_root().parent / "library.json"
    try:
        saved_name = json.loads(preferences_path.read_bytes()).get("theme", "")
        saved = find_theme(saved_name) if isinstance(saved_name, str) else None
        if saved is not None:
            return saved.palette
    except (OSError, ValueError, TypeError, AttributeError):
        pass
    palette, *_ = _resolve_theme("omarchy")
    return palette


# ---------------------------------------------------------------------------
# Non-TTY / piped input fallback with explanatory plain-language guidance
# ---------------------------------------------------------------------------


def _choose(
    title: str,
    options: list[Choice],
    default: str = "",
    *,
    explanation: str = "",
    accept: Callable[[str], object] | None = None,
) -> str:
    """Read a numbered or searched menu selection when running without an interactive TTY."""
    print(f"\n{title}")
    if explanation:
        print(f"  {explanation}")
    visible = options
    while True:
        for index, choice in enumerate(visible[:9], 1):
            suffix = f" — {choice.summary}" if choice.summary else ""
            print(f"  {index}. {choice.label}{suffix}")
        if not visible:
            print("  No matches. Enter another search.")
        hint = f" · Enter for {default}" if default else ""
        query = input(
            f"Type a number (1-{min(9, max(1, len(visible)))}) or search keyword{hint}: "
        ).strip()
        if not query and default:
            return default
        if query.isascii() and query.isdigit() and 1 <= int(query) <= min(9, len(visible)):
            return visible[int(query) - 1].value
        if accept is not None and accept(query):
            return query
        visible = _rank(query, options)


def _short_text(label: str, *, explanation: str = "") -> str:
    """Read a single-line field in non-TTY mode with a clear character limit and hint."""
    if explanation:
        print(f"  {explanation}")
    text = input(f"{label} (up to {DIRECTION_LIMIT} characters): ").strip()
    if len(text) > DIRECTION_LIMIT:
        raise ValueError(f"{label} exceeds {DIRECTION_LIMIT} characters")
    return text


def _review_notes(works: list[Choice], title: str, *, explanation: str = "") -> str:
    """Collect optional per-album review notes in non-TTY mode."""
    previous = list(works)
    notes = []
    while previous:
        selection = _choose(
            title,
            [*previous, Choice("", "Continue")],
            default="Continue",
            explanation=explanation,
        )
        if selection in ("", "Continue"):
            break
        text = _short_text(
            f"{selection} review",
            explanation=(
                "Share what you liked or want changed from this album (or leave blank to skip)."
            ),
        )
        if text:
            notes.append(f"{selection}: {text.replace('|', '¦')}")
        previous = [work for work in previous if work.value != selection]
    return " | ".join(notes)


def _choose_model(catalog: CommissionCatalog, current: str = "") -> str:
    """Prompt for a model ID or automatic identification in non-TTY mode."""
    model = _choose(
        "Model ID · Credits the AI model in each track's liner notes",
        list(catalog.model_options[:-1]),
        default=current or "Agent identifies model",
        explanation=(
            "Press Enter if unsure so your AI assistant fills this in, or search/type "
            "provider/model."
        ),
        accept=_MODEL.fullmatch,
    )
    return "" if model == "Agent identifies model" else model


def _stream_wizard(root: Path, *, pause_on_finish: bool) -> None:
    """Run the line-oriented commission wizard for non-TTY / piped standard streams."""
    catalog = load_commission_catalog(root)

    def choose_band() -> tuple[str, str, str]:
        band = _choose(
            "1. Band",
            list(catalog.band_options),
            explanation="Pick an existing instrumental band, or choose '+ Invent a new band'.",
        )
        if band == "NEW":
            seed = _short_text(
                "New band starting idea (seed)",
                explanation=(
                    "A 'seed' is a 1-2 sentence starting spark: describe instruments, styles, "
                    "or mood (instrumental only — no vocals). Example: 'Nocturnal trio with "
                    "bass clarinet, vibraphone, and upright bass.'"
                ),
            )
            return f"NEW {catalog.next_band_id}", seed, "NEW"
        return band, "", catalog.house_group_for(band)

    def choose_group(for_band: str, default: str) -> tuple[str, str]:
        group = _choose(
            "2. Visual group",
            list(catalog.group_options_for(for_band)),
            default=default,
            explanation=(
                "Every track has an animated picture. Press Enter for the band's usual visual "
                "team, or pick/invent another."
            ),
        )
        if group == "NEW":
            seed = _short_text(
                "New visual team starting idea (seed)",
                explanation=(
                    "Describe colors, shapes, textures, or scenery for the animated visuals in "
                    "1-2 sentences. Example: 'Glowing tidepool creatures and ink ripples on "
                    "indigo water.'"
                ),
            )
            return f"NEW {catalog.next_group_id}", seed
        return group, ""

    def recording_reviews(band: str) -> str:
        return _review_notes(
            catalog.releases_by_band.get(band, []),
            "Review previous work (optional)",
            explanation=(
                "Press Enter to skip, or pick an earlier album to note what to keep or change."
            ),
        )

    def visual_reviews(group: str, album: str) -> str:
        works = [work for work in catalog.releases_by_group.get(group, []) if work.value < album]
        return _review_notes(
            works,
            "Previous visuals (optional)",
            explanation="Press Enter to skip, or pick an earlier visual album to leave feedback.",
        )

    band, band_seed, default_group = choose_band()
    group, group_seed = choose_group(band, default_group)
    scope = _choose(
        "3. Release format",
        list(catalog.scope_options),
        default="LP",
        explanation="Choose the size of the record (press Enter for a standard full-length LP).",
    )
    harness = _choose(
        "Target harness",
        list(catalog.harness_options),
        explanation=(
            "Pick the AI coding assistant where you will paste the finished prompt. "
            "Use a direct single-model app rather than an automatic model router."
        ),
    )
    model = _choose_model(catalog)
    album = catalog.next_album(band)
    direction = _short_text(
        "4. Musical direction (optional)",
        explanation=(
            "Suggest a mood, tempo, groove, or story in everyday words (for example: 'Warm "
            "late-night neo-soul groove with melodic basslines'), or press Enter while blank "
            "so the band decides. The band may ask to change an idea that doesn't fit."
        ),
    )
    reviews = recording_reviews(band)
    visual_direction = _short_text(
        "5. Visual direction (optional)",
        explanation=(
            "Suggest colors, lighting, shapes, or scenery for the animated pictures (for "
            "example: 'Deep ocean teals and warm amber lantern light'), or press Enter to let "
            "the artists decide."
        ),
    )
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
    template = (root / "prompts" / "school.md").read_text(encoding="utf-8")

    def edit(work: Commission) -> Commission:
        fields = [
            Choice("band", f"Band · {catalog.band_display(work.band, work.band_seed)}"),
            Choice(
                "group",
                f"Visual team · {catalog.group_display(work.visual_group, work.group_seed)}",
            ),
            Choice("scope", f"Release format · {work.scope}"),
            Choice("harness", f"AI assistant · {work.harness}"),
            Choice("model", f"AI model · {work.model or 'Filled in automatically by your AI'}"),
            Choice("direction", f"Musical direction · {work.direction or 'Band decides'}"),
            Choice("reviews", f"Previous work reviews · {work.reviews or 'None'}"),
            Choice(
                "visual_direction",
                f"Visual direction · {work.visual_direction or 'Visual team decides'}",
            ),
            Choice("visual_reviews", f"Previous visual reviews · {work.visual_reviews or 'None'}"),
        ]
        # The picker displays nine numbered items, so Enter provides the way back.
        field_name = _choose("Edit a response", fields, default="return to summary")
        match field_name:
            case "band":
                band, seed, _ = choose_band()
                album = catalog.next_album(band)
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
                group, seed = choose_group(work.band, default)
                if group != work.visual_group and work.visual_reviews:
                    print("Previous visual reviews were cleared because the visual group changed.")
                return replace(
                    work,
                    visual_group=group,
                    group_seed=seed,
                    visual_reviews=work.visual_reviews if group == work.visual_group else "",
                )
            case "scope":
                return replace(
                    work,
                    scope=_choose("Release format", list(catalog.scope_options), work.scope),
                )
            case "harness":
                return replace(
                    work,
                    harness=_choose("Target harness", list(catalog.harness_options), work.harness),
                )
            case "model":
                return replace(work, model=_choose_model(catalog, work.model))
            case "direction":
                return replace(
                    work,
                    direction=_short_text(
                        "Musical direction (blank clears)",
                        explanation=(
                            "Describe a mood, groove, or tempo, or leave blank so the band decides."
                        ),
                    ),
                )
            case "reviews":
                print("Replace previous work reviews. Choose Continue to end the replacement.")
                return replace(work, reviews=recording_reviews(work.band))
            case "visual_direction":
                return replace(
                    work,
                    visual_direction=_short_text(
                        "Visual direction (blank clears)",
                        explanation=(
                            "Describe colors, shapes, or scenery, or leave blank so the artists "
                            "decide."
                        ),
                    ),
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

        band_doc = catalog.bands.get(work.band, ({}, [], ""))[2]
        group_doc = catalog.groups.get(work.visual_group, ({}, [], ""))[2]
        memory = _memory(root, work.band, work.visual_group)
        prompt = build_prompt(template, work, band_doc, group_doc, memory)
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
    """Run the interactive commission wizard (themed TUI on TTYs, line prompts otherwise)."""
    from clangor_visualis_machina.cli import color_mode

    parser = argparse.ArgumentParser(prog="cvm commission", description=__doc__)
    parser.add_argument(
        "--root", type=Path, help="checkout with local public band and visual group docs"
    )
    parser.add_argument(
        "--theme",
        default=None,
        help="theme name (steampunk, psychedelic, botanical, plain, gaudy, dollhouse, or omarchy)",
    )
    parser.add_argument(
        "--no-color", action="store_true", help="use plain ASCII frames without ANSI colors"
    )
    args = parser.parse_args(argv)
    try:
        resolved_root = args.root or _root()
        if sys.stdin.isatty() and sys.stdout.isatty():
            palette = _resolve_standalone_palette(args.theme)
            mode = "none" if args.no_color else color_mode()
            return run_commission(
                resolved_root,
                palette,
                mode,
                pause_on_finish=pause_on_finish,
            )
        _stream_wizard(resolved_root, pause_on_finish=pause_on_finish)
    except (EOFError, KeyboardInterrupt):
        return 130
    except (OSError, KeyError, ValueError, PaletteError) as error:
        print(f"cvm commission: {error}", file=sys.stderr)
        return 2
    return 0


__all__ = [
    "Choice",
    "Commission",
    "CommissionCatalog",
    "CommissionState",
    "apply_commission_key",
    "build_prompt",
    "commission_action_bar",
    "compose_commission",
    "load_commission_catalog",
    "main",
    "new_commission_state",
    "rendered_prompt",
    "run_commission",
    "to_commission",
]
