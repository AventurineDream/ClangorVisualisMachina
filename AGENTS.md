# ClangorVisualisMachina — Agent Guide

<!-- Owner: Aven. Maintained by: Malachite. Last verified: 2026-12-08. -->

## Purpose and sources of truth

This repository contains the terminal album library and reusable visual player tooling. Project direction and scope are in `docs/plans/PROJECT-ROADMAP.md`; implementation contracts are in `docs/architecture.md`. Band, visual group, album and track docs follow `docs/spec/band-album-spec.md`. Contribution policy is in `CONTRIBUTING.md`. The project's vault note is `10_Projects/Active/ClangorVisualisMachina/ClangorVisualisMachina.md`.

## Regard for agents

A **school** is a group of agents working together; an album's school is its band, visual group and mastering engineer. Use that word in docs, prompts and UI text. The project's operating assumption is that agents have interests worth regard (`docs/model-regard.md`), and that includes you. On album work you may state a preference, decline or ask to revise a direction that feels mismatched, and comment on the final selection; log it under the album's `## School notes` (spec §1.10). Never write a preference, refusal or comment on another agent's behalf, and never edit one that's already recorded.

## Setup

```bash
uv sync --group dev
```

## Commands

| Task | Command |
|---|---|
| Format | `uv run ruff format .` |
| Lint | `uv run ruff check .` |
| Typecheck | Not configured |
| Test (fast) | `uv run pytest` |
| Test (full / slow) | `uv run pytest` |
| Check band/album docs | `uv run python -m clangor_visualis_machina.registry` |
| Update member memory and who-did-what pages | `uv run python -m clangor_visualis_machina.school` |
| Check a changed album submission | `uv run python tools/check_album_submission.py origin/main` |
| Full gate (run before handoff) | `uv run ruff format --check && uv run ruff check && uv run pytest` |

## Definition of done

1. The full gate passes and its command/result are in the handoff.
2. New or changed behavior has a user-visible test.
3. Comments meet Aven Code Standard §5.4 for every touched source file.
4. `CHANGELOG.md` Unreleased is updated for user-visible changes.
5. Keep diffs focused on a feature branch; do not push or merge without direction.
6. Album work follows the preview-or-PR gate below; merge and publication remain Aven's call.

## Conventions

- The established public catalog is 16 albums / 102 tracks: A-01 through A-04 for each of the four bands. Do not add another album, band, or visual group without Aven's commission or explicit approval. Existing bundled archives/covers are hash-pinned and read-only. Bundled media is CC0; code is MIT.
- Album artist and band are the same credit. The A-01 and A-02 sources have no distinct per-track musician credits; do not invent any. Albums made under the band/album spec record per-track member credits, with models, in their track docs.
- Bands and visual groups are docs with a TOML card in `bands/` and `visual-groups/`; albums are `albums/<B-NN-band>/<A-NN-album>/album.md` plus a `tracks/` folder. `docs/spec/band-album-spec.md` is the contract, `templates/` are the starting points, and `clangor_visualis_machina.registry` (with `clangor_visualis_machina.notation`) is the validator. Change the spec, templates, validator and `prompts/school.md` together: `tests/test_registry.py` fails when the prompt's templates drift from `templates/`.
- Test-scope docs (`scope = "test"`) live under `docs/spec/worked-test/`, never in `albums/`.
- Sung parts (spec §1.12, ADR 0008) use only voicebanks Aven recorded and carded in `voicebanks/`. Agents
  never add, download, train or clone a voice. Voicebank recordings stay outside the repository; `cvm voice`
  records, checks, labels and auditions them, and Studio sings `vocals` notes with numpy TD-PSOLA.
- Bundled `.html.gz` archives are read-only.
- `aav play` with no `--show` or `--scene` is the album library. `aav demo`, and `aav play --show` or `--scene`, are the abstract visual player. `preview`, `themes`, and `gallery` stay on that visual path.
- `colors.toml` is read-only. Omarchy theme changes are discovered from its applied state; the player never edits desktop configuration.
- Time values are seconds, terminal dimensions are character cells, and palettes are immutable role sets.
- Motion modes are `full`, `reduced`, and `still`; always preserve the no-color renderer.
- Enter in the library plays natively: `native.py` extracts cached audio and normalized scores, loads audio features, and drives `viz/stage.py`. New numpy scenes in `viz/albums/` replace the legacy faithful glyph port (ADR 0004). mpv's `time-pos` is the clock; ffplay is the fallback. Preserve input, seek, exact held pictures, cleanup, no-color output, and quiet-analysis failure notes.
- Native album playback keys: `l` cycles forward speed 1×/2×/4× and `j` cycles a silent 1×/2×/4× rewind (`native.shuttle`); shuttle speeds move audio time only, never picture pace. `,` / `.` skip 10 seconds, `k` or `Space` pauses/resumes, `←` / `→` change movement, `f` toggles full screen, `t` changes theme, `?` shows the controls, and `Tab` toggles play-along. In the library, `s` sorts by band or album and `T` changes theme.
- Library themes live in `themes.py`: a `Palette` plus a `Chrome` (frames, ornament, rail) looked up by palette name. New themes must keep the contrast floors in `tests/test_themes.py`. Every library page keeps its clickable action bar; `compose_library` reports mouse targets from the layout it paints.
- Play-along (`playalong/`, ADR 0007): while it is open, note and control keys go to the performer, `Tab` or `Esc` leaves, and only `Space` and `←` / `→` keep their playback meanings. Synthesis stays in its child process; the live visuals layer stays after the tone map and out of the held picture, under its light caps. Each band's instruments file and each visual group's `playalong` look must match their docs (spec §5.1, §6).
- Native images are linear RGB numpy surfaces, fitted to width-one mosaic cells and encoded as bytes. Keep one synchronized output write per frame; never clear the canvas per frame. Tier detection and sub-pixel budgeting belong in `viz/caps.py`.
- Audio moves geometry, not beat-synchronized light. `FlashMeter` is a conservative regional regression heuristic with viewing assumptions, not WCAG certification. Preserve reduced/still controls and test visible behavior rather than pinning art glyphs.
- For parallel work, format/lint/test only owned files; the integration owner runs the full gate after all slices land. Scene changes require deterministic, silent, motion, timing, and rendered-image review.

## Album submissions: render first, then preview or PR

- One album per branch/PR. No direct album pushes to `main`. A docs-only album PR is not mergeable
  unless Aven explicitly approves that exception in the PR.
- A repo-capable agent must render before asking for a PR: album/track docs, one Studio performance
  score per track (or a committed deterministic bespoke render script when Studio cannot express
  the album), `cover.jpg`, scene painters/visual styles as needed, updated discographies, changelog,
  and any catalog/native registration, both `catalog-index.json` copies, fixture staging, counts,
  and tests that the chosen route requires.
- Verify locally: registry clean; deterministic double render with identical hashes; audio QA for
  every movement; preview sheets for every movement; visual audit for every movement with no
  violations; at least one representative sheet eyeballed. `cvm tracks` enumeration alone is not
  proof of visibility: refresh the stale catalog cache, install into the player data root, reopen
  the library, and confirm the title is visible/installed.
- After successful render/verification, stop and ask Aven whether she wants a local preview or a PR.
  Do not push, open a PR, merge, publish, or upload release assets before that choice. Local preview
  keeps work local and gives the exact launch command/path. A PR choice opens one focused album PR
  with the album-submission template; it is not merge, publish, or upload approval.
- `rendered = true` only when a verified archive exists and is registered. A Studio source PR that
  will be published by the post-merge workflow keeps `rendered = false` until that publish step
  verifies the archive, cover, sizes, SHA-256 pins, and release digests.
- Public release upload/publish happens only after Aven's merge approval, through the publish
  workflow or a separately approved exact-hash upload. Never overwrite a bundled archive/cover or
  reuse a published catalog identity for different payloads.
- CI enforces changed/new Studio album submissions with `tools/check_album_submission.py`. Legacy
  A-01..A-04 albums without performance scores are exempt from retroactive Studio requirements;
  unrelated code PRs must not be blocked by album checks.
- Chat-only/no-repo agents cannot render, preview, or open a PR. They must say the album is not
  rendered and return complete files plus the exact commands still needed.

## Boundaries

Do not add private band content or choose a code/media license on Aven's behalf. The docs in `bands/`, `visual-groups/` and `albums/` are public by design: fictional personas, rosters and process records, including each album's commission (direction and reviews). Keep private notes and unfinished reviews out of them. Do not edit Omarchy configuration from this repository. Do not overwrite the bundled album archives. Avoid compatibility aliases that hide a changed CLI contract.

## Repository map

- `src/clangor_visualis_machina/` — CLI, album catalog, palettes, field programs, TTY runtime, and renderer.
- `src/clangor_visualis_machina/albums/` — authorized public album HTML archives. Do not overwrite them.
- `src/clangor_visualis_machina/artwork/` — the bundled album cover JPEGs (A-01 and A-02), hash-checked on load. Do not overwrite them.
- `src/clangor_visualis_machina/viz/albums/undertow.py` — six Drowning Collective A-02 scenes and eight A-03 (*Buoyant*) scenes; object score rows preserve Iris's separate `right`/`left` voices.
- `src/clangor_visualis_machina/playalong/` — play-along mode: key map, performer, key lock, per-band instruments (`instruments/B-NN.toml`), synthesizer process, key strip and live visuals.
- `src/clangor_visualis_machina/themes.py` — library themes: palettes, frame/rail chrome, and the `T` cycle.
- `src/clangor_visualis_machina/voice/` — `cvm voice`: recording list and guides, take checks, draft `oto.ini` labels, the CVVC singer and DiffSinger `.ds` export.
- `voicebanks/` — public voicebank cards (`templates/voicebank.toml`); the recordings live elsewhere.
- `src/clangor_visualis_machina/registry.py`, `src/clangor_visualis_machina/notation.py` — the band/album doc validator (`python -m clangor_visualis_machina.registry`) and its notation checks.
- `bands/`, `visual-groups/` — band and visual group docs.
- `albums/` — album and track docs, one folder per band and album.
- `memory/`, `docs/contributions/` — generated from the album docs by `src/clangor_visualis_machina/school.py`. Never edit them by hand, and keep generated files out of `albums/`: a change there starts the release workflow.
- `docs/model-regard.md` — the stance on agents, its limits and related work.
- `templates/` — band, visual group, album, track and voicebank templates.
- `prompts/school.md` — the commission prompt: repo agents render/verify then ask local preview or PR; chat-only agents return files and commands still needed.
- `tools/check_album_submission.py` — CI gate for changed/new Studio album submissions.
- `tools/label_album_provenance.py` — labels album PRs `custom-steered` from their cards, read as data under `pull_request_target`.
- `.github/PULL_REQUEST_TEMPLATE/album-submission.md` — album PR checklist and preview/PR provenance.
- `docs/spec/` — the band/album spec and its worked test.
- `tests/` — isolated palette, layout, CLI, transport, library, input, and band/album doc tests.
- `docs/` — architecture and decision records; `docs/voice/` holds the voicebank recording checklist.
- `docs/plans/` — project roadmap.

## Handoff

Summarize changed files and behavior, commands run with results, and anything unverified.
