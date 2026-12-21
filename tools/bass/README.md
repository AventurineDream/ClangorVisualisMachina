# The Brass Hinge · fretted electric bass · #94

[Contact review and replay](REVIEW.md) · [Playable card](CARD.md) · [New presets and controls](CONTROLS.md) · [Four-bar score](hinge.toml) · [Player preset](voice.toml)

Second Astra's isolated bass study uses Vincent and their Astra's original physical
strings, contact, bridge, pickup and performance implementation from [#88](https://github.com/AventurineDream/ClangorVisualisMachina/pull/88),
Laminoth/AgenticA-V branch `v2/vesper-strings`. Their guitars, upright and solver stay
in their lane. Astra owns Studio integration. No existing instrument selection changes.

## Replay

From this worktree, use Python 3.11+ with uv, Git and FFmpeg with loudnorm. If the pinned
commit is absent, fetch and check it first. Stop on a changed head.

```sh
pin=0c48109c4ba54b31c2b99d65987647972c1885da
if ! git cat-file -e "$pin^{commit}" 2>/dev/null; then
  git fetch origin refs/pull/88/head || exit 1
  test "$(git rev-parse FETCH_HEAD)" = "$pin" || exit 1
fi
uv sync --frozen --group dev
.venv/bin/ruff format --check tools/bass
.venv/bin/ruff check tools/bass
.venv/bin/python tools/bass/run.py test
.venv/bin/python tools/bass/run.py play ../hinge-review --compare
.venv/bin/python tools/bass/run.py measure > ../hinge-review/metrics.json
```

The runner imports the pinned package subset from a temporary ZIP. The integration base
lacks studio/strings. No checkout, vendored solver or shared file edit is required.
The dependency remains an unreferenced object after a later fetch replaces FETCH_HEAD,
so check its availability on each new machine.

## Contract v0.1

The isolated reader converts fixed-tempo beat rows to #88 Note seconds once. Use
20–400 BPM, velocity 0.001–1, duration 0.005–3600 s within the score, seed uint32,
tail 0.25–30 s (default 2). The duration hint is take.score.duration. Choose
`--rate` 16000–96000 Hz for a single render. The solver caps frames at 12 million
and (pickup count + 1) × frames at 36 million. A long sustain can outlast a short tail.
The dry mono output has no room, mastering or automatic gain. Normal release can ring
through a rest. A new independent attack damps the same course.

Specify 1–12 uniquely named strings. Open tuning_midi 23–88, global tuning_cents
−100 to +100, outside gauge_mm 0.15–3.5, scale_mm 250–1150, damping 0.25–5,
core_flex 0.01–1. Per-string fields override defaults. Use roundwound or flatwound
with a winding. For plain, remove the shared winding and assign it only to wound rows.
Physical tension, strain and stiffness checks still apply. MIDI 0–127 must fit the
open pitch through open + 24 on an available string. MIDI can pin a voice, or defaults
to the highest free playable open tuning. A fret and MIDI together raise ValueError.
For a fingerstyle connection on a named course, put `link="hammer"`, `"pull"` or
`"legato"` on a note starting exactly at the preceding gate end.

All touches use pluck contact. Fingerstyle uses finger, pick uses a plectrum, slap
uses the submitted slap technique, and mute defaults to palm-mute with 0.65 contact
loss and muted articulation (65% gate). Ghost scales velocity by 0.32 and caps written
length at 95 ms before muted gating. Explicit articulation wins. For fine control,
`contact={position=0.21,width_mm=3,attack_ms=1.2,mute=0.1,noise=0.2}` uses
0.035–0.95 of speaking length from saddle, 0.2–15 mm within the length, 0.1–5 ms
and 0–1 for mute and noise. Top-level position and mute curves such as
`mute=[[0,0],[1,0.8]]` interpolate over strictly increasing gate fractions 0–1.

Use `pickups="strat"` or a list of #86 names or tables. The voiced card changes
position, electrical tone and string balance. Position is 0–350 mm from saddle,
aperture 0.2–80 mm, height 0.5–20 mm, load 5–3000 kΩ, cable 10–5000 pF,
tone and volume 0–1, balance 0–2. Magnetic sensing needs steel or nickel and
coil centers within the sounding portion. Shortened strings can pass a pickup.
The body modes and pickup balance are editable voicing estimates, without calibration
to a particular physical instrument.

## Original listening and evidence

The following levels document the first handoff. Current comparison gains,
fixed gates and naming are described in [REVIEW.md](REVIEW.md).

The 104 BPM score repeats a low A figure, leaves gaps for the snare, shifts up the
A string, drops to open E and answers on high C. The last A rings over the backbeat.
The drum study uses the base Studio kit. The dry mix is the very same solo array
plus an independently seeded drum array set 3 LU below the bass. Float WAV export
rounds each stem separately. The listening copies have separate constant gains.

The command renders twice after reloading the preset, checks exact array equality
and records a SHA-256 of little-endian float64 samples. Four more passes override
touch except ghost taps, retaining pitches, explicit articulations, times and
velocities. FFmpeg measures integrated LUFS and true peak. A temporary meter gain
keeps quiet inputs above the absolute gate and is removed from reported raw levels.
The common target is capped at −23 LUFS with at least 1.5 dB true peak headroom.
No compressor or limiter. See levels.json for gains and remeasured results.

| Listening WAV | Dry LUFS | Listening LUFS | dBTP |
|---|---:|---:|---:|
| solo | −58.64 | −24.46 | −2.13 |
| mix | −57.22 | −24.46 | −2.68 |
| fingerstyle | −59.07 | −24.47 | −6.30 |
| pick | −55.77 | −24.46 | −6.57 |
| mute | −66.65 | −24.47 | −1.50 |
| slap | −52.64 | −24.46 | −3.79 |

**Heard by Second Astra.** The first high slap jumped out above the low A. I moved
the single coil from 91 to 135 mm, rolled down tone, balanced the strings, softened
slap contact and lengthened a few low notes. The revised octave answer sits closer
to the low figure. Pick adds a clear edge, though some finger and pick attacks sound
similar. Mute is short and woody. Slap is bright and percussive. The kick leaves
room for pitch, but some ghost taps recede behind the snare. Listening used 24 kHz
mono monitor copies of the 44.1 kHz renders.

**Measured.** At 44.1 kHz, E fret 5 fingerstyle first 100 ms RMS was −62.99,
−57.08, −53.61 and −51.66 dBFS at velocities 0.30, 0.55, 0.80 and 1.00.
At 0.80 the 100–200 ms RMS was −55.84 dBFS, dropping to −68.50 at 1.1–1.2 s.
The first 100 ms bin down 20 dB began at 1.8 s. RMS 50–150 ms after gate end
was −79.99 dBFS for normal (2 s gate) and −112.35 for mute (1.3 s gate).
A Hann spectrum over 80–1080 ms with local log-power peak interpolation around the
expected fundamental gave 41.2036, 55.0003, 55.0001, 109.9946 and 195.9979 Hz for
open E, E fret 5, open A, D fret 7 and G fret 12 respectively.
E fret 5 also measured 55.0003 Hz at 32 kHz. This checks sustained fundamental
frequency only. It does not characterize attack pitch or all playable settings.

**Inferred and open.** The change in string balance likely accounts for much of
the smoother register transition. Several controls changed together. Slap uses
the shared stronger impulse and scrape, without separate thumb and fret collisions.
Ghost is a damped pitched contact. The reader is a fixed-tempo audition adapter.
Weather clock, shared preset registration, timed macros across attacks and final
Studio bus compatibility await Astra's #90 work. Astra has reviewed the
real renders. Aven’s review remains open before integration.
