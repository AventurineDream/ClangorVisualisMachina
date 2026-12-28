# Native scene guide

Native album art is a new numpy-painted interpretation, not a port of the web
player or the former terminal glyph scenes. The 63 movements across ten bundled albums
share album-specific materials and palettes. Audio bands and instrument notes move geometry; seeds
keep repeat renders deterministic. Quiet passages and missing analysis retain
composed scenes rather than substituting fabricated signals.

## Coupon Seance — *Saturn Has a Dollar Store*

Deep space as a discount store: a parallax starfield, forward travel, and a
receipt-barcode spectrum connect seven movements. This album has no note score;
its seven-band audio analysis supplies the musical layers.

1. **Arrival:** approach a shaded ringed planet; Keplerian particles arrange the
   spectrum into concentric rings.
2. **Friction:** a rosin-dusted speaker cone draws changing Chladni nodal figures
   beneath bowed strings.
3. **Commerce:** advance between seven spectral shelf rows toward a distant planet.
4. **Pursuit:** the aisle becomes a rolling chase with travelling patrol beams,
   rather than blinking alternating lights.
5. **Memory:** one seven-partial string crosses the dark toward a small Earth.
6. **Gravity:** an asymmetric accretion disc lenses the stars and receipt strip.
7. **Return:** recede above Saturn while roughly forty seconds of spectrum travel
   outward through its receipt-like rings.

## Drowning Collective — *Are We Fish?*

Ink suspended in a water column: piano voices place pigment, bass heaves the
lower membrane, percussion disturbs grains, and slow light reveals the flow.
These are abstract water paintings, not literal fish.

1. **An Uneven Kindness:** a branching plume with an uneven passage in the current.
2. **The Bass Asked First:** a left-hand bass question answered by pigment and a
   turning shoal of small dashes.
3. **Current Without a Shore:** long lateral streaklines cross boundless water.
4. **Where the Downbeat Went Under:** opposing vertical currents meet along a
   sinuous shear seam.
5. **Two Notes, Then Air:** two small notes leave an unfinished contour and bubbles
   in a mostly empty composition.
6. **The Water Learns Major:** the first water returns, gradually admitting amber
   from above after the score's major marker.

## Nurse Log — *The Ground Moves Anyway*

Weighted rainforest layers sit above a heaving ground. Fog separates trunks;
harp and reeds trace small lights, and the score's sections shape density.

1. **Root:** a branching cutaway grows beneath compressed, gently heaving soil.
2. **Rain:** three rain depths pass ferns, splash crowns, and ground ripples.
3. **Spiral:** an irregular trunk cross-section turns against its outer root ring.
4. **Canopy:** branching crowns open around an off-center breathing sky gap.
5. **Spores:** seedlings grow from a fallen log beneath one shaft and spore tails.
6. **River:** the ground becomes a braided flow between breathing fern-lined banks.

## Quiet Machinery — *The Atlas of Unlit Rooms*

Mostly black sculptural rooms: copper carries warm strikes, glass cool sustained
rims, wind bends space, and bass supplies weight. Dust belongs inside light.

1. **Aperture:** torn light and a damped copper pendulum.
2. **Crossing:** two seven-panel folded screens and multiplied overlap shadows.
3. **Orbit:** a flared, engraved bell with decaying rim modes.
4. **Lattice:** oblique Voronoi salt plates, widening faults, and halite vertices.
5. **Void:** an almost empty plaster room holds one small warm light.
6. **Dawn:** a seven-fork aerial opens a copper horizon, then closes to one point.

## Nurse Log — *The Forest Has a Pocket*

A pocket of the same forest, drawn as a groove-locked picture: a root lattice, hinged
rain, a bent bark spiral, elbowed canopy branches, fern spaces, and a braided river.
Geometry follows picture time and smoothed envelopes; score notes place only small marks.

1. **A Root Learns the Offbeat:** a rectilinear root lattice grows, and the bass takes root
   at its nodes.
2. **Rain in the Hinges:** slanted rain passes seven hinges whose knuckles flex with the snare.
3. **Bark, Bent Light:** a three-arm spiral unwinds and bends with the guitar's weight.
4. **The Canopy Has Elbows:** branches hang from the top edge and turn at right angles on a
   shared grid.
5. **Five Spaces for a Fern:** five fern spaces sway on a five-beat cycle while spores climb.
6. **The Forest Has a Pocket:** nine strands braid toward one horizon, locked to a four-beat pocket.

## Drowning Collective — *The Shape That Stays*

The `undertow` family keeps aquatic pressure tactile and asymmetric: thick mineral
bodies, two independent piano currents and consequential black interruptions.
Iris's `right` and `left` voices remain separate queries; Mica moves pressure mass,
Pax opens fractures, and piano-derived memory is a production layer, not a member.
Smoothed audio envelopes deform geometry rather than beat-synchronized light.
Seeded compositions remain visible without analysis, and Stage preserves exact holds.

1. **A Handhold in Moving Water:** two fine routes pass a heavy split body.
2. **The Low Voice Keeps the Question:** off-center pressure chambers give the bass a complete sentence.
3. **Five Ways Past the Same Shore:** long lateral planes leave space between five-beat phrases.
4. **A Fault Held Gently:** opposed vertical currents meet at a black shear.
5. **Leave the Basin Unfilled:** a spare curled basin protects its empty center and two filaments.
6. **The Shape That Stays:** braided routes return around an opening of restrained amber.

```bash
uv run python -m clangor_visualis_machina.viz.preview undertow 1 --at 60 --out /tmp/undertow.png
uv run python -m clangor_visualis_machina.viz.preview undertow 6 --motion still --sheet 4 --out /tmp/estuary.png
```

## Drowning Collective — *Buoyant*

The band's dance record reuses the `undertow` material (mineral bodies, two piano currents, black
cuts) in eight new compositions, keyed by the scene slugs in the A-03 track docs. Each shares one
grammar so a groove can be read at a glance:

- **Bodies** are engraved and lit from above, with a pale rim and a soft shadow on the floor.
  Several bodies in one scene merge into one field, so they touch rather than overlap.
- **Piano currents:** the left hand is a grey current low in the frame and the right hand a teal one
  above it, each drawn note by note at its pitch with a faint memory of the last few seconds.
- **Bass** is carved into a body or drawn as a channel, so held notes read as weight, not light.
- **Beat slots** are one hollow ring per beat of the track's meter (four, seven, five, nine and so
  on), filling as this bar's drum hits land. Snare and kick hits leave short cracks.

Score sections
drive their large gestures, eased in from the previous section so a seek rebuilds the same frame;
still motion ignores sections and keeps each composition's default picture. Restrained amber
appears only as a drawn line or rim in the sections a track names, never as a flash.

1. **Borrowed Light:** a surface line bends toward a tilted body in every hook; an amber seam
   lines the bend in Hook3 and Hook4, and the verses' missing fourth kick leaves its slot hollow.
2. **Shoal in Sevens:** seven small bodies in groups of two, two and three, turned by the riff;
   the Outro removes one body per bar.
3. **Slack Water:** a heavy body rocks 3+2 and freezes in the Stops, where each gap note leaves a
   teal point in a row.
4. **Up for Air:** a large body rises one step per note of the Space's melody and stays a fixed
   step higher; the bass's glide climbs the frame as one line.
5. **Lopsided Swim:** a long swimmer strokes three short and one long per bar; the field tilts in
   the Bridge, where the two currents join and step down.
6. **Hole in the Reef:** a reef's central opening widens up the Ladder and holds at its widest
   through the two silent bars.
7. **Three Moons, One Tide:** three bodies hold the key centres; the ostinato's loop circles the
   one in the current key, and the F body takes an amber rim in the last bar.
8. **Everybody Float:** a cluster lifts in the hooks, keeps rising once the kick leaves, and
   floats clear of the floor in the Coda with an amber edge beneath it.

```bash
uv run python -m clangor_visualis_machina.viz.preview Buoyant up-for-air --at 120,180 --out /tmp/up.png
uv run python -m clangor_visualis_machina.viz.preview Buoyant 6 --motion still --out /tmp/reef.png
```

## Coupon Seance — *Buy One, Haunt One Free*

Album two's perihelion shop, drawn as orbit rings, a crooked store grid and a ghost's memory
trace, separate from the A-01 starfield. Rings follow the bass register; keys voicings sit
on the orbit as points, with side-slips a step off it; violin and theremin leave fading lines.

1. **Doors Open at Perihelion:** flat, tilted rings around a warm sun core.
2. **Buy One, Haunt One Free:** the rings open slightly, and a tapered ghost sheet passes with a
   dimmer copy behind it.
3. **Price Check on Aisle Infinity:** a perspective aisle grid follows the 7/8 bar's 2+2+3 groups
   under three ceiling tubes.
4. **The Ghost in the Coin Return:** a tilted coin over a return slot, with coins falling back
   through the memory trace.
5. **Layaway for a Dying Star:** the orbit contracts toward a dimming star above a rail of tags.
6. **We Kept the Change:** the rings reopen into arcs and the keys scatter outward as change.

## Quiet Machinery — *Instruments for Measuring Dusk*

Six room-scale instruments, each in its own geometry and apart from the A-01 rooms sculptures.
Bass and air set the base geometry; vibes, clarinet and flute shape their envelopes, and
marimba and percussion place marks that ramp in rather than stepping on their onsets.

1. **The Cell Returns at Dusk:** an iris of nine blades opens with the vibraphone; marimba cell ticks ring its rim.
2. **Two Reeds Cross the Sheet:** two ribbons cross left of centre, the clarinet low and warm, the flute high and cool.
3. **A Bell Learns to Wait:** a glowing bell body that the vibraphone decay fills; each vibes note rings its plane.
4. **Salt Fault, Seven Steps:** seven salt fault lines slip with the bass; marimba notes leave copper crystals.
5. **The Warm Room Opens a Window:** a one-point room whose back window widens across the track; flute light spills out.
6. **Antenna, Lit:** a guyed mast whose head sways in picture time, rings on accented percussion, and lights late.

## Coupon Seance — *More Room to Move*

A-03 develops the orbital language into six material architectures rather than six thin
diagrams. The reference pass compared all 49 A-01/A-02 movements: Coupon Seance's projected
rings and Chladni detail, Drowning Collective's filament/pressure contrast, Nurse Log's
layered depth and negative spaces, and Quiet Machinery's engraved sculpture and iris geometry.
Those are composition references, not copied scenes. A-03 retains its own score-derived
portals, moon exchange, missing landing, metric wedge, pleated return and unclosed horizon.

1. **A Little More Gravity:** paired three-shell portals with radial ribs and woven bow cloth.
2. **Leave Room for the Moon:** unequal double orreries with engraved shells, latitude arcs
   and a suspended violin bridge; B sections exchange their diameters.
3. **The Floor Has Other Plans:** suspended three-layer landings over a crooked grid;
   Break bars 3–4 withdraw the middle landing instead of merely making it darker.
4. **One Step Outside:** four concentric open shells carry curved four/seven-cell iris vanes.
5. **Velvet Has a Memory:** a stitched, four-layer pleated canopy rests within open rings;
   the violin's phrase duration deepens the fold.
6. **Nobody Closes the Sky:** the first portals return as a receding colonnade above five
   woven horizon strands, with the completed bow arc extending during the free Coda.

Material grain is cached per canvas size. Fixed object-space shading and engraved lips make
depth readable; musical events change positions and geometry, never gains or full-screen light.
Seven-filament ribbons use shared pitch bends and duration-shaped width, with cross-threads
attached to the same cloth. Reduced scales geometry travel, while Still keeps the complete
section-entry composition. Dashed orbits, solid ribs, woven cloth and square keys remain
distinct in monochrome. The same score time remains deterministic across seeks.

## Nurse Log — *Sunlight in the Rot*

A-03 pairs Nurse Log's dance-forward six-piece groove with a dedicated botanical-clockwork engine
(`_RotMachine` in `viz/albums/pocket.py`). Set inside high-contrast nurse-log chambers with
fBm wood-grain shading, recessed dark cutouts, angled sunlight shafts, background cedar trunks,
falling rain and rising spores, each movement wires all six musicians (`bass`, `guitar`, `drums`,
`harp`, `tenor`, `baritone`) and the score's section architecture (`B1`/`B2` harmonic lifts and
`Open`/`Break`/`Pocket`/`Drop`/`Counter`/`Kit` clearings) to distinct moving mechanisms:

1. **Dew on the Downbeat (`canopy-gears`):** twelve shaded wooden root-gears with ten meshing brass
   idler pinions, six vertical taproot pistons with eccentric crank rods, six rain chutes with top
   diverter gates and twenty-four hinged fern-leaflet shutters, dual arched root-bridge rails, and
   opposed tenor/baritone horn shuttle carriages.
2. **Spores in the Pocket (`mycelium-switchboard`):** forty-eight rectangular spore relays with
   cross-diagonal contact latches and sub-bass pins flanking a hollow central clearing with vertical
   guillotine hatches, a central seven-point compass rose and guitar Solo pointer, braided
   three-strand mycelium buses, twin six-piston cylindrical saxophone valve banks, and a seven-node
   top bark ratchet counting the seven-bar phrase turn.
3. **Fern Line Express (`rain-corridor-shuttle`):** a multi-level elevated viaduct with six
   cross-hatched monorail tracks, sixteen milepost blocks, five diagonal track-switch arms, six
   articulated 12/8 express shuttles, three arched bridge portals with double-hinged Db major rain
   louvers, twin Warren-truss vine semaphore towers for tenor and baritone calls, and four
   under-deck waterwheels fed by deck flumes above a braided stream.
4. **Root System Disco (`taproot-turbines`):** eight spoked taproot turbines linked by horizontal
   root-manifold pipes across four pulsing vertical sap columns, four sliding upper skylight grates
   with internal louver slats, twin brass-and-wire harmonic shutters, twin multi-ringed crystalline
   mirror-dew pendulums driven by damped harp impulse responses, opposing horizontal baritone and
   fuzz pressure pistons, and graduated side sap gauges.
5. **Crooked Bark Step (`ring-lattice-carousel`):** seven concentric counter-rotating bark rings
   carved with asymmetric 2+2+3 notches (alternating solid and dashed rims for monochrome
   separation) around Quinn Reed's central baritone hub gear and three-strand Counter spiral braids,
   fourteen 2+2+3 radial spoke tracks, twelve articulated perimeter branch levers, seven dangling
   seed-pod counterweights on timber crane davits, and twin overhead reed shuttle rails.
6. **Clearings After Rain (`river-clockwork-canopy`):** five eight-blade canopy wind-vanes above
   retractable diamond-trellis sunlit lattice panels framing a central clearing pond of expanding
   concentric harp-dew ripples, six arched timber footbridges along the upper promenade, three
   five-strand braided river channels with six stepped bank sluice gates, and six distinct soloist
   hull vessels (diamond barge, twin-hull catamaran, hexagonal punt, crescent harp skiff, winged
   tenor sloop, baritone keelboat).

## Cover panel and now-playing chrome

Every bundled album shows its 1024×1024 cover in a panel at the left of the stage, after a two-column margin: the four A-01 albums and *The Forest Has a Pocket* (creator-selected covers), and *The Shape That Stays*, *Buy One, Haunt One Free*, and *Instruments for Measuring Dusk* (agent-proposed covers, approved at merge), plus the agent-proposed A-03 covers of *More Room to Move* and *Buoyant*, pending approval at merge. The panel keeps the image's proportions, uses at most 40% of the width, and is vertically centered on the canvas rows together with a caption: the album title in the album accent and the artist in the theme's muted color. The caption is dropped first when rows run short. The panel is omitted if fewer than six cover rows or a 30-column stage cannot fit. With square art and 2:1 terminal cells, it appears from 46 columns; taller cells may need more. Covers are averaged in linear light and Lanczos-resampled, so bright detail stays crisp instead of muddying. Half blocks draw them on every tier except ASCII, which uses printable characters. Color follows the color mode; `NO_COLOR` and `--no-color` draw them in glyphs with no color. An album record without a cover keeps the full-width stage.

While an album extracts, a splash shows its cover, letter-spaced title, and artist, with “Listening…” on the last row. Each movement then opens with a four-second title card at the stage's lower left: “MOVEMENT n OF N” in the accent above the title, on a scrim that darkens the picture beneath. In truecolor full motion it fades in and out; reduced, still, 256-color, and no-color show it without a fade. Movement changes crossfade the scenes with an eased (smoothstep) 1.5 s blend in full motion.

The album accent is the cover's dominant vivid hue, so Dusk reads amber and *The Shape That Stays* teal; without a cover it follows each movement's palette highlight. It is lifted until it reaches 3:1 contrast against the theme background. The transport rail brightens toward a half-cell playhead, with section ticks rising from the line. The status row reads state, clock, movement position, title, and section, with key hints receding in the muted color.

## Display and motion

Full motion lets each group choose the pace. Fast cuts, sweeps, rhythmic light pulses
and quiet holds can all follow the score. For a light pulse, shape the rise, area,
intensity and decay. Rehearse dense passages where pulses overlap. In reduced mode,
ease travel and soften the light response. Keep still mode exact. Check the fitted
cells with the 24 fps playback audit and use the separate 30 fps safety scan as
a second sampling cadence. Keep the existing flash limits in both.

`aav play --glyphs auto` detects the terminal. `AAV_GLYPHS` overrides auto; an
explicit `--glyphs octant|sextant|quadrant|half|braille|ascii` wins over it. Use `g`
to cycle if a font lacks a glyph. Large mosaics step down resolution to bound
sub-pixel work. `--no-color` uses ordered monochrome patterns; interactive cursor
controls are still emitted. The UI theme colors transport text; the album accent colors its rail and labels.

`--motion reduced` uses 0.22× picture time and reduced reactive gain. `--motion
still` holds a complete composition; `m` holds/releases during playback. Pause
also retains exact pixels, while transport can update. Seeks and movement changes
refresh the composition. Playback targets 24 fps; held transport targets 5 fps.

## Play-along layer

With play-along open (`Tab`), the listener's notes draw over every scene in its visual group's
look: Coupon Seance House Visuals (V-01) tilt orbital rings with a travelling satellite and bow a
ribbon while a note is held; Drowning Collective House Visuals (V-02) raise buoyant pressure bodies
that ripple at the surface; Nurse Log House Visuals (V-03) release spores and grow a swaying stem
for a held note; Quiet Machinery House Visuals (V-04) draw measuring traces whose apertures open
while held; Softtrail Cartography (V-05) extends map trails from note to note at constant light;
Hourglass Bloom (V-06) opens a wordless window whose mirrored petals unfold while a note is held
and fold into a tipping hourglass when it is let go.
Pitch class sets the column, so the screen reads like the keyboard, and register sets the height;
each instrument takes its own palette color. The layer sits after the tone map, so a paused or
still picture stays exact beneath it. Moving marks add at most 0.06 linear luminance per pixel,
glows at most 0.12 with a 0.25 s rise and a 1 s fall, and the layer adds at most 0.03 to the mean,
so rapid playing cannot flash the screen; `tests/test_playalong_visuals.py` runs every look through
the flash meter. Reduced motion slows and dims it, and still motion draws none.

## Coupon Seance — *Antiphons for Heavy Shoes*

The `vellum` family pairs Coupon Seance with V-02 (Silt Index and Nerve Current) under
the commission's rave-on-worn-paper direction: contorting stain pressure bodies and
unpainted paper voids, separate score currents and fractures per voice, and soft pastel
prism cones whose hues cycle as the geometry travels. Each movement keeps its written
axis — diagonal beams, an orbital notched wheel, a radial twelve-cone fan, and a depth
corridor of gong rings and kotekan lattices — and bold block-letter stamps name the
structural hinges. Quiet sections fold the cones toward the paper reserve; reduced
motion travels less far and still holds the captured frame.

```bash
uv run python -m clangor_visualis_machina.viz.preview vellum 1 --sheet 6 --out /tmp/vellum.png
uv run python -m clangor_visualis_machina.viz.preview vellum all --audit
```

## Preview and measurement

The dedicated native preview is separate from the abstract `aav preview`:

```bash
uv run python -m clangor_visualis_machina.viz.preview coupon 1 --at 12,60 --out /tmp/coupon.png
uv run python -m clangor_visualis_machina.viz.preview forest 2 --sheet 6 --size 190x45 --out /tmp/rain.png
uv run python -m clangor_visualis_machina.viz.preview rooms 3 --tier half --bench
uv run python -m clangor_visualis_machina.viz.preview aquatic 6 --live --from 144
uv run python -m clangor_visualis_machina.viz.preview coupon 4 --safety
```

Movement numbers are one-based. Preview uses real cached extraction, score, and
analysis, with silent fallback and a warning when analysis is unavailable. PNGs
need no pixel terminal protocol. Benchmarks report local costs; they do not
establish a universal frame rate. The live preview follows wall time without
playing audio.

### Rehearse two passages

Start with a lane list when you need the spelling of a score key. Use the album and
movement arguments above, or supply the family and a Studio render directory.
Movement numbers are positions in the sorted sidecars. Times are local seconds.

```bash
uv run python -m clangor_visualis_machina.viz.preview "Low Water Ward" 1 --lanes
uv run python -m clangor_visualis_machina.viz.preview FAMILY 1 --rendered DIR --probe-lanes --at 4,12,20 --size 80x24 --tier octant --lane-sheet ../lanes.png
uv run python -m clangor_visualis_machina.viz.preview FAMILY 1 --rendered DIR --rehearse 12 48 --seconds 5 --size 80x24 --tier octant --out ../pair.mp4
uv run python -m clangor_visualis_machina.viz.preview FAMILY 1 --rendered DIR --return-pair --size 80x24 --out ../return.mp4
uv run python -m clangor_visualis_machina.viz.preview FAMILY 1 --rendered DIR --flash-check --at 0,48 --seconds 3 --size 80x24
```

- `--lanes` lists actual lane keys, event counts, first onsets, voices, kinds and
  section times as JSON. It works with Studio score sidecars alone. A voice can
  belong to a differently named lane. For example, try
  `score.level("drums", t, voice="Pip Orra")` when the report shows that pairing.
  Add `--require-lane drums` to any preview to reject a missing or empty key.
  Repeat the flag for more keys. Playback still tolerates missing signals.
- `--probe-lanes` compares the displayed picture with each lane emptied in turn.
  The audio analysis stays intact. The default is 24 independent seeks across the
  movement. Use `--at` to sample your own cues. The report counts changed frames
  and gives the time and affected fraction of the strongest sampled response. A zero can mean a rest, a quiet
  effect, an audio-driven scene or a missed cue. Try a known attack. Full motion
  also reports unknown keys actually queried during those samples. Some painters
  intentionally check optional lanes. Add `--lane-sheet ../lanes.png` to see
  each lane’s strongest sampled frame, the same frame without those events and
  a gold mask marking exactly which pixels changed. The displayed percentage
  measures area. A tiny response can still be the focal point. A lane with
  no detected change shows the first sample and an empty mask.
- `--arc --seconds 5 --out ../arc.mp4` shows three moving panels side by side.
  The first starts 5% in, the second straddles the midpoint and the last ends
  5% before the close. Short tracks bring the outside panels closer to the ends.
  Each replay switches the audible panel. Use `--at 6,77,150` with `--arc` for
  three exact start times in seconds. Listen for what changes between them.
  Check the full movement separately, especially the opening and final seconds.
- `--rehearse A B` plays both pictures together twice, hearing A and then B.
  The mint line marks the audible panel. Each starts with the native preview
  warm-up. Choose a new MP4 path. FFmpeg with libx264 and AAC is needed. Each
  passage defaults to five seconds, rounded to the nearest frame at 24 fps.
  Both must fit the movement. A shared album mix uses the track’s media offset.
  A rehearsal is optional. Complete the full-track checks separately.
- `--return-pair` makes the same movie and prints the chosen times. It looks for
  repeated section names such as A and A2 or Chorus and Chorus reprise. With
  no label match it tries up to nine cues in the first third, looking for a
  later phrase with similar attacks. A positive `--from S` skips earlier
  sections and sets the starting cue for the score search. This assumes a
  steady tempo. It compares lane and pitch on an eighth-of-a-beat grid,
  counting shared attacks twice over both totals. It needs three matches
  and 50% overlap, preferring returns at least a third of a track apart.
  A loop can resemble a reprise. Use `--rehearse A B` for your own pairing.
- `--flash-check` samples three seconds at the opening, middle and end,
  or use `--at` for specific window starts and `--seconds` for length.
  Each window checks displayed half-block and octant output independently
  at 24 and 30 fps with real audio analysis. Exit 1 flags a warning. Inspect
  the JSON for tier, time and kind. Regional hits give one worst rectangle
  as `region_xywh` (left, top, width, height as fractions of the screen).
  Mean luminance warnings apply to the whole frame. Try changing just the
  affected threads, edges or timing. A clear sample says nothing about the
  rest of the song. Keep the full `--audit` and `--safety` runs.

The regional flash meter is a conservative regression heuristic over displayed
cells, with assumed region size and viewing geometry. It checks luminance and
saturated-red reversals plus a whole-canvas guard; it is **not WCAG certification
or a guarantee of flash safety**. Synthetic fixtures and real-audio runs must be
reported separately from visual inspection. No certification is claimed here.
