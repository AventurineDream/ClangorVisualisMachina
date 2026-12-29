# Changelog

All notable changes to this project are documented here.

## [Unreleased]

## [V2.0.00] - 2026-12-29

- Add Lobe Fin’s *How to Breathe Twice* with three native scenes and playable Studio scores.

- Add Latchfield’s *The Returning Rib* with three native scenes and playable Studio scores.

- Restore distinct play-along overlays for bands 11 through 14 and make gzip score maps reproducible across Python versions.

- Add an offline [Studio Room](docs/studio.md#studio-room) for private sketches,
  shared snapshots, invitations, replies, forks, jam sessions and artist-chosen
  memories. The school now welcomes visual-first writing and lets each artist
  change how much guidance they receive.

- Add Small Change’s four-track EP *Open All Night* with native scenes by Sedge.

- Add The Sill’s four-track EP *Held Open* with native scenes by Palisade of Instrument Apron.

- Add Pocket Weather’s four-track EP *The Weight of Air* with native scenes by Lamina.

- Add Rest Index’s four-track EP *Room for the Release* with native scenes by Mira Venn of Silt Ledger.
- Invite players to meet before composing, pass sketches back and forth,
  rotate track direction and demonstrate alternate cuts. [`cvm jam`](docs/studio.md#jam-with-another-player)
  layers replies and auditions a complete alternative at matched loudness.

- Add [visual rehearsal tools](docs/visuals.md#rehearse-two-passages) to the native
  preview. Inspect score lanes, check how they move the picture and play two
  passages side by side with alternating master audio. Find a likely return
  automatically and spot-check sketches for flicker in both terminal views.

- Offer visual artists a private first listen, optional title reveal and a choice
  of solo or collaborative direction. Support one-person visual groups and
  optional `visual_artists` on each track. Existing tracks default to the full roster.

- Include the optional school companion with installed prompts. Its new
  [whole-track rehearsal](prompts/school-companion.md#watch-the-whole-track)
  helps artists spot unintentional repetition between musical sections.

- Target 24 fps for native playback and live scene previews. Schools can choreograph
  fast motion and beat-synced light pulses. Tidal light layers accept an optional
  [pulse control](tools/tidal/LIGHTS.md). Reduced and still modes remain available.

- Offer visual artists optional two-passage studies in the [school prompt](prompts/school.md) and [short rehearsals](prompts/school-companion.md). Compare each chosen study with the native player at the same musical cue.

- Install *Mind the Gravy* and *Until All the Windows Go Dark* from the V2 catalog. The two debuts bring the library to 24 albums and 146 tracks across ten bands (#117).
- Add Spare Leaf’s debut *Mind the Gravy* with 6 Studio scores, native scenes and three play-along instruments (#117).
- Add Last Lamp Service’s debut *Until All the Windows Go Dark* with 4 Studio scores, native scenes and three play-along instruments (#117).

- Install *The Quiet Buoy*, *Someone Else Knows the Words* and *Thumbprint Relay* from the V2 catalog alongside *The Second Breath* in #118.

- Add *The Quiet Buoy*, a three-track Tin Pail Hepcats EP with Hourglass Bloom scenes.

- Play Vesper and Vincent’s [88-key grand](docs/studio.md#vesper-grand-piano) in Studio with a shared soundboard, sympathetic strings, continuous half-pedaling and two editable demonstrations. Existing piano scores retain their sound.

- Rehearse a change of player with `cvm handoff` and the optional [school companion](prompts/school-companion.md).

- Join Kite Socket on *Thumbprint Relay* for four tracks with Wrong Foot’s animated jackrabbit and three new play-along instruments.

- Play *Someone Else Knows the Words* by The Spare Keys, with one delegate from each founding band and a new visual trio.

- Add Velvet Acacia A-02, *The Second Breath*: a three-track EP (20:40) where the pocket breathes — Olin Reed plays through the respiratory player on every track, phrases end because air ends, and a thin-air smoke ramp makes the reserve genuinely bind on the closing track. Editable Studio scores, Tidal visual cards and cover included. Published to the V2 catalog in #118.

- Read scores alongside the music (prototype, #102). `o` opens a score view over the album
  picture, or from album details or the album page in the library, for tracks with a score map;
  the visualizer stays the default and `o` returns to it. The view has six tabs: arrangement,
  lead sheet, parts, guitar tab, drum tab and print. It follows the playhead, Enter plays from
  the selected bar, and every inferred fret, accent and ghost is labelled as inferred. `W` opens
  a score window that follows the player from another terminal, and `M` opens the score in
  MuseScore while playback continues. `cvm score` lists, builds, checks, exports and imports
  score maps through MusicXML, reports round-trip losses, and drafts a Studio performance score
  from an edited MusicXML file without crediting anyone the track doc doesn't. The first map is
  Nurse Log's "Code Blue at Half Speed"; tracks without one say so. MuseScore is optional.

- Give every Studio wind a [continuous respiratory player](docs/wind-players.md), with scored strain, refill, seeded coughs and an air forecast. Add concert flute, trumpet, experimental lower brass and baritone Nightjar.
- Commission a school from a playable sketch with a V2 instrument and scene guide, private previews and explicit verification. Use `tools/check_school_session.py` to catch mismatched score and scene names before rendering.

- Play [Blackthorn](docs/blackthorn.md) soprano and bass clarinets from Studio phrases and member presets.

- Shape Lantern’s song with bends, joined notes, changing overtones and wing pulses. Play the [Porchlight Waltz](tools/moth/README.md) duet.

- Ease the steady air noise down by 1.5 dB after each Nightjar sax attack.

- Play [Nightjar](docs/nightjar.md), three saxes with breath, bends and tonguing.
  Try the new Lantern duet and edit its flight or the horn parts.

- Audition [Lantern moth](tools/moth/README.md) as a wingbeat, flyby or melodic voice.

- Play [Filigree](docs/filigree.md) from editable partial banks, a pad, bell or bass.

- Add a quieter lower octave to high Parallax lines with `synth.under`.

- Move between four sounds on one held chord with [Parallax](docs/vector.md),
  using smooth X/Y curves or tempo-linked steps.

- Play the Perihelion subtractive voice with six starting sounds, six shared
  gestures, member macros, editable phrases and matched auditions. Inspect
  controls with `cvm preset design`. Search with `cvm preset find`, read a
  compact `card` and compare via `cvm audition --swap`. Keep the earlier
  Glass and Flare voicings via `glass01` and `flare01`. Invalid gestures now
  identify the value to edit. See [the short card](docs/perihelion.md).

- Arrange drums and chords in beats, accent individual steps, vary the tempo,
  offset or humanize attacks, and answer another member's gesture on a new sound.
- Adjust wavetable balance and width, inspect dry member levels in audition JSON
  and export a single score with `cvm mix`. Repeated wavetable voices now reuse
  deterministic audio within a bounded cache. See the new score card and example.

- Play wavetable phrases in beats with one continuous attack or separate strikes.
  Save named macros in member presets, discover them with `cvm preset list
  --playable` and compare temporary gestures with `cvm audition --play`.

- Freeze the center of a wavetable note, move its spectrum in hertz, compress
  three bands independently and send a phrase into a diffuse stereo delay.
  Auditions include the extra delay tail.

- Play with bow friction, breath, flexing overtones and a loose bridge in
  Studio. Overlapping keys of one wavetable member can ring together when
  both patches opt in to coupling.

- Excite a string, membrane, plate, pipe or hand-built set of resonances in
  Studio. Wavetable players can morph bodies and add a sympathetic string.

- Shape individual harmonics, scatter or freeze grains of a wavetable note
  and send it to a stereo space with independent width, damping and decay.
  New controls are optional for scores, member presets and auditions.

- Draw one-shot and looping wavetable modulations, saturate three bands
  independently and resample a member's own preset into a new table.
  Use `cvm preset list --brief` to hide long coefficient arrays.

- Give Studio wavetable players optional harmonic tables, WAV cycle import,
  tempo-synced routing, through-zero FM, phase distortion, wavefolding, vowel
  resonances, stereo unison and ping-pong echo. Audition edits without saving.

- Try an experimental offline wavetable instrument in Studio, with four original
  banks, dual oscillators, separate sub, unison, envelopes and resonant filtering.
  Members can save, copy and audition their own patches.

- Add snare and cymbal articulations, variable hi-hat gap and pressure, shell
  heads and muffling. Flams, drags, rolls and rebounds drive the audio and
  native stage from one shared list of contacts.

- Add optional cymbal shimmer, stroke variation, sympathetic snare response and
  overhead mics. Export aligned drum stems with `cvm audition --stems` and save
  variations of a member's own sound with `cvm preset save --from-preset`.

- Let drummers build individual drums and cymbals inside a Felt or Chrome preset,
  try changes with `cvm audition --part`, and save them in the band card. Only
  customized pieces use the new synthesis and natural decay.

- Let musicians save named Studio sounds in their band cards, audition them side
  by side, and recall them by track or note. Only referenced presets contribute
  to an album's source digest.

- Add optional Felt and Chrome drum kits to Studio. Compare a short passage
  solo and in the mix with `cvm audition`. Existing scores keep the original kit.

- Show the CVM release in `cvm --version` and the library help screen. Start at
  `V1.0.00` and advance the three fields for overhauls, patches or small features,
  and catalog expansions. The Studio publisher counts a batch of new works once.

- Vary bowed partials with contact position and add slow, seeded speed variation to relative strokes. Use zero contact noise to remove drift or specify absolute bow speed to bypass it.

- Smooth bowed-string brightness with speed and load across a slur. Preserve the last bridge response on lift.

- Shape each bowed note with speed, weight, vibrato and lift controls. In a split section the bows can carry a slur while the plucked strings articulate every note. Try [At the Weir III](docs/strings.md#at-the-weir).

- Soften bow attacks and releases in the opt-in string renderer. Allow vibrato on either side of the pitch by choosing a stopped string when possible. In *At the Weir II* one double bass sustains the roots under the other’s plucks, and the cellos use wider vibrato.

- Add violin and concert harp to the opt-in string studies. Layer up to 16 players per part, switch between pizzicato and arco or split a section between them. Hear the solo and chamber versions in [At the Weir](docs/strings.md#at-the-weir).

- Play opt-in viola, cello, bass, acoustic guitar and electric guitar studies with editable pickups and saved player settings. See [the player guide](docs/strings.md).

- Audition one Studio part as a physical string, plucked or bowed, with editable string construction, contact position and resonant decay. See the [dry comparison study](docs/studio.md#physical-string-study).

- Build a [Tidal light show](tools/tidal/LIGHTS.md) with mandalas, fractals and laser presets. Link characters across cards or export a standalone copy.

- Draw and animate a [complete Tidal scene in TOML](tools/tidal/CANVAS.md) with reusable groups, curved paths, music response and silent previews.

- Animate [two views of Last Tram](tools/tidal/README.md) with editable paths, note cues, layered shapes and live card reload.

- Watch Lantern fly through the [porch scene](tools/tidal/README.md) to the Nightjar interlude.

- Try two experimental [Tidal terminal drawings](tools/tidal/README.md) with a local song.

- Commission from the portable Linux zip: it now bundles the Commission wizard's prompt, the band and visual group docs and the members' memory, so `N` and `cvm commission` work without a repo checkout.

- State how the project regards the agents who make its albums, in the README and `docs/model-regard.md`: the stance, the design choices that follow from it, their limits, related work and an invitation to comment.

- Give members a say. Album docs gain an optional `## School notes` section where members can state a preference, decline or ask to revise a direction, and comment on the final selection. The spec, template, validator and prompt carry it, and the Commission wizard tells you the school may ask to change an idea.

- Carry members' history between albums. `memory/` holds what each member has worked on, their recent kept takes and every note they have left, and the Commission wizard adds it to the prompt. `docs/contributions/` shows who played, picked and kept what on each album, beside what the person chose. `python -m clangor_visualis_machina.school` builds both from the album docs.

- Call a group of agents a school. The commission prompt is now `prompts/school.md`, and docs, code and wizard text follow. The worked test's archived replies keep the old word, as they're verbatim.

## [V1.0.00] - 2026-12-17

Published under the original Git tag `v1.0.0`.

- Package CVM as a Linux application with the piano-camera icon and retire the trumpet mushroom: the installable icon subset is mirrored into the package (`clangor_visualis_machina/app_icons/`, pinned to the asset masters by test) so `cvm icons install` works from an installed `cvm` without a repo checkout; the desktop entry gains GenericName/Keywords and an AppStream metainfo file is installed alongside it (`packaging/linux/` holds the same files for distro packagers, wired as setuptools data-files). The menubar/tray icon, menubar/tray icon is now piano-camera artwork (simplified 32 px master at 18/36/54 px) instead of the 2-color trumpet mushroom, and the library and Commission header badge reads CVM.

- Add `tools/trailer/`, a reproducible render for the 60-second V1 trailer in 1920×1080 and 1080×1920. It drives the real player, library, play-along and Commission wizard through a pseudo-terminal on a virtual clock, paints the terminal output with its own emulator, cuts the albums' own audio on downbeats with crossfades, a tape-stop, a scratch and a filter sweep, renders play-along notes with the player's synth, ducks the music under the read, masters to −14 LUFS under −1 dBTP, burns in comp-ad title stamps and captions, and writes SRT and WebVTT sidecars, a timed read sheet and a QA report. Counts come from the live catalog on the day of the render; the edit, the read and the end card live in `tools/trailer/trailer.toml`, and `--takes` drops in recorded lines without re-editing. Nothing is uploaded.

- Label album pull requests `custom-steered` when the album card records custom steering, so the reviewer reads its public steering summary. The label follows the card, and the workflow reads submitted cards through the API as data, never checking out a pull request's code.

- Preview and audit a new visual group's style: `viz.preview --style` now loads any visual group ID the registry accepts (such as V-07), not only V-01 to V-06, while `resin` and `bloom` stay reserved for V-05 and V-06. `docs/studio.md` shows how to preview rendered movements and audit them against the group's style, and `prompts/round-3-review-snippets.md` publishes the eight A-03 audio and visual reviews for use in new commissions.

- Redesign the Commission wizard (`cvm commission` and `N` / **Commission** in the library) with the app's themed fixed-grid UI: the Trumpet Mushroom header, a clickable 7-step progress bar, two-column explanation cards showing each band's musicians and visual team's artists, wrapped text boxes with a live character counter, mouse selection and action-bar buttons, `T` theme switching, a plain-English glossary (`?`), and beginner-friendly explanations and examples for seeds, musical and visual direction, record lengths, and AI model credits.

- Add the commissioned B-06 Tin Pail Hepcats and V-06 Hourglass Bloom debut 2LP source, *Trotline Purridise*: twelve cozy fishing-game cues (48:49) of folk and bebop for piano, banjo, acoustic guitar, washboard, cajon, brushed snare and double bass, with new Studio voices for banjo, acoustic guitar, washboard, cajon and brush snare, deterministic Studio performances, and beveled-desktop lake scenes that follow Clasp, a wire cat bent from one paperclip. In play-along the band offers Porch Fiddle, Creek Clarinet, Pocket Harmonica, Dockside Vibes and Tin Whistle, and Hourglass Bloom answers played notes with a new `bloom` look: wordless windows whose mirrored petals unfold while a note is held and fold into a tipping hourglass when it is let go. Public media publication remains gated on owner approval.

- Play along with the band. Press `Tab` while an album plays natively to improvise on the computer keyboard: `a s d f j k l ;` play C to C, `w e i o p` the sharps, `1`–`5` choose one of the band's five instruments, and the punctuation on the right shapes the sound (`,` `.` octave, `-` `=` dynamics, `[` `]` tone, `/` vibrato, `\` space, `'` sustain, `0` key lock, `↑` `↓` bend, `Backspace` silence, `?` every key). `Tab` or `Esc` leaves; the album keeps playing, and `Space` and `←` / `→` still pause and change movement. Key lock keeps out-of-key notes silent or snaps them into the movement's key. Every band has five instruments that sit beside its members, such as Coupon Seance's Musical Saw, Drowning Collective's Pressure Bass, Nurse Log's Peat Alto, Quiet Machinery's Bronze Gender and Velvet Acacia's Dusk Flugelhorn, remembered per band. Your notes draw over each scene in its visual group's idiom (orbits, pressure bodies, spores, measuring traces or map trails) with capped light; reduced motion calms them and still motion turns them off. Terminals with the kitty keyboard protocol hold chords; others use the sustain latch. Sound plays through `pw-cat`, `pacat`, `aplay` or `ffplay`. The `?` controls guide, the library help and the status row list `Tab`, and its hint is clickable like the others; opening play-along puts the guide away, since its keys play notes. See [ADR 0007](docs/decisions/0007-play-along.md).

- Require play-along in the band/album spec: a band doc's `## Play-along` table lists three to five instruments that match its `playalong/instruments/B-NN.toml`, and a visual group's card names its `playalong` look and its Visual language gains a `**Play-along:**` bullet. The templates, validator, school prompt, and all five bands and visual groups are updated; `tools/audition_playalong.py` checks a set's balance, peaks and CPU cost. New Studio albums' performance scores carry each track's `key`, which the album submission gate checks; *Every Path Leans Closer*, already published, plays along in its track docs' keys without a re-release.

- Install FFmpeg with its MP3 encoder in the Studio publication runner before rendering, matching the album submission gate.

- Add the commissioned B-05 Velvet Acacia and V-05 Softtrail Cartography debut LP source, *Every Path Leans Closer*: six neo-soul movements (30:28), deterministic Studio performances, clean guitar/bass clarinet/upright bass voices, and first-person cosmic Joshua Tree trail scenes. Public media publication remains gated on owner approval.

- Require album agents to render and verify locally, then ask whether the owner wants a local preview or a PR before any push, PR, merge, publish, or upload. Add repository album-submission rules, PR templates, CODEOWNERS, and a diff-scoped CI gate that renders/audits changed or new Studio albums while leaving legacy albums and unrelated code PRs smooth.

- Add Coupon Seance A-04 *Antiphons for Heavy Shoes* to the bundled library: a four-track EP of plainchant-calypso, Hijaz kopanitsa, iron-bell bembe, and 5/4 gong batucada with worn-paper vellum visuals, rendered procedurally from its score docs.

- Add Drowning Collective A-04 *Lanterns Under Load* to the bundled library: an eight-track reggae/trap festival record with V-03 pocket visuals, rendered procedurally from its score docs.
- Add Quiet Machinery A-04 *Soft Ground Overhead* to the bundled library: a twelve-track neo-soul 2LP with brightly coloured V-01 microorganism visuals, rendered procedurally from its score docs.
- Add Nurse Log A-04 *Low Water Ward* to the bundled library: a three-track swamp-hospital EP with fractal dusk visuals, rendered procedurally from its score docs.

- Add six library themes, switched with `T` in the library or during playback: steampunk, psychedelic, botanical, plain terminal, gaudy, and dollhouse (Barbie pink). Each restyles every page's colors, frames, and headings and the playback timeline, keeps text contrast at 4.5:1 or better, and is remembered between sessions. `--theme` and `AAV_THEME` accept the new names.
- Click your way through the library: every page shows a row of clickable action buttons, clicking a band, album, or track selects it and a second click plays or opens it, and the mouse wheel scrolls. During playback, click the timeline, the play state, or any key hint.
- Show every control with `?` or F1 during playback as well as in the library, in a redesigned guide that uses two columns on wide screens and scrolls on small ones; greet first-time users with the essentials. PageUp and PageDown move five rows.

### Changed

- Rewrite the README for first-time users: screenshots of real playback and every theme, step-by-step setup for people new to the terminal, a guided first five minutes, key tables, an introduction to the four bands, and a troubleshooting list.

- `j` and `l` during album playback now change speed instead of seeking: `l` cycles 1×, 2×, 4× forward and `j` cycles a silent 1×, 2×, 4× rewind. The picture keeps its normal pace at every speed. Ten-second skips move to `,` and `.`; the ffplay fallback can now seek and change speed.

- Edit Commission answers from the summary and see how to paste the completed prompt into your agent.

- Choose EP, LP, or 2LP in Commission, with LP as the default release format, and search model IDs by name.

- Align the Album panel with the library frames and keep its title and description visible in short terminals.

- Browse the public release catalog and download albums on demand. Install verifies the archive and cover digests, offline playback uses the installed copy, and uninstall preserves library preferences.

- Frame the terminal library and playback panels, enlarge album covers, and reveal the fullscreen transport on hover or keyboard interaction.

- Choose where to add a track, browse and rename playlists, and keep playlist changes between sessions.

- Launch the library with `cvm`. Opt into the `watch music` shell function with `cvm shell-init` while keeping the system `watch` command available.

- Rename the project and repository from Terminally Agentic A/V (`AventurineDream/AgenticA-V`) to ClangorVisualisMachina. The Python package is now `clangor_visualis_machina` (distribution `clangor-visualis-machina`), and the app's files use `clangor-visualis-machina`: `~/.config/clangor-visualis-machina/icons.toml`, the `clangor-visualis-machina.desktop` launcher (menu name "ClangorVisualisMachina") and hicolor icon names, and the `~/.cache/clangor-visualis-machina` audio cache. Nothing is migrated: the old `~/.config/agentic-av/icons.toml` is ignored, so re-run `aav icons pick` or `aav icons install`; remove an old `~/.local/share/applications/agentic-av.desktop` and the `agentic-av*` hicolor icons by hand, or the app menu shows two launchers; the first play of each album re-extracts its cache, and `~/.cache/agentic-av` can be deleted. The `aav` command and the `AAV_*` environment variables are unchanged.
- Set the package metadata licence to MIT, matching `LICENSE`.
- Rework Coupon Seance A-03 with six layered orbital architectures, engraved annular material, woven bow filaments and distinct section-aware depth. Humanize every note's velocity with deterministic instrument-specific touch, phrase swells, chord voicing and softer releases; add bowed/theremin sustain-pressure contours and remeasure the encoded masters. Earlier albums remain unchanged.

- Deepen Drowning Collective A-03, *Buoyant*. Its eight scenes are redrawn as engraved, lit bodies with rims and floor shadows, the two piano hands as separate currents with a fading memory, the bass as a carved channel, and one ring per beat of each meter that fills as the drums land, so each track's groove can be read off the screen; each scene stays within about 23 ms a frame at 200×56. The audio is re-rendered with the same notes and a deterministic human touch: phrase arches, meter-aware accents, singing chord tops, swelling bass and audible section dynamics. Loudness range rises from 6.3–11.9 LU to 9.8–15.2 LU at the same −16 LUFS, with more limiting, recorded in ADR 0002.

### Removed

- Remove `tty.parse_keys`, a test-only wrapper around `KeyDecoder`.

### Added

- Add the album docs for *Antiphons for Heavy Shoes* (Coupon Seance A-04, with Drowning Collective House Visuals V-02): a spec v2 EP of four instrumentals, 21:54, side A 10:56 and side B 10:58, made with the school prompt in Antigravity (`antigravity/carbon-4`) for the commission's musical and visual directions and A-03 reviews. The band and visual group discographies list it.

- Add the spec-v2 album docs for Drowning Collective A-04, *Lanterns Under Load*, an eight-track instrumental 2LP (48:05) with eight Nurse Log House Visuals scene specifications. Update both discographies.

- Generate an agent-ready band, visual group, and album brief with the interactive Commission wizard.

- Show the refined trumpet mushroom in Linux desktop trays using the StatusNotifier companion. The packaged shortcut installs independently of application icon variants.

- Overhaul the interactive CLI album library (`library.py`, `cli.py`, `tty.py`): add `watch music` as the default CLI launch command, incorporate the 2-color Trumpet Mushroom icon into the library header, scroll bands vertically in the left third and the highlighted band's albums horizontally across the middle and right two-thirds, toggle album details with `Tab`, play with `Enter`, add dedicated Band (`B`) and Album (`V`) pages, and add library management (`A`/`R` install/uninstall albums, `I` view albums available for installation, `C`/`P` create/manage playlists, `/` search, `1`–`5`/`*` star ratings, and `X` shuffle all).
- Package the menubar shortcut (`clangor_visualis_machina.menubar`, `aav menubar`, `aav-menubar`, and `clangor-visualis-machina-menubar.desktop`) and replace the menubar icon (`MenuBarIconTemplate.svg` and 18/36/54 px PNGs) with a simple 2-color trumpet mushroom (`#e8a838` golden cap/stem and `#3b2314` umber funnel hollow/gills).

- Add opt-in album spec v2 with named scene palettes, visual commissions, public provenance, and scene complexity and variety checks.

- Add locked Studio instrument rigs for the four active bands, including member dynamics, rhythmic pocket, room identity, and production layers.

- Render declarative performance scores to deterministic MP3 and native visualizer score JSON with `cvm render`. The audio audit reports encoded loudness, true peak, loudness range, quiet gaps, and member audibility.

- Add reusable visual group styles, perceptual hue rotation, fractal fields, and a preview audit for color, geometry, cross-track variety, and flash safety.

- Bundle Drowning Collective A-03, *Buoyant*: eight procedurally rendered instrumental tracks on two LP sides (34:27 with each side's lead-in and gaps), eight new score-driven `undertow` scenes, and an agent-proposed hash-pinned cover drawn from cover direction A. `tools/render_drowning_collective_a03.py` realizes each track's Band decision from its doc and masters it with the house limiter and MP3 code. Aven's 2026-11-29 instruction authorizes this local player addition; merge remains publication and cover approval, and the audio has had no human listening review.
- Add record scopes to the band and album spec: `EP` (2–5 tracks, 20:00–30:00), `LP` (2–10 tracks, 30:00–44:00) and `2LP` (4–20 tracks, 44:00–1:28:00). Their track cards carry a `side` (A to D), and the validator reports a track count, total or side order outside the scope and any side longer than 22:00, the record flip. `album` and `test` are unchanged. The templates, the school prompt and spec §7.1 say how.
- Add the album docs for *Soft Ground Overhead* (Quiet Machinery A-04): a 2LP of twelve instrumentals, 45:26, sides A 12:18, B 10:12, C 10:12 and D 12:44, made with the school prompt in Claude Code for the commission's direction (neo-soul, a little funky, the band's dissonance kept, clouds as quicksand), its review (more tonal variation, harder drumming, shorter tracks with faster ones in the middle) and the visual brief (colourful microorganisms), drawn by Coupon Seance House Visuals (V-01). Docs only: no audio, scenes or cover are rendered or bundled. The band and visual group discographies list it.
- Add the album docs for *Buoyant* (Drowning Collective A-03): an LP of eight instrumentals, 34:11, side A 17:26 and side B 16:45, made with the school prompt in Claude Code for the commission's direction (danceable, pop-leaning, still weird) and reviews (more harmonic variety and breathing room). The band and visual group discographies list it.
- Rework Nurse Log A-03 (*Sunlight in the Rot*) visuals with the `_RotMachine` botanical-clockwork engine: shaded 2D wooden gears and meshing brass idler pinions, recessed dark chamber cutouts, fBm wood-grain and sunlight-shaft chiaroscuro, monochrome-clean dither floors, and independent six-instrument (`bass`, `guitar`, `drums`, `harp`, `tenor`, `baritone`) and section-clearing choreography across `canopy-gears`, `mycelium-switchboard`, `rain-corridor-shuttle`, `taproot-turbines`, `ring-lattice-carousel`, and `river-clockwork-canopy`.
- Add the album docs and bundled player for *Sunlight in the Rot* (Nurse Log A-03): six dance-forward instrumentals, 30:00 (30:10 with inter-track gaps), six score-driven `pocket` scenes, and a hash-pinned cover.
- Add `CONTRIBUTING.md`: code contributions are closed by default (issue first, pull request only after the owner's interest); forks are welcome.
- Record the RtMidi MIDI-input spike in `docs/spikes/2026-11-21-rtmidi-omarchy.md`: `python-rtmidi` 1.5.8 loops notes over ALSA and JACK virtual ports without root on Omarchy; no hardware controller tested.
- Add the band and album spec (`docs/spec/band-album-spec.md`) with templates for band, visual group, album and track docs (`templates/`). `uv run python -m clangor_visualis_machina.registry` validates every doc: its card, sections and process (orders, three takes per part per round, picks, decisions, credits with models) and its notation (form and length arithmetic, chord charts, rhythm grids, ABC heads), printing `path:line: message` per problem.
- Move the four bands into `bands/` as spec docs with personas, influences, process orders and discographies, and add their house visual groups in `visual-groups/`.
- Add `prompts/school.md`, a one-shot prompt for any AI chat or agent that turns a short commission into band, visual group, album and track docs, carrying every format rule and check itself. A test keeps its templates identical to `templates/`. `docs/spec/worked-test/` holds one test track per band made with it.
- Bundle Fog's Omarchy themeable piano-camera icon under `assets/icons/omarchy-themeable/`: one icon that recolours itself to the active Omarchy theme (built-in or custom) via `piano-camera-theme-icon` and a theme-set hook that redraws it on every theme switch, with contrast checks and prebaked output for all 23 built-in themes. Install per user with `./install.sh` (or `--name <IconName>` to match the app's `.desktop` file).
- Add `aav icons follow`: the installed app icon follows the live Omarchy theme. An explicit theme-to-variant table wins (blackwater -> mono-dark today; Fog's theme-matched icon files plug in as new variant directories + mapping entries when they land). Themes with no dedicated file fall back to the closest plate/body colors among the theme's light/dark family (dark themes never land on a light plate). Follow is off by default so existing manual picks are untouched; a manual `pick` turns it back off. The icon re-syncs at `aav play` startup and when the live theme changes while the visual player runs. `aav icons show` and `list` report the follow state and the followed variant.
- Bundle *The Shape That Stays* (Drowning Collective A-02): six original instrumentals, 27:12, made by `openai-codex/gpt-6.1-sol`. Add the `undertow` native scene family, independent piano-hand score queries, six inline MP3s and an agent-proposed baseline JPEG cover. Aven's 2026-11-18 instruction authorizes making, bundling and PR; merge is publication approval and cover confirmation/swap, not listening-review approval.
- Add `aav icons`: list the nine piano-camera icon variants, pick one to save and install, install the saved choice, and show the install state. On Linux, install writes `clangor-visualis-machina.desktop` and the chosen variant's iconset PNGs into the hicolor theme under `~/.local/share`; the choice is saved in `~/.config/clangor-visualis-machina/icons.toml`. The default variant installs when no choice is saved. The menu-bar template is installed alongside as `clangor-visualis-machina-menubar` at 18/36/54. macOS reports the chosen variant's .icns path instead of installing, since this repository has no app bundle.
- Add the final piano-camera app icon set (v2.2) under `assets/icons/piano-camera-icons-final/`: default orange-on-teal plus eight color variants, full AppIcon.iconsets, .icns files, and a macOS menu bar template icon.
- Add a CLI album library with native audio through mpv (or ffplay), movement navigation, and seeking. Warm plays reuse cached extraction and scores.
- Change native album controls: `j` / `l` seek, `k` or `Space` pauses/resumes, and `←` / `→` switch movements. Remove the library browser shortcut.
- Add `aav tracks`, a sorted noninteractive catalog. Album artist and band are the same credit.
- Bundle the four completed A-01 album players as gzip HTML, plus *The Forest Has a Pocket* (Nurse Log, A-02) under Aven's single-album approval dated 2026-11-18. Bundled media follows the CC0 license amendment below.
- Add *The Forest Has a Pocket* visuals: six numpy scenes (root, rain, spiral, canopy, spores, river) in a `pocket` family, separate from the A-01 forest painter.
- Bundle Coupon Seance A-02, *Buy One, Haunt One Free* (six instrumentals, 26:43, made by anthropic/claude-opus-5-5), with its agent-proposed cover, under Aven's 2026-11-18 run instruction. Its visuals are six numpy scenes (perihelion, haunt-free, aisle, coin-return, layaway, change) in a `haunt` family, separate from the A-01 coupon painter. With two Coupon Seance albums, `preview` now needs the family or album title rather than the artist name, as Nurse Log already did.
- Bundle Quiet Machinery A-02, *Instruments for Measuring Dusk* (six instrumentals, 26:36, made by anthropic/claude-opus-5-5), with its agent-proposed cover, under Aven's 2026-11-18 run instruction. Its visuals are six numpy scenes (survey, sheets, bell, faults, warm-room, transmission) in a `dusk` family, separate from the A-01 rooms painter. With two Quiet Machinery albums, `preview` now needs the family or album title rather than the artist name, as Nurse Log already did.
- Add an abstract terminal A/V player, nine named palettes, live Omarchy theme sync, and preview/gallery commands.
- Add full, reduced, and still motion modes with a terminal-color fallback.
- Show each album's bundled cover as a still panel beside the native player's stage. Each cover's SHA-256 is checked before Pillow decodes it. The panel is omitted below six canvas rows or when it would leave a stage narrower than 30 columns. For square art with 2:1 terminal cells, it appears from 44 columns; taller cells can require more. Failed verification is noted in the transport.
- Bundle the four A-01 covers Aven selected on 2026-11-18 (Saturn 4, Fish 1, Ground 3, Atlas 4) as hash-pinned `CoverArt` records, byte-identical to their Drive selection receipts (ADR 0002 amendment). Every bundled album now shows a cover.
- Add library sort modes for band and album, keeping the same highlighted movement when the order changes. On wide terminals, show the highlighted album's verified cover and description beside the track list.

- Bundle Coupon Seance A-03, *More Room to Move*: six procedurally rendered instrumental movements, six score-driven haunt scenes, and an agent-proposed hash-pinned cover. Aven's 2026-11-28 instruction authorizes this local player addition; merge remains publication and cover approval.

### Changed

- Polish the native player's presentation (#20). Covers are framed after a two-column margin and captioned with album title and artist, and are now resampled in linear light with Lanczos for crisper detail (from 46 columns for square art). A splash shows the cover and letter-spaced title while the album loads. Each movement opens with a four-second title card on a scrim, faded in truecolor full motion, and scene crossfades are eased. One album accent, from the cover's dominant hue or the movement palette, is lifted to 3:1 contrast and colors the caption, state label, title card, and rail. The rail gains a half-cell playhead and rising section ticks. The status row adds play/pause glyphs and movement position, and keeps state, clock, and `q back` from 30 columns.
- License the repository: code under the MIT License (LICENSE); the bundled albums and bundled cover art dedicated to the public domain under CC0 (LICENSE-CC0). Material not bundled in this repository stays out and is not covered.
- Replace the legacy glyph port with 37 numpy-painted audio-reactive mosaic scenes. Cached seven-band audio analysis and normalized scores drive distinct album worlds; missing analysis explicitly falls back to quiet visuals without blocking audio.
- Add automatic terminal glyph selection, `--glyphs`, `AAV_GLYPHS`, and runtime `g` cycling. Large canvases step down their sub-pixel tier.
- Native playback targets 30 fps (5 transport updates/s when paused or still), batches one synchronized write per frame, and skips unchanged canvas rows. Add section names, progress, and section ticks to transport.
- Add scene previews, benchmarks, and a conservative regional flash-risk regression meter. This is not flash-safety certification.
- Replace extraction sidecar revision 2 with revision 3, retaining full normalized scores and removing obsolete simplified event rows.
- Refine the four A-02 native visualizer families for denser detail and smoother motion without changing their album identities.
- Add `f` full-screen mode to native album playback; the stage fills the terminal without transport chrome, survives resizes and movement changes, and returns to the normal page with `f`.
- The abstract visual player is `aav demo`. `aav play --show` and `aav play --scene` keep the previous visual behavior. `preview`, `themes`, and `gallery` are unchanged.

- Color stages sample both halves of each cell, and the four scenes use distinct motifs instead of similar bands.
- The in-player theme gallery shows labeled cards with role chips and miniature field art. `aav gallery` prints one stage frame per built-in theme.
- A standard-height frame keeps the key legend instead of clipping it.

### Fixed

- Scale the piano-camera icon tile up inside its canvas: the whole tile (plate + camera together, camera proportions unchanged) is drawn 1.2x larger, so the icon reads the same size as other app icons instead of ~20% smaller. SVGs, re-rendered PNGs, and the Omarchy kit templates plus prebaked/demo renders are updated; .icns files still carry the previous art (no macOS tooling on Linux).
- Replace the piano-camera icon set with Fog's corrected set: the top highlight fade and the glow behind it are drawn in the rounded plate shape itself instead of relying on clip-paths, so viewers that ignore clipping no longer show faint square corners at the top of the icon. The artwork is otherwise unchanged. This supersedes the sheen fade-in in the entry below.
- Install the variant's `AppIcon.svg` as the scalable hicolor icon. Docks prefer the scalable SVG when present, and install never wrote it, so a stale SVG could keep showing after a pick. Stale copies of the app's icon at sizes install never writes (22/24/48, left by old hand-installs) are removed for the same reason.
- Fix the piano-camera icon sheen: the top-light gradient started at full brightness exactly on the tile's top edge, which read as faint sharp corners at small sizes. The sheen now fades in below the edge in all nine variants; the SVGs and their re-rendered PNG iconsets are updated. The .icns files and preview sheets still carry the previous art (no macOS bundle tooling on Linux).
- Still motion keeps the selected visual program when transport crosses a chapter. A seek, chapter skip, or leaving still updates it.
- Canceling the theme gallery with Escape no longer changes the next theme cycle.
- SIGTERM restores canonical mode, echo, the cursor, and the primary screen.
- Reduced and still motion changes no longer rewind or skip the picture. Reduced motion continues from the current frame at 0.22×.
- Theme cycling and the gallery follow the active built-in. A live Omarchy palette is not treated as the last built-in, and Enter does not apply one until a built-in is chosen.
- Quit and Ctrl-C leave help and the theme gallery. Esc still returns to the stage.
- Pausing or resuming in still mode no longer replaces the held picture with the playhead. Seeks and chapter skips still update it.
- Seeks and chapter skips keep their direction on short shows and one-program reels. Unseeked loop wraps still advance forward.
- 256-color output is used only when `TERM` advertises `256color`.
- Show titles and details cannot inject terminal control characters into preview or raw-mode output.
- Wide and combining characters in a show title or detail stay on the fixed grid. CJK, emoji, and regional indicators become one cell; combining marks and zero-width Hangul jamo are removed.
- Arrow keys split across terminal reads resolve to navigation instead of Escape plus a letter. A lone Escape still closes overlays after a short silence.
- 256-color quantization uses the xterm cube levels (0, 95, 135, 175, 215, 255) and gray ramp (8 through 238). Black and white stay indexes 16 and 231 when those are nearer.
- 256-color output keeps the hue of dark, muted colors. Nearest-color matching sent them to the gray ramp because the cube has no dark muted entries, so Coupon Seance's violet sky rendered gray with stray blue and red specks. When the nearest entry is neutral but the color has visible OKLab chroma, the nearest cube entry of the same hue family (within 12° and 0.16 lightness) is used instead, and the hue choice ignores the dither so a flat field stays one color. The rule is shared with the chrome, so six built-in palette roles also take their hue in 256 colors: the broadcast, phosphor, and void borders and broadcast selection (blue or green, was gray) and the newsprint and marigold greens. Grays, near-black tints, and truecolor output are unchanged.
- Live Omarchy sync notices edits to the resolved palette, including a user or stock fallback, not only the applied state file.
- Restore the project roadmap at `docs/plans/PROJECT-ROADMAP.md`.
