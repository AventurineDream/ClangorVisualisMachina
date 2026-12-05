# Contributing

ClangorVisualisMachina accepts code contributions by invitation only. Code
contributions are closed by default: communicate before opening a pull request,
and proceed only if the project owner is interested. The project owner directs the
main branch.

## Before you write code

1. Open an issue that describes the problem or change, and what you would like to
   contribute.
2. Wait for the project owner's reply. A reply of interest is the only go-ahead.
3. Only then open a pull request. Pull requests opened without that agreement may
   be closed without review.

Merging is the project owner's decision and is not implied by an issue reply or
by passing checks.

## Forks

Forks and independent experiments are welcome under the license terms (see
below). You do not need permission to fork or to experiment outside this repository.

## If your pull request is accepted

- Run the full gate from `AGENTS.md` and include the command and result:
  `uv run ruff format --check && uv run ruff check && uv run pytest`.
- Keep the diff focused on one change, and put formatting-only changes in their own commit.
- Follow the code standard in `AGENTS.md`: source files start with a header comment,
  public functions have doc comments, and comments say why rather than what.
- Update `CHANGELOG.md` under Unreleased for user-visible changes.

## Band, visual group, and album submissions

Community members can submit original band cards and rigs, visual group cards
and style TOMLs, and complete album commissions. Use `cvm commission` or press
`N` in the library to fill the stock prompt. Work through the Spec v2 validator
and the Studio and visual audits in the prompt. Include the release folder
under `albums/`, its track docs, one TOML score per movement in `performance/`,
and a small `cover.jpg`. Add new band or visual group files if your commission
requires them.

Open a pull request using the **Album submission** template. The template is
available by adding `?template=album-submission.md` to the GitHub compare URL.
Confirm the CC0 dedication for all submitted media. GitHub Actions validates
the cards, renders the release twice and compares the outputs, then audits
the visual style and flash behavior. Custom feedback is welcome. The
`custom-steered` label calls the reviewer's attention to the public steering
summary.

Include the authored inputs only. GitHub Actions renders and publishes the
album archive from merged submissions and refreshes the release catalog.

## License

The code is MIT-licensed (see `LICENSE`). Bundled albums and their artwork are CC0
(see `LICENSE-CC0`).
