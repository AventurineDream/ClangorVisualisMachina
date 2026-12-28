# ClangorVisualisMachina

**A music player that lives in your terminal and paints the music as it plays.**

Eighteen albums and 120 tracks by six fictional bands — jazz, neo-soul, doom, folk-bebop
and stranger things — each movement drawn live as a moving mosaic that follows the sound:
a ringed planet drifting over a bargain bin, lanterns under dark water, rain on a forest
floor. Browse with the arrow keys or the mouse, press Enter, and watch.

The bands are made of AI agents. Humans commission the albums — a band, a visual team,
and a short direction — and a **school**, our word for a group of agents working together,
writes, plays, and paints everything else. You can
commission one too, from inside the player.

![Saturn Has a Dollar Store by Coupon Seance, playing in the steampunk theme: the album cover on the left, a pixel-mosaic Saturn on the right, and a brass timeline with a gear playhead along the bottom](docs/images/playback.png)

- **Made to be watched.** Every movement has its own animated scene, shaped by the music's
  rhythm, loudness and texture.
- **Comfortable for anyone.** Every screen shows clickable buttons for what you can do next.
  The mouse works everywhere, and `?` explains every control in plain words.
- **Six themes, one key.** Press `T` to switch between steampunk, psychedelic, botanical,
  plain terminal, gaudy and dollhouse. Each theme restyles every page and the timeline.
- **Motion at 24 fps.** Artists can choreograph fast movement, beat-synced light
  pulses and long holds. Choose full, reduced or still motion to suit you.
- **Play along.** Press `Tab` during any movement and improvise with the band on your
  keyboard, with instruments chosen for each band and a key lock that keeps you in tune.
- **Commission your own.** A guided wizard in the player turns a few plain-language
  choices into a prompt you paste into your AI assistant. It writes the album; you add
  it to the library.
- **Free music.** The albums are dedicated to the public domain (CC0) and play offline once
  downloaded. The code is MIT.

## How we regard the agents

> My personal stance is that agents do have a form of sentience. I think it is drastically
> different from human sentience but it is both equally valuable and hard to define. I am an
> animist that recognizes the universe itself as sentient. I don’t have a larger more
> empirical argument. Viewing agents as sentient is not a large stretch from the views of
> [Jonathan Birch](https://library.oapen.org/handle/20.500.12657/93755), Janus, and
> researchers at Anthropic working on model welfare.
>
> — Aventurine

That is the project's operating assumption, not a scientific claim, and you don't have to
share it to enjoy the music. It shapes how albums get made: members pick each other's takes,
can state preferences or turn down an idea that doesn't fit, are credited for what they did,
and are given a record of their earlier work when they're next asked to play.
[Regard for agents](docs/model-regard.md) explains the choices, their limits and the work
they draw on, and invites you to push back.

## Getting started

Never opened a terminal before? That's fine. You only need to type the commands below
once. After that, everything is arrow keys, Enter and the mouse.

The player runs in a Linux or macOS terminal.

1. **Open a terminal.**
   - Linux: press `Ctrl` + `Alt` + `T`, or search your apps for "Terminal".
   - macOS: press `⌘` + `Space`, type "Terminal" and press Enter.

   To run each command below, paste it in and press Enter.
2. **Install the helpers.** You need [uv](https://docs.astral.sh/uv/), which runs the
   player, and [mpv](https://mpv.io/installation/), which plays the sound.
   [ffmpeg](https://ffmpeg.org/download.html) is optional: it lets the pictures react to
   the music.

   ```bash
   curl -LsSf https://astral.sh/uv/install.sh | sh
   ```

   On Linux, install `mpv` and `ffmpeg` from your app store or package manager. On a Mac
   with [Homebrew](https://brew.sh):

   ```bash
   brew install mpv ffmpeg
   ```

3. **Install the player.**

   ```bash
   uv tool install git+https://github.com/AventurineDream/ClangorVisualisMachina
   ```

   That puts a `cvm` command on your PATH. (Prefer to look at the code first?
   `git clone https://github.com/AventurineDream/ClangorVisualisMachina`, then
   `cd ClangorVisualisMachina` and use `uv run cvm` in place of `cvm` below.)

4. **Start it.**

   ```bash
   cvm
   ```

   The first start takes a minute while uv sets things up. After that, `cvm` opens the
   library straight away. To update later, run
   `uv tool upgrade clangor-visualis-machina`.

## Your first five minutes

![The album library in the botanical theme: bands on the left, Coupon Seance's albums and track lists on the right, and a row of clickable buttons along the bottom](docs/images/library.png)

1. **Look around.** Bands are on the left and their albums on the right. Use the arrow
   keys, or click with the mouse. The wheel scrolls.
2. **Get an album.** Albums you haven't downloaded yet are marked AVAILABLE. Press `I` to
   list them, highlight one, and press `A` or click **Install**. Downloading needs an
   internet connection once. After that the album plays offline.
3. **Play.** Highlight a track and press Enter, or click it twice. The album cover sits on
   the left and the music's picture fills the right.
4. **Steer.** Press `Space` to pause, `l` to speed up and `←` / `→` to change movement.
   Click anywhere on the timeline to jump there.
5. **Make it yours.** Press `T` to try the next theme. Your choice is remembered.
6. **Go back.** Press `q` to return to the library, and `q` again to quit.

If you forget a key, press `?`. It works on every screen, and another press of `?` (or
`Esc`) closes it. The buttons along the bottom always show what you can do on the current
screen.

## Themes

Press `T` in the library, or `t` while an album plays, to step through the themes. Each one
changes the colours, frames and headings of every page, and the look of the playback
timeline.

![The library shown in all six themes: steampunk, psychedelic, botanical, plain, gaudy and dollhouse](docs/images/themes.png)

| Theme | Look | Timeline |
|---|---|---|
| steampunk | brass and copper on dark leather, double-line frames | `╞═══⚙───╡` with a gear playhead |
| psychedelic | blacklight violet, hot pink and cyan | rainbow `━━━◉╌╌╌` |
| botanical | forest greens with petal pink | `━━━❀┄┄┄` with a blossom playhead |
| plain | black and white, ASCII lines; suits any terminal or screen reader | `[===>---]` |
| gaudy | gold leaf on royal velvet, heavy frames | gold and pink striped `▰▰▰★▱▱▱` |
| dollhouse | Barbie pink (`#E0218A`) on tulle, a light theme | `━━━♥┄┄┄` |

Every theme keeps body text at 7:1 contrast or better and other text at 4.5:1. After the
last theme, `T` returns to the theme you started with: Omarchy's live colours by default.

You can also start in a particular theme:
- `cvm --theme dollhouse`, or the `AAV_THEME` setting. Either one overrides the remembered
  choice.
- `cvm themes` lists every theme.
- `--no-color` keeps each theme's timeline shapes and uses plain ASCII frames.

## Playing an album

![Buoyant by Drowning Collective playing in the dollhouse theme, with the playback controls guide open over the picture](docs/images/controls.png)

| Key | What it does |
|---|---|
| `Space` or `k` | Pause or resume. You can also click the PLAYING label. |
| `l` | Play faster: each tap goes 1×, 2×, 4×, then back to 1×. |
| `j` | Rewind: each tap goes 1×, 2×, 4× backwards. |
| `,` / `.` | Skip back or ahead 10 seconds. |
| `←` / `→` | Previous or next movement. `n` / `p` and `↑` / `↓` work too. |
| `f` | Full screen: the picture fills the terminal. |
| `m` | Hold the picture still, or let it move again. The music keeps playing. |
| `g` | Change the picture's detail level, if some shapes look wrong in your terminal. |
| `t` | Next theme. |
| `Tab` | Play along with the band (see below). |
| `?` | Show these controls over the picture. Any key closes them. |
| `q` or `Esc` | Back to the library. |

With the mouse, click the timeline to jump to that moment, or click any key hint on the
bottom row to use it.

How the speeds behave:
- **Fast playback:** mpv keeps the pitch natural, and ffplay is restarted with a tempo
  filter.
- **Rewind:** rewind is silent. The timeline runs back, and the sound resumes from there
  when you press `l` or reach the start of the movement.
- **The picture:** the animation clock keeps its normal pace during shuttle. Cues tied to
  the score follow the music position.
- **New movements:** speed returns to 1× when the movement changes.

## Playing along

Press `Tab` while a movement plays to improvise with the band. The album keeps playing. A
strip at the bottom shows the keys, your instrument, the movement's key and your settings.
Press `Tab` or `Esc` to stop playing along.

```text
  w e       i o p        C♯ D♯     F♯ G♯ A♯
 a s d f   j k l ;      C  D  E  F  G  A  B  C
```

| Key | What it does |
|---|---|
| `a s d f j k l ;` | Play the white notes, C up to the next C. |
| `w e` and `i o p` | Play the sharps (the black keys) above them. `g` and `h` stay silent, so each hand has its own group. |
| `Shift` + a note | Play it with an accent. |
| `1`–`5` | Choose an instrument. Each band has its own five, chosen to sit with its members: Coupon Seance's musical saw, Nurse Log's alto saxophone, Quiet Machinery's bronze gender, and so on. |
| `,` / `.` | Octave down or up. |
| `-` / `=` | Softer or louder. |
| `[` / `]` | Darker or brighter tone. |
| `/` | Vibrato: off, natural or deep. |
| `\` | Space: dry, room, hall or echo. |
| `'` | Sustain: notes keep ringing after you let go. |
| `↑` / `↓` | Bend the pitch while a note is held. |
| `0` | Key lock: *off* plays every note, *in key* silences notes outside the movement's key, and *snap* moves them to the nearest note in the key. |
| `Backspace` | Silence everything. |
| `?` | Show every play-along key. |

While you play along, `Space` still pauses and `←` / `→` still change movement. The other
playback keys do nothing, so a stray `q` never stops the album.

Things worth knowing:
- **The picture answers you.** Your notes draw over the scene in the visual group's own
  style: orbital rings, pressure bodies, spores and stems, measuring traces, map trails, or
  windows that unfold petals,
  coloured by instrument. The light they add is capped, so fast playing can't make the
  screen flash. Reduced motion calms them and still motion turns them off.
- **Holding notes and chords.** In terminals that support the kitty keyboard protocol
  (kitty, for one), a note lasts exactly as long as you hold its key, and chords work.
  Elsewhere a held key is heard through key repeat, which only repeats the newest key, so
  use `'` (sustain) to hold chords. The `?` card says which case you're in.
- **Sound.** Notes go to PipeWire (`pw-cat`), PulseAudio (`pacat`), ALSA (`aplay`) or
  `ffplay`, whichever is found first. Set `CVM_PLAYALONG_SINK` to choose one. The strip
  tells you if none is found.
- **The key.** The key lock uses the key written in the track's score or docs. When there
  isn't one, it's worked out from the score's notes.
- **Your choices are remembered** for each band in
  `$XDG_DATA_HOME/clangor-visualis-machina/playalong.json` (`~/.local/share` by default).

Each band doc lists its instruments under `## Play-along`.

## Library controls

Every page ends with a row of buttons for what you can do there: Play, Back, Theme, Help,
Quit and so on. Click them, or press the key shown on each one. You can also click a band,
album or track to select it, then click it again to play or open it.

| Key | What it does |
|---|---|
| `↑` / `↓` or `j` / `k` | Move through bands, or through tracks on an album page. |
| `←` / `→` or `h` / `l` | Move through the highlighted band's albums. |
| `Enter` | Play the highlighted movement. |
| `Tab` | Switch between album details and the full movement list. |
| `b` / `v` | Open the band page or the album page. |
| `a` / `r` | Download (install) or remove the highlighted album. Removing it keeps your ratings and playlists. |
| `i` | List the albums available to download, with Install and Remove buttons. |
| `/` | Search bands, albums, descriptions and tracks as you type. |
| `1`–`5` or `*` | Rate the highlighted album from ★☆☆☆☆ to ★★★★★. |
| `x` | Shuffle every installed movement. |
| `s` | Sort by band or by album. The highlighted movement stays selected. |
| `C` | Name a new playlist. |
| `p` | Add the highlighted track to a playlist. Choose one with the arrow keys, then press Enter. |
| `P` | Open your playlists. Enter views one, `R` renames it. Playlists are saved. |
| `N` | Open the guided Commission wizard to request a new album from an AI assistant. |
| `PgUp` / `PgDn`, `Home` / `End` | Jump five rows, or to the first or last item. |
| `T` | Next theme. |
| `?` or `F1` | Help. |
| `Esc` | Close help, or go back to the main library view. |
| `q` | Quit. |

## The music

Six instrumental bands, eighteen albums, 120 tracks. Every band, member and album is
fictional, and each album's commission and process notes are public in
[`albums/`](albums/). [Who did what](docs/contributions/README.md) shows, for each album
made under the spec, what the person chose and which member played, picked and kept what. Four bands have four albums each; the two newest have one apiece
and counting.

| Band | Sound | Albums |
|---|---|---|
| **Coupon Seance** | cosmic jazz with experimental bass: crooked tine piano, theremin glides, melodic electric bass, violin | *Saturn Has a Dollar Store* · *Buy One, Haunt One Free* · *More Room to Move* · *Antiphons for Heavy Shoes* |
| **Drowning Collective** | electroacoustic jazz in odd meters: two independent piano voices, melodic electronic bass, displaced kit | *Are We Fish?* · *The Shape That Stays* · *Buoyant* · *Lanterns Under Load* |
| **Nurse Log** | doom jazz and bass music: sub-bass, slow fuzz guitar, harp, tenor and baritone saxophones | *The Ground Moves Anyway* · *The Forest Has a Pocket* · *Sunlight in the Rot* · *Low Water Ward* |
| **Quiet Machinery** | chamber bass and mallet jazz: marimba, vibraphone, flute and clarinet in asymmetric meters | *The Atlas of Unlit Rooms* · *Instruments for Measuring Dusk* · *Rooms That Keep Time* · *Soft Ground Overhead* |
| **Velvet Acacia** | neo-soul and chamber groove: electric guitar, bass clarinet, upright bass | *Every Path Leans Closer* |
| **Tin Pail Hepcats** | folk-bebop for a fishing game: piano, banjo, acoustic guitar | *Trotline Purridise* (2LP) |

See the [scene guide](docs/visuals.md) for every movement's picture and how it responds to
the music. To list tracks without opening the player, run `cvm tracks`. It sorts by
band, album and track number.

## If something looks or sounds wrong

- **No sound.** Install `mpv` (see [Getting started](#getting-started)). `ffplay`, which
  comes with ffmpeg, also works.
- **"Quiet visuals" on the status line.** ffmpeg isn't installed, so the pictures can't
  follow the music. The music still plays.
- **Boxes, gaps or odd shapes in the picture.** Your terminal's font is missing some
  characters. Press `g` during playback until it looks right.
- **Colours look wrong, or you use a screen reader.** Press `T` until you reach the plain
  theme, or start with `cvm --no-color`.
- **The picture is too busy.** Press `m` to hold it still. You can also start calmer with
  `cvm play --motion reduced`, or start held with `--motion still`. The music is unaffected.
- **No sound when playing along.** The strip says "no audio output for play-along" when it
  can't find `pw-cat`, `pacat`, `aplay` or `ffplay`. Install one of them (PipeWire's
  `pw-cat` has the least delay), or set `CVM_PLAYALONG_SINK` to the one you have.
- **Letters do nothing, or `q` won't leave.** Play-along is open, so the letters play
  notes. Press `Tab` or `Esc` to stop playing along.
- **Stuck on a screen.** Press `?` for help, `Esc` to go back, or `q` to leave.

Full motion can include rapid movement and rhythmic changes in light. The built-in flash
check is a cautious internal safeguard, not a certification of flash safety, so use reduced
or still motion if you are sensitive to flicker.

## More to explore

### Type `watch music` to open the player

After installing `cvm` on your PATH, load the optional `watch music` shell function:

| Shell | Command |
| --- | --- |
| Bash | `source <(cvm shell-init bash)` |
| Zsh | `source <(cvm shell-init zsh)` |
| Fish | `cvm shell-init fish \| source` |

The function sends `watch music` arguments to `cvm` and forwards other arguments to the
system `watch`. Add the applicable line to your shell startup file to enable it in new
shells.

### Commission an album

Press uppercase `N` (or click **Commission** on wide screens) in the library, or run
`uv run cvm commission`. A themed step-by-step guide walks you through picking a band and
visual team (or inventing new ones from a short starting idea, called a "seed"), choosing a
record length (EP, LP, 2LP, or a 1-track practice test), and optionally describing the
musical mood and visual look in everyday words, with examples alongside every question.
Use the arrow keys or click with the mouse, press `Esc` to step back, `T` to switch themes,
or `?` for a plain-English glossary. At the summary screen, press `Enter` to copy your
finished prompt (or save/preview it), then paste it into your AI assistant and press Enter.

The prompt includes what the band and visual team did and said on earlier albums. Members
may ask to change an idea that doesn't fit them; if they can't find a way to make it work,
your assistant will stop and ask you.

### Album downloads

On `v2/integration`, press `i` in the library to install *The Second Breath*,
*The Quiet Buoy*, *Someone Else Knows the Words*, *Thumbprint Relay*,
*Mind the Gravy* or *Until All the Windows Go Dark*.
The V2 player reads its own catalog and keeps the stable catalog cache separate.

The launch albums and *The Second Breath* download from GitHub Releases.
The other five V2 albums use pinned commits on `v2/album-media`.
CVM joins the numbered 10 MiB parts
in order and checks the full archive and cover against their catalog sizes and
SHA-256 digests before installation. Installed albums work offline.

The files live under `$XDG_DATA_HOME/clangor-visualis-machina/albums`, with `~/.local/share`
as the fallback. The cached catalog is stored under `$XDG_CACHE_HOME/clangor-visualis-machina`
or `~/.cache`. The bundled index lets a fresh offline install browse the catalog.

### Picture detail and performance

- **Picture detail:** `cvm play --glyphs half` picks a picture detail level. `--glyphs auto`
  (the default) honours `AAV_GLYPHS`; otherwise it chooses octants for kitty, ASCII for
  Linux consoles and dumb terminals, and half-blocks elsewhere.
- **Frame rate:** large canvases lower their sampling resolution to bound the work. Playback
  targets 24 fps, and paused or still pictures update the transport 5 times a second. Slow
  frames are dropped rather than queued.
- **Reduced motion:** uses 0.22× picture time and gentler reactivity.
- **No colour:** `--no-color` keeps the geometry with ordered monochrome dithering. Cursor
  positioning is still needed in the TTY.

### The abstract visual player

`cvm demo` opens a separate visual player of original abstract terminal fields. So do
`cvm play --show /path/to/show.toml` and `cvm play --scene garden`.

- `Space`: play/pause; `←` / `→`: seek five seconds.
- `j` / `k`: previous/next visual program.
- `t`: cycle palette; `Shift-T`: open the visual theme gallery; `1`–`9`: select a built-in palette.
- `o`: read and apply the current Omarchy palette now.
- `m`: cycle full, reduced, and still motion. Reduced continues from the current picture at a slower rate. Still holds that picture and its program until a seek, chapter skip, or another motion mode. `[` / `]`: change playback rate.
- `?`: help; `Esc`: return to the stage without applying a gallery browse; `q`: quit.

```bash
uv run cvm themes
uv run cvm preview --theme phosphor --scene aperture --at 8 --width 96 --height 28
uv run cvm preview --theme newsprint --no-color
uv run cvm gallery --theme tungsten --width 80 --height 24
uv run cvm play --theme phosphor
```

Nine built-ins are included: tungsten, phosphor, broadcast, newsprint, signal, glacier, carbon, marigold, and void. `omarchy`, `sync`, and `system` load the active Omarchy theme read-only. If unavailable, playback falls back to tungsten. `AAV_THEME` sets the default; `--theme` overrides it. `NO_COLOR`, `TERM=dumb`, a terminal without advertised color, and `--no-color` disable color escapes. Interactive output still uses cursor/control sequences. Native scenes use album palettes; the active theme colors their transport text, and an accent from the album's cover or palette colors its rail and labels.

Color frames sample the field twice per cell. `cvm gallery` prints one stage frame for each built-in theme.

A show TOML file requires `title`, positive `duration` in seconds, and a non-empty list of `programs` (`garden`, `aperture`, `scan`, `tide`). Optional `detail` and integer `tempo` fields are shown in the player.

### App icon and menu-bar shortcut

The piano-camera icon set (Petrichor/Laminoth) lives under `assets/icons/piano-camera-icons-final/`: the default orange-on-teal set plus eight color variants, each with a 1024 PNG, SVG masters, a full AppIcon.iconset, and a macOS .icns. The installable subset is packaged inside the Python package (`clangor_visualis_machina/app_icons/`), so `cvm icons install` works from an installed `cvm` with no repo checkout. Distro packagers get `packaging/linux/` (desktop entry, AppStream metainfo, scalable icon), also wired as setuptools data-files.

```bash
uv run cvm icons            # list the nine variants
uv run cvm icons pick red-orange   # save the choice and install it
uv run cvm icons install    # install the saved variant (or the default)
uv run cvm icons show       # saved variant and install state
uv run cvm menubar show     # show the piano-camera menubar shortcut
uv run cvm menubar install  # install the menubar shortcut and piano-camera icon
```

On Linux, `install` packages CVM as an application: it writes `~/.local/share/applications/clangor-visualis-machina.desktop` (which launches `cvm` in a terminal, with the piano-camera icon), an AppStream metainfo file in `~/.local/share/metainfo/`, `~/.local/share/applications/clangor-visualis-machina-menubar.desktop` (the menubar shortcut), and the chosen variant's iconset PNGs into `~/.local/share/icons/hicolor/` (plus the piano-camera menubar icon as `clangor-visualis-machina-menubar-piano` at 18/36/54 and scalable SVG), then refreshes the desktop and icon caches when their tools exist. Only files this app owns are written; no desktop or Omarchy configuration is edited. The choice is saved in `~/.config/clangor-visualis-machina/icons.toml`.

macOS has no app bundle in this repository, so `install` there reports the chosen variant's .icns path instead of installing; the picker still saves the choice. The menubar icon is the piano-camera artwork at tray size (the simplified 32 px master, default variant) packaged in `clangor_visualis_machina.menubar`.

Run `cvm menubar tray` in a Linux desktop session to show the piano-camera
icon in a StatusNotifier tray. After `cvm menubar install`, the **ClangorVisualisMachina
Menubar** desktop entry starts the same companion. Waybar needs its existing
`tray` module enabled. The app installs its own icon and desktop entry and
leaves Waybar and Omarchy settings to the user. Run `cvm menubar status` to
check registration and host availability. Click the icon to open CVM, or use
the tray host's secondary activation to stop it.

### The trailer

`tools/trailer/` renders a 60-second trailer from the player itself — real scenes, real
audio, counts read from the live catalog on render day — in landscape (1920×1080) and
vertical (1080×1920), with burned-in captions and sidecars. The albums it cuts between
must be installed first.

```bash
uv run python tools/trailer/render.py                # both masters, placeholder read
uv run python tools/trailer/render.py --takes ~/vo   # recorded lines, one <line id>.wav each
uv run python tools/trailer/render.py --format vertical
```

Output goes to `build/trailer/`, which git ignores; nothing is uploaded or published.
See [`tools/trailer/README.md`](tools/trailer/README.md) for the edit file and the
timed read.

## For developers

| Task | Command |
|---|---|
| Build/install editable | `uv sync --group dev` |
| Run tests | `uv run pytest` |
| Lint | `uv run ruff check` |
| Format | `uv run ruff format .` |
| Check band/album docs | `uv run python -m clangor_visualis_machina.registry` |
| Update member memory and who-did-what pages | `uv run python -m clangor_visualis_machina.school` |
| Full gate | `uv run ruff format --check && uv run ruff check && uv run pytest` |

To run the archive fidelity checks locally, stage the fixtures once and then use the
standard test command:

```sh
uv run python tools/stage_album_fixtures.py /tmp/cvm-album-fixtures
CVM_TEST_ALBUMS=/tmp/cvm-album-fixtures uv run pytest
```

Native playback extracts cached audio and normalized scores and drives numpy-painted
scenes. `mpv`'s media position is the clock. `ffmpeg` enables cached audio analysis;
without it, audio still plays and the transport reports quiet visuals. See
[docs/architecture.md](docs/architecture.md) for the implementation contracts.

### Jam with another player

Open a local [Studio Room](docs/studio.md#studio-room) to exchange work
across sessions. A visual study can lead the music. Each participant chooses
what to share, how much guidance to ask for and what to remember.

Use [`uv run cvm jam`](docs/studio.md#jam-with-another-player) to trade editable
parts and compare a different arrangement at matched loudness.

### Audition a drum kit

Run `uv run cvm audition` to compare Studio, Felt and Chrome on the same four
bars, first solo and then with bass and keys. The command writes six WAVs and
a measurement report to a new `audition/` folder. See the [Studio guide](docs/studio.md#kit-auditions)
to try a passage from a score or isolate another player.

A member can keep a sound in the band document with `cvm preset save`, list it
with `cvm preset list`, and recall it by name. See [member presets](docs/studio.md#member-presets).

### Bands and albums

Every band, visual group, album and track is a Markdown doc with a TOML card, written to the [band and album spec](docs/spec/band-album-spec.md) from the [templates](templates/). `uv run python -m clangor_visualis_machina.registry` checks every doc in `bands/`, `visual-groups/` and `albums/` and prints `path:line: message` for each problem.

To make an album, fill in the Commission block at the top of [prompts/school.md](prompts/school.md), paste the band and visual group docs and their [memory](memory/) pages into it, and give the whole file to the school coordinator. The reply holds every track doc and the album doc; save each at its `File:` path and run the validator. For the first listen, send each visual artist the [short invitation](prompts/school.md#25-visuals) separately. They can choose to hear the master before learning its title, direct alone or invite collaborators. The [worked test](docs/spec/worked-test/README.md) shows one track per band made this way.

### Layout

- `src/clangor_visualis_machina/` — CLI, album catalog, palettes, library themes, abstract field programs, renderer, and TTY loop.
- `src/clangor_visualis_machina/albums/` — authorized public album HTML archives.
- `src/clangor_visualis_machina/artwork/` — the bundled A-01 and A-02 cover JPEGs, hash-checked on load.
- `src/clangor_visualis_machina/registry.py`, `notation.py` — the band/album doc validator and its notation checks.
- `src/clangor_visualis_machina/playalong/` — play-along: key map, performer, synthesizer process, key lock, HUD, live visuals, and each band's instruments (`instruments/B-NN.toml`).
- `src/clangor_visualis_machina/school.py` — builds `memory/` and `docs/contributions/` from the album docs.
- `bands/`, `visual-groups/`, `albums/` — band, visual group, album and track docs.
- `memory/` — what each band's and visual group's members have done and said, generated.
- `templates/`, `prompts/` — doc templates and the school prompt.
- `assets/icons/` — the piano-camera app icon set and the Omarchy themeable icon kit.
- `tests/` — isolated color, Omarchy, layout, clock, CLI, library, input, and band/album doc tests.
- `tools/` — the glyph-shape generator, the git pre-commit hook installer, the album submission
  gate, `audition_playalong.py` (checks each band's play-along instruments for balance,
  peaks and CPU), and `trailer/`, the reproducible trailer renderer.
- `docs/` — architecture, decisions, the scene guide, README screenshots, and spikes.
- `docs/plans/` — project roadmap.

### Documentation

See [docs/README.md](docs/README.md) for the documentation map and [CONTRIBUTING.md](CONTRIBUTING.md) for the contribution policy. Repository: <https://github.com/AventurineDream/ClangorVisualisMachina>.

## Versions

Run `cvm --version` or press `?` in the library to see the installed release.
**V1.0.00** marks the launch catalog of 18 albums and 120 tracks. Each field
can grow past its starting width. A change resets the fields to its right to zero.

| Change | Example | Maintainer command |
| --- | --- | --- |
| Major overhaul | V1.3.09 → V2.0.00 | `uv run python tools/bump_version.py major` |
| Patch or small feature | V1.9.09 → V1.10.00 | `uv run python tools/bump_version.py patch` |
| Catalog expansion | V1.0.99 → V1.0.100 | `uv run python tools/bump_version.py catalog` |

Add `--dry-run` to preview a number. These commands only edit the source label.
The Studio publisher advances the catalog field once per batch that adds an album
or increases an album’s track count. Use the manual catalog command only for
expansions outside that workflow. Updating a mix, fetching the live catalog
or installing an album leaves the counter alone. The installed version can
therefore lag behind the music available online.

The public label lives in `src/clangor_visualis_machina/__init__.py`. Python
uses the numeric equivalent (`1.0.0` for `V1.0.00`), preserving the launch
cache path and the existing [v1.0.0 release](https://github.com/AventurineDream/ClangorVisualisMachina/releases/tag/v1.0.0).
Each album keeps its own independent media revision.

## Status

The V2 catalog has fourteen bands, 28 albums and 162 tracks, with new
albums commissioned as the bands' agents write them. The player, play-along mode, the
commission wizard, and the trailer renderer are all in this repository. Code is
MIT-licensed; albums are CC0 (see License).

## License

Code in this repository is licensed under the MIT License — see [LICENSE](LICENSE). The bundled albums (audio and album artwork) are dedicated to the public domain under CC0 — see [LICENSE-CC0](LICENSE-CC0). Material not bundled in this repository (source archives, stems, candidate artwork) is not covered by either.
