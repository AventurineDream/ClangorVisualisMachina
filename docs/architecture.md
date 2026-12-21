# Terminal player architecture

`aav play` with no show or scene opens the album library. `aav demo`, and `aav play` with `--show` or `--scene`, render abstract terminal programs. `preview`, `themes`, and `gallery` stay on that visual path.

Ten albums are bundled in this local working tree: the established eight A-01/A-02 players plus the user-authorized Coupon Seance and Drowning Collective A-03 local additions. The A-03 audio is procedurally rendered; Coupon Seance's uses six score-driven haunt scenes and Drowning Collective's *Buoyant* eight undertow scenes. Both covers are agent-proposed pending Aven's merge approval. Bundled media is CC0 and code is MIT (see LICENSE and LICENSE-CC0). Enter plays native audio with an audio-reactive mosaic scene; each offline archive supplies its own audio and score data.

## Album library

`catalog.py` is the typed public catalog. Album artist and band are the same credit because the sources have no distinct per-track musician credits. `aav tracks` keeps the stable album-artist/band/title/track order; the library starts by band and `s` toggles to album-title order. Catalog records include hash-pinned cover art and a short album description. Only the four completed A-01 albums and the A-02 albums recorded in ADR 0002 belong in the catalog; `validate_catalog` checks asset and credit form.

`themes.py` pairs each library theme's `Palette` with a `Chrome`: frame glyphs, a
heading ornament, and the playback rail's glyphs and coloring. Chrome is looked up
by palette name, so every page and the player are themed through the palette they
already receive; other palettes keep the original look. `T` steps through the
themes and back to the launch palette, and `library.json` remembers the choice
unless `--theme` or `AAV_THEME` names one. Theme colors keep text at 4.5:1 (body
7:1) and chrome at 3:1; `tests/test_themes.py` holds those floors.

Every library page ends with an action bar of clickable, context-sensitive
buttons. `compose_library` reports click targets from the layout it paints, and
`run_library` turns SGR mouse presses (no motion tracking) into selections or
keys; the wheel scrolls. PageUp, PageDown, and F1 (SS3) are decoded in `tty.py`.

`library.py` paints a fixed-grid selector with the active palette. `NO_COLOR`, `TERM=dumb`, and `--no-color` use the no-color renderer; selection stays visible as a `>` mark. j/k and arrows move the selection. From 72 columns by 16 rows, the highlighted album's verified cover and description appear beside the list; resizing redraws the panel. Enter hands the terminal to `native.play_native` and stays in raw mode, because the audio child gets no stdin.

## Native album playback

`native.py` publishes decoded MP3s and revisioned JSON score sidecars atomically.
The archive hash invalidates changed assets; extraction revision 3 removed the
legacy simplified event field while preserving full normalized composition data,
and revision 4 carries a movement's declared `key` for play-along.
Warm plays skip HTML decompression and parsing. Coupon's movements share one mix
and media offsets; the other albums use one file per movement. Bundled archives
are read-only.

mpv JSON IPC supplies authoritative `time-pos`. ffplay is an audio-only fallback:
wall time (times the speed) approximates position, SIGSTOP/SIGCONT implement
pause, and seek or a speed change relaunches ffplay at the current position, with
one `atempo=2.0` stage per doubling.

`j` and `l` drive a speed shuttle (`native.shuttle`): `l` cycles 1×, 2×, 4×
forward, and `j` cycles a 1×, 2×, 4× rewind. Forward speeds set mpv's `speed`
property. Rewind pauses the audio and runs the movement clock backwards from wall
time; leaving it seeks the audio to the rewound position, and reaching the
movement start resumes 1× play. Shuttle speeds move audio time `t` only: away
from 1× the picture clock `tau` advances with wall time, so motion and flash
behavior never exceed normal playback and a rewind is not a seek on every frame.
Comma and period skip ten seconds. Speed resets to 1× when the movement changes. Children receive no stdin and close on every playback exit,
including SIGTERM during startup. The library owns terminal restoration.

Before starting current audio, `movement_signals` loads cached audio analysis and
the normalized score. One lock serializes analysis and cache publication across
foreground opens and daemon next-movement prefetch. Prefetch is never joined on
exit. Only expected `AudioError` becomes quiet visuals; other failures propagate.
While the album extracts, a splash shows the cover (when there is one), the
letter-spaced album title, and the artist, with “Listening…” on the last row;
later loads replace only that row. Failed analysis remains visible in the
transport. ffmpeg is needed for first analysis, not for the synthetic CI fixtures.

The native pipeline is:

```text
mpv media position → movement-relative audio t / picture tau
cached Features + Score → Stage → album Scene → linear RGB Surface
→ tone map → glyph fit → Cells → incremental FrameEncoder bytes
→ synchronized cover/caption repaint + canvas + title card + transport write
```

`viz/audio.py` uses Hann STFT analysis, seven envelopes, onsets, tracked beats,
and monotonic loudness/bass integrators. Shared mixes are analyzed once with
per-movement tempo hints; movement views shift time without copying arrays.
`viz/score.py` normalizes source layouts into note arrays, sections, markers,
and motifs. A score remains usable when audio analysis fails.

`viz/stage.py` owns scene lifecycle, size-dependent surfaces, seeks, motion gain,
and full-motion crossfades, eased with smoothstep over 1.5 picture seconds. Its latest `.surface` and fitted `.cells` are exposed
for previews and regression measurement. Seeds are stable per movement. Native
picture time is anchored independently: full runs at 1×, reduced at 0.22× with
0.35 reactive gain, and still holds the exact image. Pausing also holds pixels,
even if progress/signals change. Seek and movement changes update the picture;
leaving still for full rejoins audio time. A named 25 ms visual lead compensates
render latency while transport keeps the actual media clock.

Playing targets 30 fps, held transport 5 fps. Each frame has a fresh deadline,
so slow rendering drops frames without a catch-up queue. Stage emits absolute
cursor writes and skips unchanged rows. Native adds progress/status and one
`CSI ? 2026 h/l` synchronized wrapper in a single write, never a per-frame clear.
Binary TTY buffers receive UTF-8 bytes; text-only output streams receive an
explicit UTF-8 decode. Short writes fail visibly.

The cover panel is still image data, not scene data. `nowplaying.py` composes it and the rest of the presentation around the stage as pure byte builders; `native.py` decides when each is drawn. An album with a catalog cover keeps a panel left of the stage, after a two-column margin and before a two-column gap, when six canvas rows and a 30-column stage remain. Below the cover, the album title and artist form a caption, which is dropped before the cover would shrink below six rows. With a square cover and 2:1 terminal cells, the panel fits from 46 columns; taller cells or a nonsquare cover change that threshold. `viz/cover.py` checks the JPEG's SHA-256 before Pillow decodes it, then converts it once to linear light and area-reduces it (`prepare_cover`), so later repaints only Lanczos-resample and fit it through the same encoder at a column offset. A new movement, a resize, or a tier change repaints the whole canvas; with a panel, the canvas rows are erased first in the same synchronized write. A failed check omits the panel and notes it in the transport.

Each movement opens with a title card ("MOVEMENT n OF N" and the title) on a scrim at the stage's lower left for four wall seconds. In truecolor full motion it eases in and out over 0.6 s; otherwise it simply appears and leaves. It is written after the canvas in the same frame and redrawn every frame while it lasts, and its expiry repaints the stage rows it covered. It needs an 8-row, 24-column stage.

Glyph selection is explicit `--glyphs`, otherwise `AAV_GLYPHS` then conservative
terminal detection: kitty octants, Linux/dumb ASCII, otherwise half-blocks.
`g` cycles all tiers. A ~110k sub-pixel budget steps large mosaics down through
sextants/quadrants/halves. Color modes are truecolor, xterm-256, and monochrome
ordered dithering without SGR; terminal control sequences are still required.
The theme colors transport text, not album art. One album accent ties the chrome to the album: `cover_accent` picks the cover's dominant vivid hue family (chroma-squared votes, brightened to a display value), and albums without a cover use the movement palette's highlight. The accent is lifted toward the theme foreground until it reaches 3:1 against the theme background, then colors the caption title, the state label, the title-card kicker, and the rail. Status runs keep state, clock, and
`q back` from 30 columns (only `q back` below that); movement position, title, and the current section are cut first. At ten rows or more a
rail sits above status: a heavy line that brightens toward a half-cell playhead, with section ticks.

`viz/safety.py` measures conservative regional luminance/red reversals and a
whole-canvas guard on displayed cells. Region size and viewing geometry are
assumptions; this is a regression heuristic, **not WCAG certification or a
guarantee of flash safety**. Preview measurements and synthetic adversarial
fixtures complement, rather than replace, rendered-art review.

Browser materialization remains separate: cached HTML receives a numeric-start
script targeting `#audio`, seeking after metadata without calling `play()`.
Drowning Collective A-02 owns `?start=` itself on `#album-audio`, resolving album
seconds to a track and local offset; the injected script is intentionally a no-op
there. Native extraction reads `window.DC2_ALBUM` into the distinct `undertow`
family and reuses the object-row normalizer without flattening the two piano hands.
`aav tracks` prints the catalog without a TTY. See [visuals](visuals.md) and
[ADR 0004](decisions/0004-numpy-mosaic-visualizers.md).

## Play-along

`Tab` during native playback opens play-along (`playalong/`, [ADR 0007](decisions/0007-play-along.md)).
`PlayAlong` in `session.py` is the one object `native.py` talks to: it follows each opened movement
(band, scene family, palette, key, tempo), routes keys, paints the strip and owns the synthesizer
process. Its parts are pure where they can be:

- `keyboard.py` maps keys to notes and controls. `performer.py` is the state machine: held notes,
  octave, dynamics, tone, vibrato, space, sustain, bend and key lock, with settings remembered per
  band in `playalong.json` beside the library's preferences. Every method takes one lock.
- `keys.py` names each movement's key: declared in the score payload (new Studio scores copy the
  track doc's `key`), a reviewed name in `CURATED` (for archives that declare none), or an estimate
  from the score's note time. Key lock is free, in key (out-of-key notes silent) or snap (to the nearest in-key note).
- `patches.py` loads each band's three to five instruments from `instruments/B-NN.toml`, bounded and
  validated; a band without a file gets `generic.toml`. The registry checks each band doc's
  `## Play-along` table against its file (spec §5.1).
- `engine.py` runs `synth.py` in a child Python process, so synthesis never waits on the render
  loop's interpreter lock. Commands go down as JSON lines; raw 48 kHz stereo PCM goes to the first of
  `pw-cat`, `pacat`, `aplay` or `ffplay`. The child stays about two 5.3 ms blocks ahead of real time,
  drops note-ons that arrive stale, and lowers its voice cap when a block takes more than 60% of its
  budget. Voices it steals fade over 30 ms.
- `tty.KeyPump` reads keys on a thread while play-along is open, so a note sounds when its key
  arrives rather than at the next frame; keys the performer declines are queued for the render loop.
  The kitty keyboard protocol (`CSI > 15 u`, popped on every exit) supplies releases; without it,
  releases are inferred from the end of auto-repeat with a learned repeat delay.
- `visuals.py` draws the listener's notes as a layer composited after the stage's tone map, so it
  never enters the held picture and a paused frame stays exact beneath it. The look follows the
  movement's visual group (`FAMILY_GROUPS`, `LOOKS`; the group doc's `playalong` field names it).
  Geometry moves at once; added light is capped at 0.06 for moving marks and 0.12 for glows per pixel,
  glows rise over at least 0.25 s and fall over 1 s, and the layer adds at most 0.03 to mean
  luminance. Reduced motion slows and dims it; still motion draws nothing.
- `hud.py` paints the key strip (full, compact or one line by terminal size) and the `?` card.
  `nowplaying.playback_layout(reserve=)` gives the strip its rows; in full screen it covers the
  stage's bottom rows instead.

While the layer is live the loop renders at 30 fps even when the music is paused, and it still
writes once per frame inside the synchronized-update wrapper. Leaving play-along releases held notes,
pops the keyboard flags and saves settings; the album never stops. Opening it closes the `?`
controls guide, whose keys would mean notes; the status row's `tab` hint is clickable like the
others, and in full screen the transport and its rail sit above the strip, where clicks are matched.

## Score view

`scores/` reads per-track score maps (`cvm.score-map/1`, [contract](scores/score-map-v1.md)),
exchanges MusicXML with MuseScore and Studio ([exchange](scores/exchange.md)) and draws the score
tabs ([views](scores/views.md)). It owns no playback. In the native player, `o` gives the stage's
rows (not the transport's) to `scores.player.ScoreOverlay`. While the overlay is up the stage
skips its frame; the loop still writes once per frame, and the transport, clock, seeking and
cleanup stay in `native.py`. The overlay returns `pass` for player keys, `seek` with a bar's
seconds for Enter, and `close` for `o`, Esc or Tab. In the library, `o` on album details or the
album page runs the same view over the library terminal. `W` opens a follower window that reads
the player's clock feed (`scores.clock`, `cvm.player-clock/1`). The feed is written only once a
window is asked for, and removed at cleanup. Tracks without a map say so; MuseScore is optional
throughout.

## Data flow

`cli.py` parses commands. Bare `play` and `tracks` use the catalog. The visual commands load a TOML show. `omarchy.py` reads the resolved Omarchy palette read-only — applied `colors.toml` when present, otherwise the slug's user or stock `colors.toml` — plus `theme.name` and `theme.generation`. `palette.py` maps that palette into immutable semantic roles shared by built-in themes and the library frame. `field.py` samples abstract visuals, `paint.py` composes exact-size character-cell frames, and `tty.py` owns raw terminal mode and input for the visual player. The preview command and live TTY call the same composer. The library uses the same cell grid and the same key decoder.

## Theme contract

All UI regions consume the same role set: background, stage, panel, foreground, muted, accent, accent2, success, warning, error, meter, progress, selection, and border. Built-ins are distinct visual treatments. The `omarchy` theme reads `$XDG_STATE_HOME/omarchy/current/theme/colors.toml` (or `~/.local/state/omarchy/current/theme/colors.toml`) first. Omarchy itself merges stock colors and user overlays when a theme is applied; if that applied file is absent, the player reads `$XDG_CONFIG_HOME/omarchy/themes/<slug>/colors.toml` (and `~/.config/omarchy/themes/<slug>/colors.toml`) then `$OMARCHY_PATH/themes/<slug>/colors.toml` (default `/usr/share/omarchy`). It never writes theme files. Live sync checks theme name, generation, and the resolved palette file's content and metadata on a two-second cadence, so editing a fallback source is observed.

Abstract color stages sample two field rows per cell as half-blocks. Their gallery uses each theme's roles. Native stages instead sample tier-specific mosaics and album palettes. `NO_COLOR`, `TERM=dumb`, and `--no-color` emit no color SGR; interactive cursor positioning remains. Truecolor requires `COLORTERM` support; `TERM` containing `256color` enables xterm quantization, otherwise output is monochrome. Frames stay bounded to terminal cells.

## Transport and motion

The abstract demo transport is a monotonic visual clock, not an audio player. Pause, seeks, rate changes, show looping, reduced picture time, and held program selection live in `session.py` and `transport.py`. Native albums instead follow mpv time and the independent picture anchor described above. Both paths preserve seek direction and let transport update while pictures are held.

## Files

- `catalog.py`: typed public albums, sort order, and the plain `tracks` listing.
- `school.py`: builds `memory/` (each member's past work and notes, which the commission wizard adds to the prompt) and `docs/contributions/` (who did what on each album) from the album docs. Both stay outside `albums/`, where a change starts the release workflow.
- `library.py`: library frame, Enter dispatch into native playback, and versioned cache materialization.
- `native.py`: album audio and score extraction with a JSON score cache, the mpv/ffplay players, and the playback loop.
- `playalong/`: play-along mode: key map, performer, key lock, instruments, synthesizer process, live visuals and key strip (see Play-along above).
- `nowplaying.py`: pure byte builders for the native player's presentation: cover layout and caption, loading splash, movement title card, album accent, rail, and status runs.
- `viz/`: numpy surfaces, drawing/effects, audio and score queries, mosaic fitting, encoding, Stage, album scenes, previews, and regional risk measurement.
- `viz/cover.py`: hash-checked JPEG decoding, linear-light preparation, bounded mosaic rendering, and the cover accent.
- `albums/*.html.gz`: authorized public album players. Read-only package data.
- `artwork/*.jpg`: the bundled A-01 and A-02 covers. Read-only package data, hash-checked on load.
- `palette.py` and `omarchy.py`: role definitions and read-only theme resolution.
- `field.py`: deterministic abstract luminance/hue samples.
- `paint.py`: fixed-grid composition, half-block stage, theme-atlas cards, and ANSI serialization.
- `tty.py`: alternate-screen terminal runner and key handling. Incomplete escape sequences are buffered across reads; a lone Escape waits out a short silence. SIGTERM leaves through the same cleanup as a normal exit, then the previous handler is restored.
- `show.py` and `transport.py`: minimal TOML show and clock.
