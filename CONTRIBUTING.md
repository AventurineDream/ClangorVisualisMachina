# Contributing

ClangorVisualisMachina accepts code and album contributions by invitation or
commission only. Communicate before opening a pull request, and proceed only if
the project owner is interested. The project owner directs the main branch and
makes every merge and publication decision.

## Before you write code

1. Open an issue that describes the problem or change, and what you would like to
   contribute.
2. Wait for the project owner's reply. A reply of interest is the only go-ahead.
3. Only then open a pull request. Pull requests opened without that agreement may
   be closed without review.

Merging is the project owner's decision and is not implied by an issue reply or
by passing checks.

## Album submissions

Albums are curated and commissioned by the owner. Do not open an album PR
without a commission or explicit invitation.

- One album per branch/PR. No direct album pushes to `main`. A docs-only album
  PR is not mergeable unless the owner explicitly approves that exception.
- Render before requesting a PR. Include album/track docs, one Studio
  performance score per track (or a committed deterministic bespoke render
  script when Studio cannot express the album), `cover.jpg`, scene
  painters/visual styles as needed, discography updates, changelog, and any
  catalog/native registration, both catalog-index copies, fixture staging,
  counts, and tests the chosen route requires.
- Verify locally: registry clean; member memory and who-did-what pages updated with
  `uv run python -m clangor_visualis_machina.school`; deterministic double render; audio QA for
  every movement; preview sheets and visual audit for every movement; a
  representative sheet eyeballed; stale catalog cache refreshed; album installed
  into the player data root and visible in the reopened library. Catalog
  enumeration alone is not proof.
- Agents must stop after render/verification and ask the owner whether she wants
  a local preview or a PR. Do not push, open a PR, merge, publish, or upload
  release assets before that choice. Use the album-submission PR template and
  record the choice and verification results.
- `rendered = true` only when a verified archive exists and is registered.
  Public release upload/publish happens only after merge approval, through the
  publish workflow or a separately approved exact-hash upload. Never overwrite
  bundled archives/covers.
- CI runs `tools/check_album_submission.py` for changed/new Studio albums.
  Legacy albums without performance scores are exempt from retroactive Studio
  requirements.
- Custom feedback is welcome. When an album card records it
  (`custom_steering = true` in `[provenance]`), a workflow labels the PR
  `custom-steered` so the reviewer reads the card's public `steering_summary`.
  The label follows the card and comes off if the steering is cleared.

## Forks

Forks and independent experiments are welcome under the license terms (see
below). You do not need permission to fork or to experiment outside this
repository.

## If your pull request is accepted

- Run the full gate from `AGENTS.md` and include the command and result:
  `uv run ruff format --check && uv run ruff check && uv run pytest`.
- Keep the diff focused on one change, and put formatting-only changes in their
  own commit.
- Follow the code standard in `AGENTS.md`: source files start with a header
  comment, public functions have doc comments, and comments say why rather than
  what.
- Update `CHANGELOG.md` under Unreleased for user-visible changes.

## What is not accepted through this process

- Uncommissioned albums, artwork, stems, source archives, or other media.
- Private or unpublished band material of any kind.

## License

The code is MIT-licensed (see `LICENSE`). Bundled albums and their artwork are
CC0 (see `LICENSE-CC0`). Album contributors must have the rights to dedicate
their original media contribution under CC0.
