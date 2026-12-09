# ClangorVisualisMachina

A terminal album library and visual player, with multiple palettes and live Omarchy theme sync.


## Album downloads

Browse the release catalog with `cvm`. Press `I` to see available albums,
`A` to install the highlighted release, and `R` to remove it. CVM downloads
the archive and cover from GitHub Releases and verifies their sizes and
SHA-256 checksums before publishing the install. Installed albums work offline.
Removing a release frees its media without deleting ratings or playlists.

The files live under `$XDG_DATA_HOME/clangor-visualis-machina/albums` with
`~/.local/share` as the fallback. The cached catalog is stored under
`$XDG_CACHE_HOME/clangor-visualis-machina` or `~/.cache`. The current bundled
index lets a fresh offline install browse catalog metadata.

To run the archive fidelity checks locally, stage the fixtures once and then
use the standard test command:

```sh
uv run python tools/stage_album_fixtures.py /tmp/cvm-album-fixtures
CVM_TEST_ALBUMS=/tmp/cvm-album-fixtures uv run pytest
```

## Status

Active — album library plus the abstract visual player. Sixteen albums are bundled in this local working tree: the eight established A-01/A-02 players plus four procedurally rendered A-03 albums (Coupon Seance's *More Room to Move*, Drowning Collective's *Buoyant*, Nurse Log's *Sunlight in the Rot* and Quiet Machinery's *Rooms That Keep Time*) and the four A-04 albums (Coupon Seance's *Antiphons for Heavy Shoes*, Drowning Collective's *Lanterns Under Load*, Nurse Log's *Low Water Ward*, and Quiet Machinery's *Soft Ground Overhead*). The A-03 and A-04 covers are agent-proposed; merge remains publication and cover approval. Code is MIT-licensed; bundled albums are CC0 (see License).

## Quick start

```bash
uv sync --group dev
uv run cvm
uv run cvm tracks
uv run cvm demo
```

Run `cvm` to launch the album library. With no `--show` or `--scene`, it opens the interactive TTY album library with the 2-color Trumpet Mushroom header icon. Enter plays a movement with a numpy-painted, audio-reactive mosaic scene. Playback needs `mpv` (preferred; its media position is the clock) or `ffplay`. `ffmpeg` enables cached audio analysis; without it, audio still plays and the transport explicitly reports quiet visuals.

To use `watch music` after installing `cvm` on your PATH, load the optional
function in your shell:

| Shell | Command |
| --- | --- |
| Bash | `source <(cvm shell-init bash)` |
| Zsh | `source <(cvm shell-init zsh)` |
| Fish | `cvm shell-init fish \| source` |

The function sends `watch music` arguments to `cvm` and forwards other
arguments to the system `watch`. Add the applicable line to your shell
startup file to enable it in new shells.

`cvm demo` is the abstract visual player. `cvm play --show /path/to/show.toml` and `cvm play --scene garden` stay on that visual player too.

## Commands

| Task | Command |
|---|---|
| Build/install editable | `uv sync --group dev` |
| Run tests | `uv run pytest` |
| Lint | `uv run ruff check` |
| Format | `uv run ruff format .` |
| Check band/album docs | `uv run python -m clangor_visualis_machina.registry` |
| Full gate | `uv run ruff format --check && uv run ruff check && uv run pytest` |

### Library controls

Every page ends with a row of buttons for what you can do there (Play, Back,
Theme, Help, Quit, …). Click them, or press the key shown on each one. The mouse
works everywhere: click a band, album, or track to select it, click it again to
play or open it, and scroll with the wheel. `?` (or F1) shows every control, and
the first launch says hello with the essentials.

- `j` / `k` or `↑` / `↓`: scroll bands vertically on the left (or scroll tracks on the Album Page).
- `h` / `l` or `←` / `→`: scroll the highlighted band's albums horizontally in the middle and right third.
- `Tab`: toggle Album Details and full movement list.
- `Enter`: play the highlighted movement in the terminal.
- `a` / `r` (`A` / `R`): add (install) or remove (uninstall) the highlighted album from the library.
- `i`: view the list of albums available for installation.
- `b` / `v`: open the dedicated Band Page or Album Page.
- `C` names a new playlist. Press lowercase `p` on a track, choose a playlist with the
  arrow keys, then confirm with Enter.
- Uppercase `P` opens playlists. Highlight a playlist and press Enter to view it or
  `R` to rename it. Escape goes back. Playlists are saved across sessions.
- `/`: live search across bands, albums, descriptions, and tracks.
- `1`–`5` or `*`: leave or cycle a 1–5 star rating (`★☆☆☆☆`–`★★★★★`) on the highlighted album.
- `x`: shuffle all installed movements in the library.
- `s`: toggle sorting by band or album; the highlighted movement stays selected.
- `PgUp` / `PgDn`: move five rows at a time. `Home` / `End`: first or last item.
- `t` / `T`: next theme (see [Themes](#themes)).
- `?` or F1: help. `Esc`: close help or return to the main 3-column library view. `q`: leave the library.

### Themes

Press `T` in the library or while an album plays to step through the themes. Each
one changes the colors, frames, and headings of every page and the look of the
playback timeline. The choice is remembered with your ratings and playlists.

| Theme | Look | Timeline |
|---|---|---|
| steampunk | brass and copper on dark leather, double-line frames | `╞═══⚙───╡` with a gear playhead |
| psychedelic | blacklight violet, hot pink and cyan | rainbow `━━━◉╌╌╌` |
| botanical | forest greens with petal pink | `━━━❀┄┄┄` with a blossom playhead |
| plain | black and white, ASCII lines; suits any terminal or screen reader | `[===>---]` |
| gaudy | gold leaf on royal velvet, heavy frames | gold and pink striped `▰▰▰★▱▱▱` |
| dollhouse | Barbie pink (`#E0218A`) on tulle, a light theme | `━━━♥┄┄┄` |

After the last theme, `T` returns to the theme you launched with (Omarchy's live
colors by default). `cvm --theme dollhouse` starts in a theme, and so does
`AAV_THEME`; either one overrides the remembered choice. `cvm themes` lists them all.
Every theme keeps body text at 7:1 contrast or better and other text at 4.5:1.
`--no-color` keeps each theme's timeline glyphs and uses ASCII frames.

### Commission

Run `cvm commission` or press uppercase `N` in the library. Choose an existing
band and visual group or describe new ones, then choose the release format and
answer the optional direction and feedback questions. Type a name or keyword to
search a list, then pick its number. At the summary, press `e` to edit an answer
or Enter to copy the prompt. Paste it into your coding agent and send it. You
can also print or save the prompt.

### Album playback controls

- `Space` or `k`: pause or resume.
- `l`: play faster. Each tap cycles 1×, 2×, 4×, then back to 1×. mpv keeps the
  pitch; ffplay is restarted with a tempo filter.
- `j`: rewind. Each tap cycles 1×, 2×, 4× backwards. Rewind is silent: the
  timeline runs back and the audio resumes from there when you press `l` (or when
  the rewind reaches the start of the movement). The picture keeps its normal pace
  at every speed, so fast playback never makes it flash or move faster.
- `,` / `.`: skip back or ahead 10 seconds. Clicking the timeline jumps there.
- `←` / `→`: previous or next movement. `n` / `p` and `↑` / `↓` remain alternatives.
  Speed returns to 1× when the movement changes.
- `t`: next theme. `?`: show these controls over the picture; any key closes them.
- Click the state label to pause, or any key hint on the bottom row to use it.
- `m`: hold the picture (still) or let it move again. `cvm play --motion reduced` slows the picture to 0.22×, and `--motion still` starts held. Audio is unaffected.
- `f`: toggle full-screen visuals; the stage fills the terminal and hides the transport.
- `q` / `Esc`: back to the library.
- `g`: cycle octant, sextant, quadrant, half-block, braille, and ASCII mosaics.

`cvm tracks` prints the same catalog without a TTY, sorted by album artist, band, album title, then track number and title. Band is the album-artist credit. There are no separate per-track musician credits.

`cvm play --glyphs half` selects a tier; `--glyphs auto` (the default) honors
`AAV_GLYPHS`, otherwise selects octants for kitty, ASCII for Linux consoles/dumb
terminals, and half-blocks elsewhere. Font support varies: cycle with `g` if a
glyph is missing. Large canvases step down sampling resolution to bound work.
Playing targets 30 fps; paused or still pictures are held at 5 transport updates
per second. Slow frames are dropped rather than queued. Reduced motion uses
0.22× picture time and gentler reactivity. `--no-color` preserves geometry with
ordered monochrome dithering; cursor positioning remains necessary in the TTY.

See the [scene guide](docs/visuals.md) for all 49 movements and preview commands.
The regional flash meter is a conservative regression heuristic, not a
certification of flash safety; use reduced/still motion as needed.

### Visual player controls

- `Space`: play/pause; `←` / `→`: seek five seconds.
- `j` / `k`: previous/next visual program.
- `t`: cycle palette; `Shift-T`: open the visual theme gallery; `1`–`9`: select a built-in palette.
- `o`: read and apply the current Omarchy palette now.
- `m`: cycle full, reduced, and still motion. Reduced continues from the current picture at a slower rate. Still holds that picture and its program until a seek, chapter skip, or another motion mode. `[` / `]`: change playback rate.
- `?`: help; `Esc`: return to the stage without applying a gallery browse; `q`: quit.

### Theme and preview examples

```bash
uv run cvm themes
uv run cvm preview --theme phosphor --scene aperture --at 8 --width 96 --height 28
uv run cvm preview --theme newsprint --no-color
uv run cvm gallery --theme tungsten --width 80 --height 24
uv run cvm play --theme phosphor
```

Nine built-ins are included: tungsten, phosphor, broadcast, newsprint, signal, glacier, carbon, marigold, and void. `omarchy`, `sync`, and `system` load the active Omarchy theme read-only. If unavailable, playback falls back to tungsten. `AAV_THEME` sets the default; `--theme` overrides it. `NO_COLOR`, `TERM=dumb`, a terminal without advertised color, and `--no-color` disable color escapes. Interactive output still uses cursor/control sequences. Native scenes use album palettes; the active theme colors their transport text, and an accent from the album's cover or palette colors its rail and labels.

### App icon

The piano-camera icon set lives under `assets/icons/piano-camera-icons-final/`: the default orange-on-teal set plus eight color variants, each with a 1024 PNG, SVG masters, a full AppIcon.iconset, and a macOS .icns, plus a menu-bar template icon.

```bash
uv run cvm icons            # list the nine variants
uv run cvm icons pick red-orange   # save the choice and install it
uv run cvm icons install    # install the saved variant (or the default)
uv run cvm icons show       # saved variant and install state
uv run cvm menubar show     # show the 2-color trumpet mushroom menubar shortcut
uv run cvm menubar install  # install the menubar shortcut and trumpet mushroom icon
```

On Linux, `install` writes `~/.local/share/applications/clangor-visualis-machina.desktop` (which launches `cvm` in a terminal), `~/.local/share/applications/clangor-visualis-machina-menubar.desktop` (the menubar shortcut), and the chosen variant's iconset PNGs into `~/.local/share/icons/hicolor/` (plus the 2-color trumpet mushroom menu-bar icon as `clangor-visualis-machina-menubar` at 18/36/54 and scalable SVG), then refreshes the desktop and icon caches when their tools exist. Only files this app owns are written; no desktop or Omarchy configuration is edited. The choice is saved in `~/.config/clangor-visualis-machina/icons.toml`.

macOS has no app bundle in this repository, so `install` there reports the chosen variant's .icns path instead of installing; the picker still saves the choice. The menu-bar icon is a 2-color trumpet mushroom (`#e8a838` golden cap/stem and `#3b2314` umber hollow/gills) packaged in `clangor_visualis_machina.menubar`.

Run `cvm menubar tray` in a Linux desktop session to show the trumpet mushroom
in a StatusNotifier tray. After `cvm menubar install`, the **ClangorVisualisMachina
Menubar** desktop entry starts the same companion. Waybar needs its existing
`tray` module enabled. The app installs its own icon and desktop entry and
leaves Waybar and Omarchy settings to the user. Run `cvm menubar status` to
check registration and host availability. Click the icon to open CVM, or use
the tray host's secondary activation to stop it.

Color frames sample the field twice per cell. `cvm gallery` prints one stage frame for each built-in theme.

A show TOML file requires `title`, positive `duration` in seconds, and a non-empty list of `programs` (`garden`, `aperture`, `scan`, `tide`). Optional `detail` and integer `tempo` fields are shown in the player.

## Bands and albums

Every band, visual group, album and track is a Markdown doc with a TOML card, written to the [band and album spec](docs/spec/band-album-spec.md) from the [templates](templates/). `uv run python -m clangor_visualis_machina.registry` checks every doc in `bands/`, `visual-groups/` and `albums/` and prints `path:line: message` for each problem.

To make an album, fill in the Commission block at the top of [prompts/swarm.md](prompts/swarm.md), paste the band and visual group docs into it, and paste the whole file into any AI chat or agent. The reply holds every track doc and the album doc; save each at its `File:` path and run the validator. The [worked test](docs/spec/worked-test/README.md) shows one track per band made this way.

## Layout

- `src/clangor_visualis_machina/` — CLI, album catalog, palettes, abstract field programs, renderer, and TTY loop.
- `src/clangor_visualis_machina/albums/` — authorized public album HTML archives.
- `src/clangor_visualis_machina/artwork/` — the bundled A-01 and A-02 cover JPEGs, hash-checked on load.
- `src/clangor_visualis_machina/registry.py`, `notation.py` — the band/album doc validator and its notation checks.
- `bands/`, `visual-groups/`, `albums/` — band, visual group, album and track docs.
- `templates/`, `prompts/` — doc templates and the swarm prompt.
- `assets/icons/` — the piano-camera app icon set and the Omarchy themeable icon kit.
- `tests/` — isolated color, Omarchy, layout, clock, CLI, library, input, and band/album doc tests.
- `tools/` — the glyph-shape generator and the git pre-commit hook installer.
- `docs/` — architecture, decisions, the scene guide, and spikes.
- `docs/plans/` — project roadmap.

## Documentation

See [docs/README.md](docs/README.md) for the documentation map and [CONTRIBUTING.md](CONTRIBUTING.md) for the contribution policy. Project tracking: `10_Projects/Active/ClangorVisualisMachina/ClangorVisualisMachina.md` in the project's vault. Repository: <https://github.com/AventurineDream/ClangorVisualisMachina>.

## License

Code in this repository is licensed under the MIT License — see [LICENSE](LICENSE). The bundled albums (audio and album artwork) are dedicated to the public domain under CC0 — see [LICENSE-CC0](LICENSE-CC0). Material not bundled in this repository (source archives, stems, candidate artwork) is not covered by either.

## Public scope

The established public release scope is the four completed A-01 albums, Nurse Log A-02 under Aven's single-album approval, and the three A-02 albums authorized in ADR 0002. Coupon Seance A-03, *More Room to Move*, is additionally included in the current local player under Aven's direct 2026-11-28 instruction, and Drowning Collective A-03, *Buoyant*, under her 2026-11-29 instruction; their audio is procedurally rendered and their covers are agent-proposed. These local inclusions do not publish the albums: Aven's merge remains publication approval and cover confirmation. Source sessions, stems, and unrelated candidate artwork stay out of the bundle. The eight previously approved albums and the A-03 local additions use the established CC0 media license; code remains MIT. In-progress and private material stays out of this repository. The visual demo uses original abstract terminal fields only.
