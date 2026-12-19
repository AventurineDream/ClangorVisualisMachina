# Playing the V2 string studies

Save a file named `line.toml` in the checkout. Start with one note.

```toml
preset = "cello"
notes = [{midi=50, duration=1.3, velocity=0.54, vibrato_depth=0.1}]
```

```sh
uv sync --frozen --group dev
uv run python tools/strings/play.py line.toml ../line.wav
uv run python tools/strings/serein.py ../Serein.wav
```

Choose a fresh output name each time. The first command after setup writes a
peak-scaled mono audition. The second plays a 20-second trio into stereo with
a seeded room. To hear just the steel part of that trio, use

```sh
uv run python tools/strings/play.py tools/strings/serein.toml ../steel.wav --rig tools/strings/players.toml --member Steel
```

## At the Weir

Play the same six notes on one violin and then six. Hear the difference
first with plucks, then with bows. At 22.4 seconds, three players pluck
while three bow. At 28 seconds a 15-player arrangement answers the line.

```sh
uv run python tools/strings/weir.py ../At-the-Weir-III.wav
uv run python tools/strings/play.py tools/strings/cantabile.toml ../split.wav --rig tools/strings/desks.toml --member Split
```

The first command renders a 56-second stereo study at 32 kHz. The second
isolates the dry split section. Use [cantabile.toml](../tools/strings/cantabile.toml)
with `SoloBow`, `SixBow` or `Split` for six notes in four bow strokes.
Use [motif.toml](../tools/strings/motif.toml) with `SoloPizz` or `SixPizz`
for the plucked readings. Both use [desks.toml](../tools/strings/desks.toml).
The answer
has its own [score](../tools/strings/weir.toml) and [seating](../tools/strings/chamber.toml).

The two basses have independent lines. `Bass` plucks the beat and the
passing notes. `BassBow` holds the roots with 29–31 cents of vibrato on
stopped notes. Change `vibrato_depth` in semitones to widen the motion
and `vibrato_rate` in Hz to speed it up. The lowest open E stays steady.
To isolate the sustained line, use

```sh
uv run python tools/strings/play.py tools/strings/weir.toml ../held-bass.wav --rig tools/strings/chamber.toml --member BassBow
```

To give any of the bowed instruments a section, add this line above
the notes or put it on a player's card.

```toml
section = {players=6, pizzicato=3, timing_ms=25, tuning_cents=7, width=0.8, variation=0.7}
```

- `players` sets the number of independent instruments from 1 to 16 per part.
  Rendering time grows roughly in proportion to this count.
- `pizzicato` counts the players who pluck. Set it to 0 for all bows, or
  to the player count for all plucks. Plucking players attack every note.
  Bowing players preserve `technique="legato"` on touching notes on the
  same string. Omit the field to keep all written techniques, including
  switches between `technique="pizzicato"` and `technique="arco"`.
- `timing_ms` (0–60) limits early and late entrances. Chords and touching
  gates move together within each player's part. `tuning_cents` (0–25)
  spreads pitches above and below the part's tuning.
- `width` (0–1) spreads the chairs across stereo. `variation` (0–1)
  varies body modes, touch, vibrato and grain. Keep the member name and
  score seed fixed to repeat a take. Set both spreads and variation to
  zero for a unison control, and set width to zero for a centered pair.

## Three ways in

- Bow a line in [Undertone](../tools/strings/undertone.toml). For sul ponticello try
  `position = [[0,0.085]]`. For sul tasto try 0.31. Use a negative speed for
  an up-bow. Pass through zero to reverse. Leave force unset for a starting load
  that follows speed. For pizzicato set `technique="pizzicato"`.
- Strum [Hinge](../tools/strings/hinge.toml). Try `preset="parlor"`, then
  `preset="es-175"`. Six frets run low to high, with −1 for a skipped course.
  Positive `strum_ms` sweeps up in pitch, negative starts on the highest string.
  For fingerstyle use `contact={pick="finger",position=0.24}` on a note.
- Slide into [Tide](../tools/strings/tide.toml). The Frying Pan starts in
  C6. A bend adds semitones to every sounded string in the voicing.
  A single pickup name such as `pickups="horseshoe"` works at the top of the
  score. Use `pickups=[]` for the simulated body alone.

### Timing and playing

Each note starts after the previous gate's written duration unless you give
`time` in seconds. Use a shared time for double stops. Notes have a default
duration of 0.5 s. The file leaves two seconds for release unless you give a
total `duration`. A note ending lifts the bow or pick. To stop ringing, use
`articulation="muted"` or `"staccato"`. A note occupies a course through
its gate. The next independent attack damps the preceding vibration.

Write sounding MIDI (A4 = 69). For conventional double bass notation subtract
12 from written MIDI. An unspecified course prefers the highest playable open
pitch available. Give `voice="D"` on cello or `voice="D3"` on guitar to
choose the string. `fret` is the stop in semitones above that course, including
fractional positions, and replaces `midi`. A capo shifts the open notes and
shortens their scales. The original names remain stable.

Controls are pairs of gate fraction and value in increasing time order.
Use `pitch` for absolute MIDI or `bend` for relative semitones. Other curves
are `speed_m_s` (−2 to 2), `force_n` (0–8 N), `position` (0.035–0.95 of
the speaking length from the saddle), `mute`, `hair` and `rosin` (0–1).
For a simple portamento use `glide_from` and `glide_seconds`. Vibrato uses
`vibrato_rate` in Hz, `vibrato_delay` in seconds and `vibrato_depth` in
semitones. Open pitch is the lower limit. For a separate bowed note with
vibrato, the player prefers a stopped string with room for both halves
of the motion. For example, A4 on violin can move to the D string. Set
`voice="A"` to keep it on the A string. The bow eases in and out and
drifts toward the bridge during the stroke. Set a `position` curve to
take control of that travel. Techniques include `detache`,
`spiccato`, `tremolo`, `pizzicato`, `slap`, `palm-mute` and `harmonic`
(the octave above the given base). On touching gates of the same course,
`legato`, `hammer`, `pull`, `slide`, `bar` and `bend` preserve vibration.
Give slides and bends their own pitch path. Hammer and pull add a small impulse.

### Shape a bowed note

Try these lines inside a single `[[notes]]` entry. The player leans into
the middle of the stroke, then narrows the vibrato as the bow lifts.

```toml
bow_speed = [[0,0.62],[0.4,1.14],[1,0.15]]
bow_weight = [[0,1.24],[0.4,1.03],[1,0.79]]
vibrato_depth = 0.26
vibrato_scale = [[0,0.2],[0.46,1],[0.81,0.22],[1,0]]
release_ms = 330
```

Each pair gives a fraction of the note and a multiplier. `bow_speed`
and `bow_weight` run from 0 to 2. Speed replaces the default swell while
retaining each player's base speed and direction. Weight scales the normal
force after the speed change. Choose either relative or absolute control
for each quantity. The absolute curves are `speed_m_s` and `force_n`.
`vibrato_scale` runs from 0 to 1 and shapes the depth after the usual
delay and onset ramp. `release_ms` (1–1000) sets the time spent lifting
within the gate, capped at the gate length. A slur skips the lift until
the last note of the stroke. These four controls apply only to bows.

## Keep a sound

Copy [players.toml](../tools/strings/players.toml) into a local band sidecar.
One named player can recall a construction, strings, setup, body modes,
contact and pickups without altering anyone else's defaults. A selected player's
fields override matching score fields. Keep the remaining score fields compatible
with the selected instrument. The controls below belong to the opt-in adapter.

```toml
[players.Guest]
preset = "telecaster"
pickups = [
  {name="vintage", position_mm=148, wiring="parallel", volume=0.6},
  {name="tele-bridge", position_mm=39, volume=0.4, balance={E2=0.86}}
]
[players.Guest.build]
mass_kg = 3.45
[players.Guest.strings.E2]
gauge_mm = 1.14
construction = "flatwound"
winding = "nickel"
[players.Guest.contact]
angle_deg = 24
pick = "nail"
```

The Python boundary is `studio.strings.performance.load_take(path, member, rig=path)`
with pathlib paths. Call `take.render(44100)` to get dry mono floats or a
`(frames, 2)` stereo array when `section` is present. The score inside is a Studio `PerformanceScore`.
`preset(name)` resolves an immutable instrument for Python callers. For an
existing Studio part, pass its score, member name, instrument setup, body,
contact, a tuple of pickups and one `Gesture()` per member note to `Take`.
The first [string experiment](studio.md#physical-string-study) remains
available for comparison. The separate global preset system and `cvm render`
continue to use the original voices. Integration of sidecar recall into shared
band cards is pending coordination with the V2 owner.

## Instrument map

Bowed courses are violin G3 D4 A4 E5, viola C3 G3 D4 A4, cello C2 G2 D3 A3 and double-bass
E1 A1 D2 G2. Use the names `violin`, `viola`, `cello` or `double-bass`. Edit
length, width, ribs, arch, plate and afterlength in mm. The [build definition](../src/clangor_visualis_machina/studio/strings/bowed.py)
also exposes stock density and stiffness, soundpost, bridge, fingerboard,
tailpiece and losses. These are estimates scaled from a cello.

For `preset="harp"` use MIDI courses C1–G7 (24–103). Courses ring together
until damped, struck again or faded out. Use `articulation="muted"` for
a short pluck or `technique="harmonic"` to sound an octave higher within
range. Set contact position, attack time and width per note. The harp uses
two slightly detuned planes of vibration and estimated soundboard modes.
It has no pedal mechanism, fingering checks, bowed stroke or pitch curves.

For acoustics, the dimensions below are illustrative mm. U, W and L stand
for upper bout, waist and lower bout. Maker names overlap.

| Preset | Also accepts | U / W / L | Length × depth | Scale | Join |
|---|---|---|---|---|---|
| `travel` | `mini` | 225 / 182 / 304 | 395 × 83 | 580 | 12 |
| `parlor` |  | 235 / 193 / 323 | 465 × 96 | 610 | 12 |
| `0` | `concert` | 241 / 200 / 343 | 483 × 104 | 632 | 12 |
| `00` | `grand-concert` | 259 / 216 / 363 | 480 × 105 | 632 | 14 |
| `000` | `auditorium` | 286 / 235 / 381 | 492 × 105 | 632 | 14 |
| `om` | `orchestra-model` | 286 / 235 / 381 | 492 × 105 | 645 | 14 |
| `grand-auditorium` |  | 292 / 229 / 406 | 508 × 117 | 648 | 14 |
| `0000` | `m` | 298 / 245 / 406 | 511 × 105 | 645 | 14 |
| `grand-symphony` |  | 305 / 245 / 413 | 508 × 119 | 648 | 14 |
| `grand-orchestra` |  | 311 / 260 / 419 | 524 × 127 | 648 | 14 |
| `dreadnought` | `square-shoulder` | 292 / 273 / 397 | 508 × 124 | 645 | 14 |
| `slope-shoulder` | `slope-shoulder-dreadnought` | 284 / 265 / 406 | 512 × 123 | 629 | 14 |
| `advanced-jumbo` | `rounded-jumbo` | 288 / 259 / 406 | 515 × 123 | 648 | 14 |
| `jumbo` |  | 305 / 248 / 420 | 521 × 122 | 648 | 14 |
| `super-jumbo` |  | 318 / 260 / 432 | 533 × 127 | 648 | 14 |
| `classical` |  | 283 / 238 / 367 | 486 × 99 | 650 | 12 |
| `flamenco` |  | 283 / 238 / 367 | 486 × 91 | 650 | 12 |
| `archtop` |  | 305 / 248 / 432 | 524 × 92 | 648 | 14 |

Start with the nearest outline, then edit `[build]`. A twelve-fret small
body can have `join=12`, `cutaway=true`, `depth_mm=96`, `top="cedar"` and
`sides={gpa=9.1,kg_m3=510,loss=1.08}`. Use `top`, `back`, `sides` and
`neck` independently. Bracing choices are x, scalloped, parallel, fan or
ladder. `hole_mm` is a diameter. Paired f-holes use an area equivalent.
`volume_l` overrides the tapered cavity estimate. Adjust `string_type` to
steel, gut or nylon and individual courses in `[strings.E2]` etc. Extend
[Acoustic](../src/clangor_visualis_machina/studio/strings/acoustic.py)
with a new outline or clone an existing one with `dataclasses.replace`.
Extra courses such as a twelve-string, resonator cones and harp guitars
need separate engineering.

| Electric presets | Construction |
|---|---|
| stratocaster, telecaster, sg, les-paul | Solid, pivot or fixed hardware |
| thinline-telecaster | Chambered |
| es-335 | Center block |
| es-150, es-175 | Hollow archtop |
| frying-pan | Aluminum C6 lap steel, C3 E3 G3 A3 C4 E4 |

Ordinary guitars use E2 A2 D3 G3 B3 E4. Change neck joint, stock, mass,
scale, bridge, saddle, nut, tailpiece and cavity in the
[electric build](../src/clangor_visualis_machina/studio/strings/electric.py).
A tailpiece affects the load. Use a bend for active vibrato-arm motion.
Stock comparisons include string-set and contact differences. Isolated
cavity changes are subtle through a magnetic pickup.

| Pickups | IDs |
|---|---|
| Low-output vintage, hot ceramic, mini and wide-range humbuckers | vintage, hot, mini, wide-range |
| Strat-style, Tele bridge, P-90 and horseshoe singles | strat, tele-bridge, p90, horseshoe |
| Under-saddle strip, individual elements and board contact | strip, saddles, contact |

Set `position_mm` from the saddle, `aperture_mm`, `height_mm`, `magnet`,
`resistance_kohm`, `inductance_h`, `load_kohm`, `cable_pf`, `tone` and `volume`.
Try 40, 90 or 145 mm for bridge, middle or neck. Dual coils have `spacing_mm`
and `wiring` of series, parallel or split. Use `phase=-1` to invert one path.
Magnetic pickups need steel or nickel in every course. Piezo controls include
`pressure`, `preamp_mohm` and `element_nf`. Electrical noise defaults to zero.
Placement and output scaling are approximate. Blend paths have independent
loads, with no shared passive rewiring. See [validation and limitations](strings-review.md).
