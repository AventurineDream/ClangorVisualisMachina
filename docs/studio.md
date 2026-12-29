# Studio performance scores

For a single performance, see the [score card](score-card.md) and
[complete example](examples/tide.toml). From a checkout with the lab, use
`cvm mix lab/tide.toml --rig lab/rigs/probe.toml --output take`.
A new directory receives mix.wav, the mastered mix.mp3 and mix.json. Optional
`--seconds` selects a prefix of at least half a second. The WAV keeps the
mix gain unless it needs peak headroom. MP3 mastering is independent.
Audition JSON reports each rendered member's dry bus RMS and integrated LUFS
before shared room, sidechain, limiter and loudness matching. A solo meters
only the soloist. Null LUFS indicates no measurable integrated loudness.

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

## Vesper grand piano

Choose `grand-piano` for an offline, physically modeled 88-key grand by Vesper
with Vincent. The original `piano` and `piano-memory` sounds keep their existing
voices. Studio builds the packaged C++17 source once per rendering process
using `c++` on PATH and a temporary directory that allows shared libraries.
Playing the finished audio needs no compiler. Expect slower than real-time
rendering since all 88 keys resonate, including the ones you never touch.

Try the [exposed keys](../tools/grand/performance/01.toml) and the
[trio](../tools/grand/performance/02.toml) from a checkout with FFmpeg.
Use fresh output directories.

```sh
uv run cvm render tools/grand --output /tmp/grand
uv run cvm audition tools/grand/performance/01.toml --member Keys --mode solo \
  --seconds 2.5 --synth hardness=0.65 --output /tmp/grand-touch
```

In the first take, listen for the pedal catching the fourth A after key-up.
A0 answers, the run climbs to C8, then ten keys land at 5.25 seconds.
In the second, both hands share the same cabinet through a change of harmony.

### A playable score

```toml
title = "Catch"
duration = 3.5
tempo = 120

[pedals]
Keys = [[0.26,0], [0.29,1], [1.5,0.5], [2.2,0.5], [2.35,0]]

[[phrases]]
member = "Keys"
instrument = "grand-piano"
pitches = [[45,52,60,64], 71, 69, 69]
beats = [0.5, 0.5, 0.5, 1]
velocity = [0.53, 0.64, 0.37, 0.72]
synth = { hardness=0.83, spread=1.1, bridge=0.265, gain=0.94, seed=1909 }
```

- Write sounding integer MIDI keys 21–108 in `[[notes]]` or `[[phrases]]`.
  Use key-down duration, velocity and timing for touch. Staccato and muted
  shorten the gate. Use overlapping keys or the pedal to join attacks.
  A repeat replaces the prior key-up without resetting the vibrating wires.
  One key cannot be struck twice on the same 48 kHz sample.
- Give each pianist one `[pedals]` lane of increasing `[seconds, lift]` pairs.
  Times are absolute even with a tempo curve. Lift is zero before the first
  point, linear between points, then held. Use 0 to seat the dampers, 1 to
  free them, and intermediate lift for partial damping. Held keys stay free.
  F♯6 through C8 ring without dampers. Leave time after the last strike
  for the tail, including any pedal release.
- Keep one synth setup, pan and room send per pianist. Use the same member
  for both hands or separate members for independent pianos. A member rig
  can set `instrument = "grand-piano"` and its own `synth` table. A named
  preset can replace that setup for the take. The score owns the footwork.
- The kernel runs at 48 kHz and returns stereo through Studio at 44.1 kHz.
  The stage gets the key gates and the score sidecar carries the separate
  pedal lanes. Pedal markings are not exported to MusicXML.

| Optional synth field | Range | Default | What to listen for |
| --- | --- | --- | --- |
| `hardness` | 0.5–1.65 | 1 | Felt stiffness and the front of the attack |
| `spread` | 0–2 | 1 | Beating between wires of a single key |
| `bridge` | 0–1 | 0.265 | Exchange of energy with unplayed strings |
| `gain` | 0.01–2 | 0.94 | Level into the mixer |
| `seed` | Unsigned 32-bit integer | 1909 | Reproducible differences between keys and cabinet responses |

The [original study](../experiments/piano-vesper/README.md) retains its
selected 18 keys and matched comparisons. It shares the packaged solver.

## Studio Room

A room is an optional local exchange for a school on one trusted installation.
Start with a stable school name, a session per album or trial and an artist
name per participant. Set these in each participant's own process. Commands
also accept `--school`, `--session` and `--as` after the action. Everyone
sharing the room uses the same data directory. Use a neutral session name
for a private first encounter and keep title-bearing material elsewhere.

```bash
export CVM_SCHOOL=Rehearsal CVM_SESSION=First CVM_ARTIST=Sketch
cvm room enter
```

Work in the returned private directory. Nothing there automatically appears
in the room. Choose a support preference at any time with `enter --support open`
(free exploration), `guided` (a few options) or `step` (one next action).
The preference follows that artist across sessions within the school.
`cvm room guide ID` offers a short prompt based on the shared file types and
cue. It reads metadata only. No model is invoked. Use the
[companion](../prompts/school-companion.md) without this tool when convenient.

### A picture can start a song

For example, the visual artist can share an editable drawing and a rendered
study. The drummer might score the landing or give the bounce a different
accent. Send that response back before fixing the form. Replace example
filenames and numeric IDs below with your own. IDs are printed on each post.

```bash
cvm room share "The jump lands here" bounce.svg study.mp4 --cue 1.5 --tempo 120
cvm room invite Player "Would you like to score this?"
```

In the willing player's separate shell, use the same school and session.

```bash
export CVM_SCHOOL=Rehearsal CVM_SESSION=First CVM_ARTIST=Player
cvm room enter --support step
cvm room history --after 0 --limit 2
cvm room guide 1
cvm room listen 1
cvm room respond 1 "Try this pickup" pickup.toml pickup.wav
```

A cue is in local seconds. Adding a constant tempo reports the zero-based
beat too (here, beat 3). For tempo curves, use the score clock. `listen`
writes read-only copies in a fresh private folder. Open them in your own
viewer or player. `fork` makes editable copies instead. Both show the source
post. `history` lists the session in order with author, time, parent ID,
message, cues and attachment names. For the next page, pass the last seen ID
to `--after`. A reply can also just be a message.

```bash
cvm room fork 3
cvm room jam 3 --rig path/to/rig.toml --reply answer.toml
```

The jam takes a full Studio score from the post. Use `--score NAME.toml`
when the post has several TOML files. It accepts the [jam](#jam-with-another-player)
options for replies, a challenge and window timing. It prints private output
paths. Offer a result only if you like it with
`cvm room respond 3 "A different landing" PATH/jam.wav PATH/jam.toml`.
The original is unchanged. Every post takes a snapshot of just the named
regular files. Include all needed source files explicitly. The room never
runs attached scripts. Inspect unfamiliar files before using them.

### Carry a thought to another record

Use the same school and artist with a new session and enter again.
A musician or visual artist can keep a connection, technique, unresolved
question or future plan. Each thought is optional. The author chooses what
survives. Reading a note never turns it into a commission instruction.

```bash
cvm room remember --topic unfinished -
# Type the note, then send EOF. A dash keeps the words out of shell history.
export CVM_SESSION=Next
cvm room enter
cvm room recall --topic unfinished
cvm room forget 1
```

`recall` without a topic shows that artist's notes across the school. Use
the returned memory ID for removal. These notes and private sketches stay
separate from shared posts, generated school pages and the album registry.

### Boundaries

All posts including invitations are visible to the session. An invitation
leaves a local message. It neither contacts anyone externally nor grants
permission. The artist name is a label, not a login. People or agents with
the same filesystem access can read the underlying files or select another
label. Use separate OS accounts or isolated workspaces for confidential
work and pass only chosen copies. A title-free listen needs an isolated
context if the room already gives the title away.

Local data lives under `$XDG_DATA_HOME/clangor-visualis-machina/rooms`
(default `~/.local/share/clangor-visualis-machina/rooms`). Keep it outside
Git and release folders. The SQLite database holds shared snapshots,
preferences and private notes. Desks hold working files and downloaded
copies. Keep the whole directory if moving the room between installations
with CVM stopped. Removing a note does not erase backups. The room
does not sync across machines or collect drafts for publication.

## Jam with another player

Start with a Studio score and a rig the players share. Give the next player
the editable score, a WAV and any wishes about reuse. They can send back
a small TOML file containing only `[[notes]]`, `[[phrases]]` or `[[drums]]`.
Each reply uses the original score's timeline. Reserve enough duration for
the answer and its tail. For four bars each in 4/4, start the second phrase
at beat 16. Use beat 32 to trade eights. For an overdub, play over the
original beats. Absolute note times use seconds.

For a short runnable exercise, save these as `call.toml` and `reply.toml`
in a fresh directory beside the checkout called `exchange`. The bass uses
a timed note and the keys enter after one bar.

```toml
title = "Exchange"
duration = 6
tempo = 120
seed = 51

[[notes]]
member = "Nico Rill"
time = 0
duration = 1.5
midi = 38
velocity = 0.5
```

```toml
[[phrases]]
member = "Lumi Vale"
beat = 4
pitches = [64, 65, 69, 62]
beats = [0.5, 0.5, 1, 2]
velocity = 0.48
```

From the checkout, with FFmpeg on PATH, try these passes.

```bash
RIG=bands/rigs/B-08-kite-socket.toml
D=../exchange
uv run cvm jam "$D/call.toml" --rig "$RIG" --output "$D/first"
uv run cvm jam "$D/first/jam.toml" --rig "$RIG" --reply "$D/reply.toml" --output "$D/duo"
uv run cvm jam "$D/duo/jam.toml" --rig "$RIG" --challenge "$D/first/jam.toml" --output "$D/compare"
```

Play `compare/jam.wav` and `compare/challenge.wav`. Does the answer change
how you hear the bass? Send the duo back to the first player. Repeat
`--reply` for multiple parts or start a new branch from any saved score.
A reply may use `answer` to reference a named gesture in the original.
Keep shared settings in the base score. For changes to existing parts or the
clock, edit a separate full score with permission and pass it as `--challenge`.

Each run needs a new directory. It keeps complete editable scores and makes
short stereo WAVs from the same local `--start` in seconds. `--seconds`
defaults to 20 (range 0.5 to 30), shortened at the earlier ending. Pick a
window with sound in both versions. The excerpts share a loudness target
with 2 dB of peak headroom. `jam.json` records the window, target, gains and
members in each score. Send the matching rig separately. Version choices,
permissions and artist conversations stay with the people involved.

## Rehearse a handoff

`cvm handoff` plays the two bars before and the two starting at a change of
player. You name the roles. Either part may rest or continue as accompaniment.
The [optional school companion](../prompts/school-companion.md) includes short
prompts for deciding what to try next.

For Olin’s entrance in “Gum Stone Switchback” use a fresh output path.

```bash
uv run cvm handoff albums/B-05-*/A-01-*/performance/04.toml \
  --rig bands/rigs/B-05-*.toml --from "Neri Coil" --to "Olin Reed" \
  --bar 17 --pair --output /tmp/gum-handoff
```

- `mix.wav` plays the ensemble. `--pair` adds `pair.wav`, a separate render of
  those players with the same boundaries. Loop either in a player. The two
  views share a loudness target when measurable. Removing other parts can
  change the room and bus processing. Use the full mix to judge balance.
- `handoff.json` lists absolute track seconds, one-based rehearsal bars,
  zero-based indices, attacks, held pitches and rests. Here bars 15–18 run
  from 32.308 to 41.538 seconds. Olin enters 0.302 seconds after the cue.
  The outgoing gate end is the latest held end among notes starting before
  the change and reaching the window. The incoming attack is the first one
  at or after the cue within the window. Missing events are null. A gate end
  excludes the decay. Listen for ringing strings and room sound.
- Replace `--pair` with `--cues-only` for timing without audio or FFmpeg.
  The score's tempo curve drives the bar clock. The window shortens at track
  edges. Audio follows the Studio audition range of 0.5 to 30 seconds.
  Respiratory performances can require rendering the entire score.

## Kit auditions

Run `cvm audition` with FFmpeg installed to hear four bars of drums on their own
and with electric bass and keys. The default destination is a new `audition/`
directory. Each perspective gets three 44.1 kHz stereo WAV files and a common
loudness target. A single `audition.json` lists each file, member, passage,
target and applied gain. The command operates offline and leaves the rig, score
and published recordings untouched.

| Kit | Character |
| --- | --- |
| `studio` | Original renderer. Existing performances use this by default. |
| `felt` | Lower tuning, shorter ring, soft beater and a prominent snare head. |
| `chrome` | Higher tuning, longer cymbal wash and a sharper wire sound. |

To give a drummer a kit, set `kit = "felt"` or `kit = "chrome"` beside
`instrument = "drums"` in a new rig member or an unrigged note. The rig fixes the
default kit. A named band preset can select another kit, and an audition can
try alternatives temporarily. For example, from the checkout
you can compare the three kits on the same passage of Velvet Acacia’s fourth track.

```sh
uv run cvm audition albums/B-05-*/A-01-*/performance/04.toml \
  --rig bands/rigs/B-05-*.toml --start 39.175 --seconds 8 \
  --kit studio --kit felt --kit chrome --output switchback
```

Omit `--kit` with a score to hear the written performance. `--member "Olin Reed"`
isolates the clarinet player on that track. Choose `--mode solo`, `--mode mix` or
the default `both`. Specify the member when there are multiple drummers or none.
A compact first listen for the built-in example is
`cvm audition --kit felt --mode solo --seconds 4 --output first-listen`.

### Playing the new voices

| MIDI | Stroke |
| --- | --- |
| 35, 36 | Low and standard kicks |
| 37, 38, 40 | Side stick, snare, higher snare |
| 41, 43, 45, 47, 48, 50 | Toms from low to high |
| 42, 44, 46 | Closed, pedal and open hats |
| 49, 57 | Crashes |
| 51, 53, 59 | Ride, bell and alternate ride |

Other notes retain their Studio sounds, including congas and timbales. Set a
long enough duration for a ringing cymbal. A closed or pedal hit damps the same
player’s open hats over 12 ms. Velocity shapes the attack and overtones. More
`pressure` shortens the ring, `brightness` opens the upper frequencies, and
`bite` adds stick or beater noise. These controls range from zero to one and
follow the same rig permissions as other instruments. Try a low-velocity
`articulation = "ghost"` between two accented strokes.

### Comparing fairly

Select 0.5–30 seconds. The audition re-renders a short window with a lead-in and
edge fades. It can differ from a finished master, especially on long sustained
notes and reverb tails. All kits in a perspective share a target of −16 LUFS or
lower when needed to leave 2 dB of true-peak headroom. Solo and ensemble targets
can differ. The tool preserves the other players’ random draws across kit changes.
It makes no selection and adds no round or requirement to the School process.

## Member presets

A musician can keep a named sound in the band's public Markdown card. A preset
belongs to that member and travels with the band document in future commissions.
Saving, auditioning and using it are independent choices. Keep published sounds
intact and use new names for variations.

For a band with a matching Studio rig, edit the opening TOML card directly or run
the following commands on your own band file. Substitute the real path and name.

```sh
cvm preset save bands/B-NN-example.md --member "Player" --name "Short fuse" \
  --kit felt --brightness 0.30 --pressure 0.88 --bite 0.75 --room-send 0.08
cvm preset list bands/B-NN-example.md --member "Player"
```

The save command validates the settings before appending a table. It refuses a
duplicate name for the same member. The list command returns JSON. A saved sound
looks like this inside the band card.

```toml
[[presets]]
member = "Player"
name = "Short fuse"
kit = "felt"
brightness = 0.30
pressure = 0.88
bite = 0.75
room_send = 0.08
```

Include at least one setting. All musicians can save brightness, pressure, bite
and room send in the range 0–1. The effect depends on the instrument. Only a
member whose primary instrument is `drums` can save a kit. Studio keeps its
historic drum synthesis and ignores brightness, pressure and bite. Its room
send, performance dynamics and articulations still work. On Felt and Chrome,
pressure damps the ring, brightness changes the upper spectrum, and bite
emphasizes the strike. These are continuous controls. The three examples in
the listening guide are points along that range. For individual pieces, see the
[kit builder](#kit-builder).

To recall a sound across a track, put this table after the top-level score
fields and before the first `[[notes]]` table.

```toml
[presets]
"Player" = "Short fuse"
```

An individual `[[notes]]` entry can instead include `preset = "Another sound"`.
The note chooses one preset. Missing fields inherit the rig defaults. Explicit
note controls allowed by the rig take priority. No preset can change player
identity, instrument, timing, pan or the permitted velocity range.

Pass the band's `--rig bands/rigs/B-NN-example.toml` to both render and audition.
CVM reads the same-stem Markdown file one directory above the rig. To compare
saved settings for a passage, use the following command with two existing names.

```sh
cvm audition performance/01.toml --rig bands/rigs/B-NN-example.toml \
  --member "Player" --preset "Short fuse" --preset "Another sound" \
  --start 12 --seconds 6 --output compare
```

The comparison temporarily selects each sound for that member across the
passage. It preserves permitted note-level controls. Files are numbered in
command order and `audition.json` maps them to the saved names. No take is
chosen automatically. The Studio publication digest includes only the
referenced sounds. Saving another sound leaves existing album digests alone.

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

## Kit builder

To try one idea, compare two eight-second takes without editing anything.

```sh
cvm audition --kit felt --part snare.wires=0 --mode solo --output try-wires
```

Take 01 uses the stock kit and take 02 uses the custom snare. You can use a score,
rig and member as above. Choose a passage that plays the edited pieces. Use one
`--kit` or one `--preset` with `--part`. To compare two custom sounds, save them under distinct
names and repeat `--preset`. Plain `--kit` puts the stock pieces back for that
audition only. The member decides whether to keep anything.

```sh
cvm preset save bands/B-NN-example.md --member "Player" --name "Low light" \
  --kit felt --part kick.diameter=24 --part snare.kit=chrome \
  --part snare.material=brass --part snare.wires=16 --part hats.alloy=b20
```

The same settings can be written directly into the public band card.

```toml
[[presets]]
member = "Player"
name = "Low light"
kit = "felt"
parts.kick.diameter = 24
parts.snare.kit = "chrome"
parts.snare.material = "brass"
parts.snare.wires = 16
parts.hats.alloy = "b20"
```

An explicit `kit = "felt"` or `kit = "chrome"` in the preset supplies the base.
The first field on a piece enables its custom synthesis, including natural decay.
Untouched pieces retain their stock engine. For a one-variable test, include the
same pieces on both sides and change one field. Try 0 versus 32 wires on two
otherwise identical snares. Use separate presets per note to change strike
position or implement during a phrase. Rig locks and performance controls apply.

| Piece | MIDI keys | Diameter in inches |
| --- | --- | --- |
| `kick` | 35, 36 | 14–30 |
| `snare` | 37 rim, 38, 40 | 8–18 |
| `floor_low`, `floor_high`, `tom_low`, `tom_mid`, `tom_high`, `tom_top` | 41, 43, 45, 47, 48, 50 respectively | 6–22 |
| `hats` | 42 closed, 44 foot, 46 open | 8–18 |
| `crash` | 49, 57 | 8–24 |
| `ride` | 51, 53 bell, 59 | 14–28 |

All ranges include both ends. Controls are continuous except named choices and
wire count. Dimensions and materials are sound design mappings. They have not
been calibrated against specific physical instruments or microphones.

| Applies to | Field | Values and effect |
| --- | --- | --- |
| All | `kit` | `felt` or `chrome` selects the piece's tuning, decay and starting materials |
| All | `diameter` | See above. Larger lowers the pitch |
| All | `damping` | 0–1 from ringing to dry |
| All | `stick` | `felt`, `wood`, `nylon`, `steel` from soft to hard |
| All | `position` | 0–1 from center or bell to edge |
| All | `mic` | 0–1 blends a close pickup with a filtered pickup and three early reflections |
| All | `room_send` | 0–1 overrides the shared room send for this piece. Requires positive rig room length |
| All | `variation` | 0–1 adds seeded changes to contact, tuning, damping and snare response |
| Snare | `sympathy` | 0–1 sets how strongly kick and tom hits excite the snare head and wires |
| Cymbals and hats | `shimmer` | 0–1 blends the earlier cymbal voice with clusters of beating partials |
| All | `level_db` | −36 to +6 dB before bus processing |
| Drums | `head` | `clear` (default), `coated` or `double-ply` changes attack, pitch or loss |
| Drums | `muffle` | 0–1 shortens ring and progressively filters high partials |
| Drums | `depth` | 2–24 inches changes air resonance, shell modes and sustain |
| Drums | `material` | `maple`, `birch`, `brass`, `steel` shift shell modes and losses |
| Drums | `tension` | 0–1 raises head pitch and reduces the initial bend |
| Snare | `wires` | 0–48 whole strands. Zero removes buzz. The rim stroke bypasses wires |
| Snare | `wire_tension` | 0–1 from delayed rattle to short snap when wires are engaged |
| Cymbals and hats | `alloy` | `brass`, `b8`, `b20` change pitch, loss and wash color |
| Cymbals and hats | `thickness` | 0–1 raises frequency and emphasizes narrow ringing modes |

Short score gates trigger a full stroke. Maximum lengths are 310 ms for closed
hats, foot and rim, 2.4 s for crash and ride, and 1.1 s otherwise. Use muted or
staccato to damp a stroke. A closed or foot stroke chokes that drummer's open
hats. Leave space at the end of a track for the last decay. Adjustments can
change shared bus processing, room and audition gain even though other voices
retain their original excitation.

### Strokes and microphones

All three new piece controls default to zero within a custom piece. Variation
preserves the player's timing, accents and written velocity. A fixed seed and
the same performance reproduce the same strikes. Sympathy uses the snare
settings on the *triggering* kick or tom's preset, including wire count and
head tuning. Zero wires leaves just the head response. Coupling stays within
one kit and follows the triggering voice into the mixer.

Try a saved preset against a temporary edit, then save a copy if you like it.

```sh
cvm audition performance/01.toml --rig bands/rigs/B-NN-example.toml \
  --member Player --preset "Low light" --part snare.sympathy=0.65 \
  --part ride.shimmer=1 --part snare.variation=0.55 --output compare-hits
cvm preset save bands/B-NN-example.md --member Player --name "Low light II" \
  --from-preset "Low light" --part snare.sympathy=0.65 \
  --part ride.shimmer=1 --part snare.variation=0.55
```

The copy keeps unedited settings, including other fields on the same part.
It is a self-contained snapshot of that member's preset. The original stays
unchanged. No new school task, tracking step or preset is required.

A drummer can use three independent levels from 0 to 1 on any kit. Store them
beside `kit` in the preset, or use the matching flags to audition a balance.
Temporary levels apply to all compared takes for the selected drummer.

| Preset field | Flag | Signal |
| --- | --- | --- |
| `close_mic` | `--close-mic` | Direct pickup, default 1 |
| `overhead` | `--overhead` | Spaced stereo pair with different arrival times across the kit, default 0 |
| `room_send` | `--room-send` | Existing shared room, independent of the other two faders. Piece sends still override this default |

The earlier per-piece `mic` control colors the source feeding all three channels.
A zero room length disables the wet return. The close and overhead faders leave
the room send unchanged. To try the built-in groove without a band document, run

```sh
cvm audition --kit chrome --close-mic 0.75 --overhead 0.5 --room-send 0.6 \
  --stems --mode solo --output drum-mics
```

Use `--stems` with `--mode solo` or `both` for a drums-only member. The audition
writes three stereo 44.1 kHz float32 WAVs for each solo, listed in
`audition.json`. They include the chosen levels, solo bus gain and fades.
Muted channels write silence. Import all three on the same sample at unity
gain with automatic normalization off. Their sum matches the solo within
16-bit rounding. The full mix has its own bus dynamics and loudness target.
Stem export uses the same 0.5–30 second audition window.

### Drum techniques

To put a drag on a backbeat, write a single note. The main hit stays on the
written beat. Studio schedules the two lighter strokes and exports each contact
to the native stage. Grace notes before track time zero drop out.

```toml
[[notes]]
member = "Player"
time = 1.5
duration = 0.18
midi = 38
velocity = 0.82
articulation = "drag"
```

| MIDI keys | Articulation | Gesture |
| --- | --- | --- |
| 38, 40 | `rimshot`, `cross-stick`, `sweep` | Head and rim together, a stick across the rim, or a brush sweep lasting the gate |
| 37 | `cross-stick` | The same wood click |
| 38, 40 and all six toms | `flam`, `drag` | One grace hit 31 ms early or two hits 62 and 34 ms early |
| 38, 40 and all six toms | `rebound` | Up to five decaying contacts within the gate. Allow 0.20 s for all five |
| 38, 40 and all six toms | `roll` | Alternate through the gate at `stroke_rate` hits per second, 4–32, default 16 |
| 49, 51, 53, 57, 59 | `edge`, `bow`, `bell` | Edge wash, body or raised bell on the same cymbal |

For hi-hats (42, 44, 46) use `openness` from 0 closed to 1 open and
`pedal_pressure` from 0 loose to 1 tight. Values apply per hit. A closed stroke
chokes that player's open hats. The default gap follows the MIDI key. Pressure
is independent of the existing `pressure` tone control.

In a rig, allow the fields you want in the drummer's `controls` list, for
example `controls = ["articulation", "openness", "pedal_pressure", "stroke_rate"]`.
A standalone score adds `instrument = "drums"` on the note. Each new gesture
opts that note into the physical voice, even with a stock kit. Earlier notes
retain their sound. Store head and muffle choices in the preset. Try
`cvm audition --kit felt --part snare.head=coated --part snare.muffle=0.3`.

The gestures are synthesized. A sustained roll cycles through up to sixteen
strikes with four accent levels. Brush speed follows one arc per note. Leave
enough time for the last stroke to decay before the track ends.

## Wavetable

This experimental Studio instrument plays offline. Set the member's rig
instrument to `"wavetable"`. A standalone note only needs the instrument,
member, time and duration. Use overlapping notes for chords. The same
musician can choose a different patch for each note.

```toml
[[notes]]
member = "Keys"
instrument = "wavetable"
time = 0.0
duration = 1.5
midi = 38
synth.bank = "prism"
synth.position = 0.65
synth.sub = 0.5
synth.cutoff = 640
synth.wobble = 2.0
synth.rate = 4
```

With a rig, put the `synth.*` fields on a named band preset and recall it
with `preset`. Rig scores keep the instrument and patch locked to the owner.
You can leave the instrument at its defaults or specify one field at a time.

```sh
cvm preset save bands/B-NN-example.md --member Keys --name Ice \
  --synth bank=glass --synth position=0.3 --synth release=0.65
cvm preset save bands/B-NN-example.md --member Keys --from-preset Ice \
  --name Thaw --synth second=vowel --synth blend=0.45 --synth sweep=0.6
cvm audition performance/01.toml --rig bands/rigs/B-NN-example.toml \
  --member Keys --preset Ice --preset Thaw --mode solo --output hear-keys
```

Each bank holds nine original periodic frames. `prism` builds a bright saw-like
spectrum from a nearly pure tone. `reed` narrows a pulse. `glass` moves groups
of harmonics and `vowel` sweeps two spectral peaks. By default both oscillators follow the
same scan and low-frequency oscillator (LFO). The sub is one octave below A.
The available harmonics are capped for the highest pitch in the note. An
oscillator above the pitch limit is silent. Drive runs at twice the sample rate.

| Field following `synth.` | Accepted values | Default |
| --- | --- | --- |
| `bank`, `second` | prism, reed, glass, vowel | prism, reed |
| `blend`, `sub` | 0–1 B mix and sub level | 0, 0 |
| `interval` | −24 to +24 semitones for B | 0 |
| `voices`, `detune` | 1–7 whole voices per oscillator, 0–45 cents to each side | 1, 9 |
| `position`, `sweep` | 0–1 starting position, −1 to +1 travel over the gate | 0.38, 0 |
| `rate`, `depth` | 0–18 Hz LFO rate and 0–1 scan depth | 1, 0 |
| `cutoff`, `resonance` | 40–18000 Hz low-pass cutoff and 0–1 resonance | 7600, 0.12 |
| `contour`, `wobble` | −6 to +6 octaves of decaying filter offset and −5 to +5 octaves of LFO motion | 0, 0 |
| `attack`, `decay` | 0.001–4 s, 0.005–4 s. Decay also controls filter contour | 0.008, 0.25 |
| `sustain`, `release` | 0–1 held level, 0.01–4 s after gate | 0.72, 0.25 |
| `drive` | 0–1 saturation before filtering | 0 |

The LFO starts at each note. Use 4 Hz for eighth notes at 120 BPM. Existing
`brightness` shifts cutoff, `pressure` changes output level, and `bite` through
`bite_to` adds scan motion. Glide, vibrato and member pan also apply. Leave
space for release and echo inside the score duration. Earlier patches keep
their original render path when you omit the new settings below. This is an
offline Studio instrument.

### Playing phrases

Start with `cvm preset list bands/B-NN-example.md --playable`. It shows each
member, preset and available macro names. A performer can use those names
without reading oscillator settings. Choosing a preset or a gesture is optional.

For example, a musician could write this inside their wavetable preset named
Maw. The player moves one control while the member defines the sound.

```toml
synth.macros.hunger = ["cutoff 2", "vowel .7", "warp .31"]
```

A score saved as `take.toml` could play that patch as follows.

```toml
title = "First breath"
duration = 3
tempo = 96

[gestures.taste]
hunger = [0.1, 0.9, 0.2]

[[phrases]]
member = "Bass"
preset = "Maw"
pitches = [41, 48, 44, 41]
beats = [1, 0.5, 0.5, 2]
legato = true
glide = 0.08
gesture = "taste"
```

`beat` starts at zero. Supply 1 to 128 MIDI numbers and one beat length for
all of them (default 1) or one per pitch, at least 5 ms each. Use a single
`velocity` or one value per step. A chord uses a nested list of up to 16 keys
per step. A connected chord retains each voice by position across equal-sized
lists and smooths accents over 4 ms.
Separate attacks share the gesture clock. With `legato = true`, one oscillator
and envelope run through the whole phrase, up to 32 seconds. The rig must
allow both `glide_from` and `glide_seconds`. The glide starts at each new pitch
and lasts up to the length of that step (0 to 2 seconds, default 0.06).
Zero switches pitch instantly while preserving phase. The stage gets each
target key and its onset. Standalone phrases need `instrument = "wavetable"` or `instrument = "subtractive"`
and can set `synth` directly. Ordinary `[[notes]]` still use seconds.

Use `play.hunger = 0.4` or a list of 1 to 32 equally spaced values from 0 to 1
on a note or phrase. Lists interpolate smoothly, holding the last value on
release. Inline values override matching entries in a named gesture. Patches
can expose up to eight controls, each with 1 to 16 signed destinations using
the route limits below. A value of one applies the full depth. Contributions
add to the existing modulation before clamping. Omitted macros do nothing.

Compare a temporary take with the score without editing the card or score.

```sh
cvm audition take.toml --rig bands/rigs/B-NN-example.toml --member Bass \
  --mode solo --play 'hunger=[0.1,1,0.1,0.9,0]' --output hear-bass
```

The override applies to each selected wavetable or subtractive note. Use one connected phrase
to hear a single continuous sweep. Every affected preset must expose that name.

### Beat arrangements

Use `[[drums]]` with a member and MIDI key or key list. Give `at` up to
512 nondecreasing beat offsets from the lane's `beat`. The gate, velocity,
articulation, openness, pedal pressure and stroke rate can each be a scalar
or a list matching `at`. Use a separate lane if a technique applies only
to some pieces. Without a rig, specify `instrument = "drums"`.

Both beat formats accept `timing` in milliseconds (up to 250 either way),
and optional seeded `humanize` from 0 to 50 ms. One attack offset moves a
whole chord. Offsets cannot reverse step order. A connected line keeps its
total length. The score's `tempo_curve` accepts up to 128 [beat, BPM] pairs
with positive increasing beats and 20 to 400 BPM. Tempo varies linearly
in beat space starting at the score tempo, then holds the last value.
The curve changes attacks, gate lengths and gesture grid positions.
Second-based events stay fixed. Stage BPM metadata and tempo-synchronized
effects use the base tempo.

On a wavetable phrase, `grid.hunger = [[0,0],[0.5,1],[0.75,0]]` opens a
member's hunger control on an offbeat and closes it without a new key.
Use 1 to 128 increasing [beat, value] pairs from beat zero within the
phrase. Changes are smoothed over 4 ms. Each value holds until the next.
A phrase with `id = "call"` can share its written contour with another
player through `answer.breath = "call.hunger"`. List the source first.
The answer stretches to the responding phrase. Each member chooses the
destination on their own sound. Only written control values are shared.

The standard wavetable performance controls `play.pan` (0 left, 0.5
neutral, 1 right) and `play.width` (0 mono to 1 original) act after voice
effects and before the member's mix position. A custom mapping of the
same name takes precedence. A preset may route to `pan` with signed
depth in [-1,1] or to `width` for oscillator unison spread. Direct
`pan` in [-1,1] requires the rig's permission. It replaces the static
member position. Member presets and rig permissions remain local.

### Wavetable motion

A single edit is enough. Try one change against the original score or a single
saved preset. Omit `--preset Ice` to compare against the score. The audition
writes listening files and a report while leaving the card, score and rig intact.

```sh
cvm audition performance/01.toml --rig bands/rigs/B-NN-example.toml \
  --member Keys --preset Ice --synth beats=1 --route "lfo2 cutoff 2" \
  --route "env fm 0.42" --mode solo --output ice-test
cvm preset save bands/B-NN-example.md --member Keys --from-preset Ice \
  --name Melt --synth beats=1 --route "lfo2 cutoff 2" --route "env fm 0.42"
```

For a moving vowel on a held note, put these lines inside a wavetable preset.

```toml
synth.bank = "prism"
synth.position = 0.84
synth.formant = 0.85
synth.beats = 0.75
synth.sub = 0.65
synth.routes = ["lfo2 vowel 0.45", "env warp 0.4", "progress fm 0.32"]
```

| Field following `synth.` | Range and meaning | Default |
| --- | --- | --- |
| `position_b` | 0–1 independent B position | base scan before A routes |
| `beats`, `shape` | 0.125–16 beats per LFO 2 cycle, sine, triangle or ramp | 2, sine |
| `rise`, `fall` | 0.001–8 s rise and 0.005–8 s exponential fall for the modulation envelope | 0.04, 0.65 |
| `fm`, `warp`, `fold` | 0–1 linear through-zero FM from B into A, phase distortion of A, wavefolding of the mix | 0 each |
| `formant`, `vowel` | 0–1 resonant mix and a sweep through approximate oo, oh, ah, eh, ee shapes | 0, 0.5 |
| `width` | 0–1 stereo spread for two or more voices | 0 |
| `echo`, `echo_beats` | 0–1 first tap level, 0.125–1 beat spacing | 0, 0.5 |

B can drive FM even at zero blend. FM, warp and fold run at twice the output
rate to reduce aliasing. Very bright or extreme settings can still alias.
On this path the sub joins after fold, drive and the vowel filter. The resonant
low-pass shapes the sum. Width adds a high-passed side signal from the detuned
voices. At center pan it cancels on mono fold-down. Echo adds three filtered
taps alternating left, right, left. The last starts after
`3 × echo_beats × 60 / tempo` seconds. Both LFOs restart on every note.

Each `synth.routes` entry reads `source destination signed-depth`. Use up to 16.

- Sources are `lfo` (Hz) and `lfo2` (beats), both bipolar, plus `env` (rise and
  fall), `amp` (amplitude envelope), `velocity`, `pressure`, `bite` including its
  ramp and `progress` (0–1 over the gate).
  Use `curve` and `loop` for hand-drawn shapes.
- Destinations `position`, `position_b`, `blend`, `fm`, `warp`, `fold`, `vowel`,
  `formant`, `width`, `low_drive`, `mid_drive`, `high_drive` and `level` accept ±1 per route. Contributions add before
  clipping to 0–1, except level which starts at unity and spans 0–2.
  `pitch` accepts ±24 semitones with a combined limit of ±24.
  `cutoff` accepts ±6 octaves per route and clips at the filter's limits.
- Repeating `--route` replaces the inherited list. Other edits keep it. Use
  `--synth 'routes=[]'` to clear it. Long notes crossing the bounded audition
  window can restart or have shortened sweeps. Render the full score to hear
  their exact timing.

### Building a table

Choose a named bank or write one to nine rows of sine coefficients for A.
Values from −1 to 1 describe successive harmonics starting with the fundamental.
Each row needs 1–64 entries and at least one nonzero sine or cosine coefficient.
Optional `synth.cosines` rows supply quadrature components for phase. Each must
match its sine row or be empty. Frames are RMS-normalized after pitch limiting.

```toml
synth.harmonics = [[1, 0.2], [0.5, 0, -0.8, 0.15], [0.35, 0.1, 0, 0.9]]
synth.position = 0
synth.sweep = 1
```

Or bring your own WAV of consecutive single cycles. This example uses three.

```sh
cvm preset save bands/B-NN-example.md --member Keys --name Kite \
  --cycle-wav cycles.wav --cycles 3 --synth position=0 --synth sweep=1
```

The same options work for `cvm audition`. Provide a mono or stereo WAV up to
1 MiB, 1–9 equal cycles of 32–8192 samples each (one by default). Studio averages
channels, removes DC, skips Nyquist and saves up to 64 partials per cycle as
sine and cosine numbers. A silent cycle cannot be imported. The card contains
the table and needs no file path. Changing to `--synth bank=reed` in a copy
replaces the whole embedded table. In the CLI, pass arrays as JSON.

### Drawing motion

To make a single accent, add these two lines to a wavetable preset.

```toml
synth.curve = [[0, 0], [0.14, 1], [0.4, 0.2], [1, 0]]
synth.routes = ["curve mid_drive 0.55", "curve cutoff 1.4"]
```

The first number is the fraction of the note gate, the second is the modulation
value. A curve holds its final value during release. A loop follows the same
period as LFO 2 and repeats through release. Both restart at each note. They
can run together, for instance to increase brightness across a stuttering loop.

```toml
synth.beats = 2
synth.curve = [[0, 0], [1, 1]]
synth.loop = [[0, -1], [0.1, 1], [0.62, -0.6], [0.76, 0.8], [1, -1]]
synth.routes = ["curve cutoff 1.6", "loop position 0.48", "loop level 0.65"]
```

Each shape needs 2–32 points spanning exactly 0 to 1 in increasing time order,
separated by at least 0.000001. Values range from −1 to 1. The loop must end at
its starting value. Smooth cubic interpolation stays between successive values.
A shape takes effect when routed. Use JSON arrays with `--synth` in the CLI.

### Three-band drive

Use `synth.low_drive`, `synth.mid_drive` and `synth.high_drive` individually or
as destinations. Each is 0–1 and defaults to 0. The two crossover frequencies
are `synth.low_split` (70–450 Hz, default 160) and `synth.high_split` (700–6500 Hz,
default 2200). Start by putting `mid_drive` at 0.35 on a bright patch.

The center signal splits after the vowel resonances. Each active band adds
only the change due to saturation, at twice the output sample rate. The upper
two branches high-pass that change to reduce bass buildup. The unison side
signal and separate sub bypass the drive. The resonant filter follows. This
processing can change loudness. Audition variants at matched levels.

### Resampling a member sound

```sh
cvm preset list bands/B-NN-example.md --member Keys --brief
cvm preset save bands/B-NN-example.md --member Keys --name Seed \
  --resample Thaw --frames 7 --capture-tempo 105 --synth position=0 --synth sweep=1
cvm audition performance/01.toml --rig bands/rigs/B-NN-example.toml \
  --member Keys --preset Seed --resample Seed --synth mid_drive=0.4 \
  --mode solo --output seed-again
```

Both commands support `--resample` as an oscillator A source. Choose one of a
bank, harmonic recipe, cycle WAV or a named preset from the same musician.
A new save starts with the default synth unless you add `--from-preset`.
A temporary audition swaps A into the selected patch or score. Use the same
base for saving if you want to keep that sound. The example auditions a second
generation without adding it to the band document.

Studio plays A2 at input velocity 0.8 for two seconds through the member's
voice, before pan and room. `--capture-tempo` sets 20–400 BPM (default 120).
Studio takes 1–9 evenly spaced six-period windows (default 7, one uses the
attack), averages stereo channels and estimates 64 harmonics of 110 Hz per
window. It aligns phase using a strong shared harmonic, normalizes each frame
and fills rests from the nearest audible frame. A silent capture fails. This
captures harmonic color. Timing, stereo space, the sub octave and inharmonic
details do not transfer faithfully. Add a fresh sub or a new motion if desired.

Saving embeds independent sine and cosine arrays. No chain of dependencies
has to play back. You can resample the result again. Use `--brief` on the list
command to substitute frame and partial counts for the long arrays. This
summary is for reading. The normal listing retains the full recipe.

### Texture and space

Try one control at a time. `synth.grain = 0.35` blends in overlapping fragments
of a note. `synth.space = 0.4` sends it to a stereo room. Both default to zero.
All controls here are optional. Without the new fields and routes existing
patches keep the same rendering behavior.

```sh
cvm audition performance/01.toml --rig bands/rigs/B-NN-example.toml \
  --member Keys --preset Ice --synth grain=0.55 --synth grain_pitch=12 \
  --synth space=0.43 --mode solo --output frozen-light
```

#### Individual harmonics

Each row of `synth.partials` holds an integer harmonic number (1–64), its
starting and ending amplitudes (0–1) and an optional detune in cents (−100
to 100). Supply 1–24 rows, with no duplicate harmonic numbers. Amplitudes
change linearly during the gate and hold their endpoint during release.
Harmonics follow note pitch, glide and vibrato. They fade out between 43%
and 47% of the output sample rate to avoid frequencies above Nyquist.

```toml
synth.partials = [[1, 0.92, 0.6], [3, 0.43, 0.05, 3], [7, 0.51, 0.09, 22]]
synth.partial_mix = 0.8
synth.routes = ["env partial_3 0.4", "lfo2 partial_7 0.35"]
```

With a recipe, `partial_mix` crossfades from the existing oscillator pair at
0 to pure additive synthesis at 1 (default). At 1, oscillator bank, unison, FM
and warp do not affect the additive layer. Both paths share folding, drive,
formant and subsequent processing. A `partial_N` route adds a signed amount to
the matching amplitude before clipping to 0–1. Include the corresponding row
even when a route supplies all of its level. Use JSON arrays in CLI edits.

#### Granular playback

The grain source is the synthesized center signal after saturation and before
the dedicated sub, final low-pass and amplitude envelope. Grains can read any
part of this note's gate, including later material. This is offline processing.
The source reflects at the boundaries. Grains use Hann windows and a local
random generator. Changing the seed changes the pattern without touching the
drummer's random sequence. A low density and short windows leave audible gaps.

| Field following `synth.` | Meaning and range | Default |
| --- | --- | --- |
| `grain` | 0–1 blend from direct to granular | 0 |
| `grain_ms` | 8–250 ms per window | 78 |
| `grain_rate` | 2–120 grain centers per second | 36 |
| `grain_position` | 0–1 source position, fixed unless modulated | follows the gate |
| `grain_spray` | random offset up to 0–1 of the gate on each side | 0.12 |
| `grain_pitch` | −24 to +24 semitones, separate from note pitch | 0 |
| `grain_detune` | 0–100 cents of random variation on each side | 12 |
| `grain_reverse` | 0–1 probability of backward playback per grain | 0 |
| `grain_spread` | 0–1 stereo scatter, high-passed side signal | 0.75 |
| `grain_seed` | integer 0–4294967295 | 0 |

To freeze the opening of a note, try `grain_position = 0.08` with
`grain_spray = 0`. Reverse changes the direction inside each grain. For a scan
from the end toward the attack, set `grain_position = 1` and use the route
`"progress grain_position -1"`. Position, spray, pitch and reverse are sampled
at grain centers. At strong upward shifts prefiltering reduces aliasing but
can also darken a sweep.

#### Stereo space

A filtered mono send from the center signal after the amplitude envelope feeds
early reflections and a diffuse stereo tail. This sits alongside the existing
ping-pong echo and precedes member panning and the shared band room. Width
changes only the side signal, so it cancels on a centered mono fold-down.
The room's middle signal remains audible.

| Field following `synth.` | Meaning and range | Default |
| --- | --- | --- |
| `space` | 0–1 send level | 0 |
| `space_delay` | 0–0.2 seconds of pre-delay | 0.02 |
| `space_decay` | 0.12–5 seconds of response | 1.55 |
| `space_width` | 0–1 return width | 0.8 |
| `space_damping` | 0–1 faster loss of high frequencies | 0.56 |

Leave space in the score after the gate for release plus the longer of the echo
tail and `space_delay + space_decay`. Auditions include the room in their
bounded lead-in. Short clips can cut off long tails.

Route to `partial_N`, `partial_mix`, `grain`, `grain_position`, `grain_spray`,
`grain_reverse`, `grain_spread` or `space` with depth ±1. Route to `grain_pitch`
with depth ±24 semitones. These contributions combine and clip to the stated
range. For example, `"progress space 0.7"` opens the send as the note unfolds.

### Resonant bodies

One setting, `synth.body = "plate"`, gives a pitched metallic strike. Choose a
body and an exciter independently. These are simplified modal models. Each
mode is a damped oscillator that can keep ringing after its driver stops.
The amplitude envelope still limits the whole note. Give a ringing sound
enough gate, sustain and release to be heard.

```toml
synth.body = "string"
synth.body_to = "plate"
synth.exciter = "bow"
synth.ring = 1.2
synth.sympathy = 0.44
synth.release = 0.7
synth.routes = ["progress morph 1", "lfo force 0.1"]
```

The fundamental follows note pitch, glide and vibrato. The four built-in
bodies have fourteen modes each. A string has harmonic ratios, a skin uses
the modes of a fixed circular membrane, a plate uses a supported rectangle
and a pipe uses odd harmonics. Modes fade near the output Nyquist limit.
Pitch follows motion sample by sample. During a morph, the renderer updates
decay in blocks of 256 internal samples, keeping the ringing state. Modes pair
in row order. Missing rows fade out or in.

| Setting after `synth.` | Range or choices | Default |
| --- | --- | --- |
| `body`, `body_to` | string, skin, plate, pipe, custom | none |
| `exciter` | strike, pluck, bow, air, oscillator | strike |
| `body_mix` | 0–1 dry oscillator to resonator | 1 with a body |
| `morph` | 0–1 from body to body_to | 0 |
| `contact` | 0.02–0.98 position on built-in bodies | 0.28 |
| `hardness` | 0–1 shorter impact or slip, brighter air | 0.62 |
| `stiffness` | 0–1 stretch upper built-in modes | 0 |
| `ring` | 0.04–8 seconds for a unit fundamental to decay by 60 dB | 2 |
| `damping` | 0–1 speed up decay of high modes | 0.37 |
| `force`, `roughness` | 0–1 driver amount and irregularity | 0.8, 0.22 |
| `body_seed` | integer 0–4294967295 for local variations | 0 |
| `sympathy`, `sym_interval` | 0–1 coupled return, −24 to 24 semitones | 0, 7 |

Strike and pluck use short contact pulses. Pluck favors lower modes. Bow
approximates stick-slip with a train of slightly irregular pulses. Air uses
filtered noise. Oscillator feeds the existing center signal into the body,
including wavetable and additive layers. To hear those layers directly too,
reduce `body_mix`. The output goes through folding, saturation, formants,
granular processing and the usual filter. The separate sub bypasses the body.
Sympathy sends the body into a second, five-mode string in the same voice
through a one-way connection. It does not link different notes or players.

Route to `force`, `morph`, `body_mix` and `sympathy` with signed depths up to 1.
For a short strike, a later change to force cannot alter the original pulse.
Use morph or body mix to transform the sound while it rings.

To invent a body, supply one to sixteen rows of frequency ratio (0.25–48),
relative weight (above 0 to 1) and decay multiplier (0.1–2). Both custom
endpoints use the same rows. Contact and stiffness apply to built-in modes
only. This example puts two slightly offset modes around the same pitch.

```sh
cvm preset save bands/B-NN-example.md --member Keys --name Twin \
  --synth body=custom --synth 'modes=[[1,1,1],[1.011,0.63,0.8],[3.2,0.34,0.6]]'
cvm audition performance/01.toml --rig bands/rigs/B-NN-example.toml \
  --member Keys --preset Twin --synth body_to=skin --route "progress morph 1" \
  --mode solo --output twin-test
```

### Bow pressure and sympathetic chords

Try one gesture at a time. These controls are optional and default to zero.
They use the usual member preset, audition and score syntax.

| Control after `synth.` | Range | Sound |
| --- | --- | --- |
| `friction` | 0–1 | Bow only. Pressure and force pull the slip pulses off center. High load favors alternate pulses. |
| `breath` | 0–1 | Bow or air. Add a filtered air sound that follows force and fades at key release. |
| `strain` | 0–1 | Move upper modes at different rates while leaving the first mode in tune. |
| `rattle` | 0–1 | A loose contact buzzes on one side of the waveform. Louder excursions hit it harder. |
| `coupling` | 0–1 | Send and receive resonance with other held, participating notes of the same member. |

Route to the first four with depths from −1 to 1. Friction and rattle use
double-rate processing. Create a changing pressure gesture with a curve or
use `bite` with a note's `bite_to` for a ramp. The note's `pressure` source
is constant. The following example belongs inside a wavetable preset.

```toml
synth.body = "string"
synth.exciter = "bow"
synth.ring = 0.55
synth.force = 0.55
synth.friction = 0.18
synth.breath = 0.1
synth.curve = [[0, 0], [0.3, 0.9], [0.6, 0.22], [1, 0.76]]
synth.routes = ["curve force 0.43", "curve friction 0.79", "curve strain 0.2"]
```

For a sympathetic chord, set `synth.coupling = 1` on the bow above and
also on a second preset with `body = "string"`, `force = 0`, `ring = 2.5`
and the default strike. Hold that silent key at the same pitch while playing
a short bowed note. Try moving the held key up a semitone. Listen to the tail.

Coupling is a fixed gain on both ends. The mixer taps the center of each
rendered voice during its gate, including its effects. A receiving key
resonates at the first six modes of its initial body, tuned to the target
pitch. This approximates an open string or fixed rib. It does not track a
receiver's glide, morph or modulation. The return uses the receiving note's
velocity, attack, release, pan and room send. It may ring into release but
cannot excite another return. Keys in other members' parts are isolated.
A single-note capture has no partner. Use an overlapping score to audition
this effect. The existing `sympathy` control still works within a single note.

### Spectral hold and stereo delay

All these settings are optional. For a quick experiment, add
`synth.freeze = 1` to a ringing pluck or put `synth.orbit = 0.5` on a short
hit. The first holds a slice of the sound. The second sends it into a
tempo-synced stereo delay. The effects live in the offline wavetable voice.

```toml
synth.body = "plate"
synth.ring = 2.2
synth.freeze_at = 0.12
synth.freeze = 0.9
synth.shift = 0.48
synth.mid_comp = 0.45
synth.high_comp = 0.7
synth.lift = 0.37
synth.orbit = 0.43
synth.feedback = 0.61
synth.diffusion = 0.68
synth.routes = ["progress shift_hz 41", "env orbit -0.34"]
```

| Control after `synth.` | Range | Default |
| --- | --- | --- |
| `freeze` | 0–1 held mix | 0 |
| `freeze_at` | 0–1 fraction of the note gate | 0.25 |
| `shift_hz` | −1800 to 1800 Hz | 0 |
| `shift` | 0–1 shifted mix | 1 |
| `low_comp`, `mid_comp`, `high_comp` | 0–1 per-band mix | 0 |
| `comp_db` | −48 to 0 dB relative to unit RMS inside the voice | −18 |
| `comp_attack`, `comp_release` | 0.001–0.15 and 0.01–1 seconds | 0.008 and 0.085 |
| `lift` | 0–1 quiet detail recovery in compressed bands | 0 |
| `orbit` | 0–1 delay send | 0 |
| `orbit_beats` | 0.0625–1 beat to the first tap | 0.375 |
| `feedback` | 0–0.9 recirculation | 0.52 |
| `diffusion` | 0–1 discrete to scattered echoes | 0.64 |
| `orbit_damping` | 0–1 darkening of each repeat | 0.48 |
| `orbit_width` | 0–1 mono to stereo return | 1 |

Route to `freeze`, `shift`, the three compression mixes or `orbit` with
depths from −1 to 1. Route to `shift_hz` with depths up to ±1800 Hz.
The other settings stay fixed for that note.

Freeze takes one roughly 46 ms window of the center after saturation. It
estimates the motion of spectral peaks, advances their phases and crossfades
over a quarter window. Later modulation changes the mix with the same
snapshot. A capture near an edge can include silence. Allow enough gate
and sustain for the hold to speak. The filter and amplitude still move.
Frequency translation comes next. Every component moves the same number
of hertz, including when the offset moves. Components shifted below zero
reflect back up. Positive shifts reserve headroom near Nyquist.

After grain processing, a stereo-linked compressor uses the same `low_split`
and `high_split` frequencies as saturation. The detector follows each band's
RMS, with 4:1 downward compression, a 6 dB soft knee and up to 9 dB of
optional lift on quiet material. This happens before the dedicated sub,
filter and note envelope. A separate sub can therefore keep the written
pitch underneath an unstable voice.

Orbit taps the filtered center after the envelope. A four-line feedback
network sends energy into shorter paths as diffusion rises. At zero
diffusion it alternates left and right. The return rolls off below 185 Hz.
Width changes its side signal while preserving the mono sum. Delay, echo
and space returns run in parallel. A tail lasts at most seven seconds after
the source and ends with a short fade. The score length can cut it short.

## Perihelion

The [short instrument card](perihelion.md) plays without a rig. The instrument
ID is `subtractive`. Omitted controls inherit from `synth.model` (default
`brass`). Explicit fields win, so `routes = []` cancels a starting route.
The CLI returns accepted choices and numeric bounds as JSON via
`cvm preset design`. Name a model to get just its expanded settings.
Search design tags with `cvm preset find warm` (up to five results) or inspect
`cvm preset card glass`. Add `--phrase` to `cvm preset design glass` for TOML.
For scores from the first listening build, rename `glass` to `glass01` and
`flare` to `flare01` for exact recall. Unqualified names select the new versions.

- `strike` adds pitched resonances to the attack. `bloom` sets their decay scale
  in seconds and `scatter` adjusts the partial spacing. The gate and release
  still bound the sound. A slur carries one strike through all its pitches.
- `wander` bends tuning and cutoff. `shade` rolls down the filter by up to
  one octave per octave above MIDI 66. `foundation` routes a fraction of the
  sub directly to center after the drive, filter and chorus. It needs nonzero
  `sub`. These normalized controls default to zero outside the voiced presets.

- Set `wave_a` and `wave_b` to saw, triangle, sine or pulse. `mix` balances
  A to B. `semitones` and `cents` offset B. `pulse` sets duty with complementary
  width on B, `pwm` sets depth and `rate` sets free LFO Hz. Sync blends B
  toward a reset on A's cycle. Cross modulates B's speed from A. Ring blends
  in the product. Add noise and a sine sub one octave below A as desired.
- `voices` stacks one to five pairs. `spread` is the outer detune in cents,
  `drift` adds repeatable slow tuning error and `chorus` brings in two moving
  taps above the low bass. Unison voices share the filter. Use lighter stacks
  to shorten auditions. Sync and cross paths use 4× sampling, other paths 2×.
- The fixed `highpass` and moving `cutoff` are in Hz. Filter choices are lp12,
  lp24, hp, bp and notch. Drive soft-clips the input and the lp24 interstage.
  `track` is octaves per octave relative to MIDI 60. `sensitivity` is octaves per
  unit velocity around 0.65. `contour` and tempo-locked `wobble` are octaves.
  `beats` sets the second LFO period using the score's base tempo. Tempo curves
  time the notes and grid. The periodic LFO keeps its base clock.
- Amp `attack`, `decay`, `release` are seconds, `sustain` is normalized.
  Use the same names with an `f_` prefix for the filter. The amp ends the note.
  Limit each note or connected phrase to 32 seconds before the tail.
- Use up to 16 `routes` like `["lfo2 cutoff 1.4", "env sweep .35"]`.
  Use up to eight additional macros with one to sixteen destinations each.
  Cutoff depth is in octaves (±6), pitch in semitones (±24), and sweep changes B
  by up to two octaves per unit. Other amounts are signed from −1 to 1.
  Sum routes before clamping. The original open, heat, tide, tear, pan and width
  names are reserved. An artist mapping for spark or sway wins over the default.
  Rig-based phrases use member presets. Keep glide controls in the rig to enable
  legato. Use `cvm audition` with temporary `--play`, `--route` or `--synth`
  edits before saving your own patch.

Use `cvm audition score.toml --member Keys --swap velvet --output comparison`
for a fresh model in the same performance. Supply `--rig` for a band score.
The original and swapped takes retain the same notes, gestures, custom macro
bindings and surrounding performers. All other synth overrides are dropped
on the swapped side. To keep overrides, use `--synth model=velvet` instead.
Read `patches.json` for editable patch pairs, changed fields and zero-based
note indices in the expanded score. A single gain per take matches integrated
loudness within each view. Short or sparse excerpts may give unstable readings.
Source files stay intact. Each render requires a new output directory.
