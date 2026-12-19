# Studio performance scores

Run `cvm render path/to/album` with FFmpeg and its libmp3lame encoder on PATH. Studio
reads one TOML file per movement from the album's `performance/` directory in
filename order. Name tracks with a zero-padded number such as `01.toml`.

```toml
title = "Example movement"
duration = 8.0
tempo = 104
beats_per_bar = 4
seed = 231
room_seconds = 0.45
key = "F dorian"

[[notes]]
member = "Iris"
instrument = "piano"
voice = "right"
time = 0.25
duration = 3.5
midi = 65
velocity = 0.68
pan = 0.15
pedal = true

[[notes]]
member = "Mica"
instrument = "sub-bass"
time = 1.0
duration = 6.5
midi = 41
bite = 0.2
bite_to = 0.6
glide_from = 39
glide_seconds = 0.2
```

Times are in seconds, and MIDI pitch can be fractional. Write each phrase as the
chosen performance, with distinct openings and the intended articulation,
voicing, rests, and dynamics. Pan ranges from −1 (left) to 1 (right), room send,
velocity, brightness, pressure and bite from 0 to 1. Use General MIDI pitches for
drum hits. For sustained instruments, vibrato rate is in hertz, depth in
semitones, and delay in seconds. Microtiming is a signed offset of up to 0.25 s.
Articulations include staccato, tenuto, ghost, muted, harmonic, and slide.

`key` copies the track doc's key, such as `"D dorian"` or `"Bb major"`, into the
native score. Play-along's key lock reads it to decide which notes a listener's
keys may play; a movement without one has its key estimated from the score.

Hand percussion is unpitched, so its MIDI number picks a stroke: `washboard`
taps on 69, scrapes on 73 (short) and 74 (long) and rings its cup bell on 56;
`cajon` plays a bass tone on 36, a fingertip on 37 and a wired slap on 38;
`brush-snare` taps on 38, accents on 40, clicks the rim on 37 and sweeps on 39
for the note's whole gate.

The command writes an MP3 and a native visualizer score JSON per movement, plus
`audio-qa.json`. It publishes the output directory after every movement passes
the audit. The default directory is `rendered/` inside the album. Use
`--output` to render into another new directory. Repeat renders of the same
input with the same dependency and FFmpeg versions produce identical files.

## Band rigs

Use `cvm render path/to/album --rig bands/rigs/B-02-drowning-collective.toml`.
With a rig, use the exact member name in each score event and omit
`instrument`, `pan`, `room_send`, and `microtiming`. The rig supplies those
values and maps score velocity to the member's dynamic range. An event can
also use a named production layer such as `Piano memory`. List only the
overrides allowed by that voice's `controls` array.

A band can reference its rig from its Markdown card with
`rig = "rigs/B-NN-band-slug.toml"`. The registry checks the rig version, band
ID, roster, expression bounds, and production layers. The room seed fixes
the impulse response independently of the track seed. Change a band's room
or a member's instrument and core settings in the rig alongside the band
doc.

## Physical string study

For the newer family, continuous bow and pickup controls, see [Playing the V2 string studies](strings.md).

From the checkout, write four mono 44.1 kHz PCM WAVs to a **new** directory outside Git:

```sh
uv run python tools/strings/audition.py ../renders/afterlight
```

Edit `tools/strings/afterlight.toml` for the phrase and `tools/strings/setup.toml` for
the instrument. `--score`, `--setup` and `--member` select other files and players.
Compare `pluck-bridge` with `pluck-fingerboard`, then the two `bow` takes. Only
the contact point moves within a pair (8.5% vs 31% of the speaking length from
the saddle). The open D at 4.46 s rings alone after the bow lifts at 5.94 s.
There's no fade, room, compression or mastering. The writer reports raw RMS and
CPU seconds, then matches whole-file RMS by constant gain, not perceived loudness.

For a dry float stem, use `studio.strings.render_player(score, "Study")` for
a plain steel D3 pluck. Pass `setup=load_setup(path, "Study")` and
`contact=Contact("bow", position=0.12, width_mm=6, attack_ms=40)` for a bow.
Save other members' tables alongside `[players.Study]` in the band's own sidecar.
The adapter takes a regular Studio `PerformanceScore` (including one loaded with
a `BandRig`), **explicitly** revoices just that member, and returns mono before
panning or sends. A note's `voice` is a string name (empty selects the first).
The ordinary `instrument` is still what `cvm render` plays. No new global
instrument, rig fields, band-card schema or CLI registration is required.

- `time`, `microtiming`, `duration` and `midi` are normal Studio values. Use
  velocity for effort and pressure for bow force/edge. The gate ends bow contact,
  not vibration. `muted` and `staccato` touch the string at their shortened gate;
  otherwise let it ring. Different strings can overlap. Changing length damps
  the old note just before the next attack. The stop stays down until changed.
  This study uses sounding pitch, not a harmonic node model. Glide, vibrato,
  pedal, brightness, bite and mix settings aren't interpreted. Leave extra score
  time for decay. `seed` controls contact variation per string, not the Studio RNG.
- `Contact`: `position` 0.035–0.95, `width_mm` 0.2–15 (must fit between ends),
  `attack_ms` 0.1–5 for pluck release or 0.1–300 for bow onset; `noise` 0–1.
  The audition uses 1.8 mm / 0.38 ms for the pick and 7 mm / 62 ms for hair.
- Give each of 1–12 strings a unique `name`, `scale_mm` (250–1150),
  `gauge_mm` (outside diameter 0.15–3.5), `tuning_midi` (23–88, fractional OK),
  `damping` (0.25–5 times internal loss), `core` and `construction`. For `plain`
  omit `winding`; for `roundwound` or `flatwound` give its material too. Materials:
  `steel`, `nickel`, `bronze`, `phosphor-bronze`, `nylon`, `gut`, `synthetic`.
  Set `nut` and bridge `saddle` independently to `brass`, `steel`, `bone`, `wood`
  or `polymer`. Low `action_mm` (0.5–12) limits excursion, not pitch. `coupling`
  (0–1) sets shared bridge loading; zero isolates strings.

### What is modeled

In SI units, mass per length μ is density times filled area. A wound core
has 56% of the outside diameter; round and flat wraps fill 76% and 93% of the
annulus. Bending rigidity EI uses only the core's Young's modulus and its
circular second moment. Open length L and A440 tuning f determine tension
`T = 4 μ L² f² − π² EI/L²`. Retuning or changing stock recomputes T. For a
stop up to two octaves higher, hold T and solve the same equation for length
ℓ. With `B = π² EI/(T ℓ²)`, partial n rings at
`n f_stop sqrt((1+B n²)/(1+B))`. Limits on tension (3–350 N), core strain and
B reject implausible combinations; these are **not** hardware safety ratings.

The offline adapter accepts 16–96 kHz and up to 12 million frames per take.
Up to 80 damped modes per string roll off below the lesser of
14 kHz and 41% of sample rate. Loss increases with frequency, bending and end
encounters; stopping substitutes finger loss for the nut. A common dissipative
bridge transfers motion between strings without adding energy. A separate
generic body radiates the resulting force; its air and plate filters don't
feed back. A pluck releases a triangular displacement. A bow drives the same
bank continuously with a rounded periodic slip force plus seeded grain and
contact drag. Slip timing is prescribed, not emergent stick/slip: long strokes
can be too regular, with no true reversal, pitch wandering or failed capture.
Material constants, losses and body bands are engineering estimates, not fits to
recordings. The study uses no samples or external reference assets.

## Preview rendered movements

Set `scene` in the performance score to the scene key understood by the album
painter. Preview the stage against the rendered audio before bundling it, then
audit every movement against the visual group's style, as the album submission
gate does:

```sh
uv run python -m clangor_visualis_machina.viz.preview <family> 1 --rendered <album-dir>/rendered --live
uv run python -m clangor_visualis_machina.viz.preview <family> all --rendered <album-dir>/rendered --audit --style visual-groups/styles/<V-NN>.toml
```

A new visual group adds its own `visual-groups/styles/<V-NN>.toml`; any ID the
registry accepts loads, and `resin` and `bloom` stay reserved for V-05 and V-06.
