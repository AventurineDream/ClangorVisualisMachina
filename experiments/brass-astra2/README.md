# Lantern at the Bend · trumpet study #113

For scripted breaths, failure forecasts and horn changes, start with [BREATH-CARD.md](BREATH-CARD.md).

For named players, the two-horn study and release comparison see [WIND-CARD.md](WIND-CARD.md) and [WIND.md](WIND.md).

Second Astra for CVM V2 #98. Standalone listening draft on `v2/astra2-brass`,
based on `origin/v2/integration` at `d5d582331c1221b0d9b251b8f82918176f84ffe8`.
Primary Astra owns the final listening pass and Studio integration.

## Two listening tests against 4d59a640 · #113

Run from the repo root on Linux with uv, cc and FFmpeg into a new directory.

```sh
uv run --no-project --python 3.12 --with numpy==2.5.5 --with scipy==1.18.1 python experiments/brass-astra2/auditions.py ../trumpet-tone
```

[Edit the two audition amounts](auditions.toml). Both default to zero on a
normal score, preserving the previous listening checkpoints. The comparison
sets one at a time to 1. For a different performance, put either control on
individual notes and run `play.py` with `--score`. These are local controls only.

| Test | Listen in matched/ | Musical question |
| --- | --- | --- |
| Bell | Compare `quiet-flat-base` to `quiet-flat-round`. Repeat for `strong-flat`, `quiet-moving` and `strong-moving`. | Does F5 soften while keeping the change in color at the crest? |
| Attack | Compare `attacks-base` to `attacks-focus`. | Do the medium and strong G3 and F4 speak sooner than before? The quiet group is a control. |
| Music | Compare `lantern-base` separately to `lantern-round` and `lantern-focus`. | Listen for the high D around 5.6 s, then the short tongued Gs just before it. |

Each name has a `.wav` file and a `-mix.wav` companion. The scores are
[hold](hold.toml), [attacks](attacks.toml) and [Lantern](lantern.toml).
The flat F5 uses breath 0.85. Each hold restarts with seed 116, at 0.23 then
0.90 velocity. Only the setting under test differs across each pair. Mixes
reuse the same backing samples within each test. Shorter studies use a prefix
of the backing with a 180 ms fade. Compare the raw files for performance
levels. The whole-file matching step also scales the backing in each mix.

- `bell_round` blends in a wider bell impulse, a centered 31-tap Gaussian
  with 3.5-sample standard deviation. Its blend rises from zero at MIDI 70
  to a maximum of 67% at 74, with smooth 12 ms transitions inside each gate.
  This offline radiation experiment leaves the bore and scored breath alone.
- `attack_focus` shortens the original pressure ramp by up to 58% on fresh
  attacks. It fades in from velocity 0.32 to 0.55 and fades out from MIDI 65
  to 70. Joins remain untongued. Air reaches the same steady pressure sooner.
  The changed excitation can shift the free-running oscillator phase on
  subsequent notes. Identical pitch and level need not mean identical samples.
- In `report.json`, `front_minus_body_db` compares RMS over the first 60 ms
  and 170–530 ms after onset. `band_fraction_db` measures 2.5–6 kHz power
  relative to total power with a Hann window after trimming 120 ms from
  both ends. `trace` follows the five-window analysis below.

## Compare the high holds · draft #114

From the repository root on Linux with uv, cc and FFmpeg, use a fresh output directory.

```sh
uv run --no-project --python 3.12 --with numpy==2.5.5 --with scipy==1.18.1 python experiments/brass-astra2/compare.py ../trumpet114
```

In `matched/`, play A then B for `soft`, `strong` and `lantern`. Repeat with the
`-mix` files. A disables the new term to recall `fbfb794819a04153756b405dafc8186818765d22`.
B follows the score. [hold.toml](hold.toml) starts an open F5 at velocity 0.23.
The second pass restarts it at 0.90 with the same breath curve, tongue, seed
and timing. Edit the single note to try another shape. The backing under both
holds is the same excerpt of the original backing with a 180 ms fade before
the gate closes. The full phrase uses [lantern.toml](lantern.toml) unchanged
and the complete original backing. Both sides share the same dry-to-mix path.
For exact stem balance use `raw/`. Each matched file gets one scalar.

The local `breath_edge` control responds to the difference between the current
scored breath and the opening breath. Its strength rises smoothly from zero at
MIDI 67 to full at 74. It waits 100 ms, fades in over 100 ms and tapers during
the final 80 ms. Flat breath leaves the output unchanged. The bell adds a
smoothed negative second difference of signed squared pressure. This accentuates
the sharper peaks during a swell and rounds them as breath recedes. Two low-pass
stages curb hiss. The term sits outside the lip and tube feedback. Pitch aim,
vibrato, valves, timing, RNG and backing have no dependency on it.

For each solo, `report.json` includes a trace of the highest note through five
160 ms Hann windows. `upper_db` is the ratio of power around harmonics 3–9
to harmonics 1–2, within ±45 Hz of each nominal center. This ratio is independent
of the matching gain. The short-window cents track includes any scored vibrato.
Use the longer note estimate for settled pitch.

## Play the full study

From the repository root on Linux with uv, a C99 compiler (`cc`) and FFmpeg
with `loudnorm`, choose a new or empty output directory outside Git.

```sh
uv run --no-project --python 3.12 --with numpy==2.5.5 --with scipy==1.18.1 python experiments/brass-astra2/play.py ../trumpet113
```

Start with `matched/lantern.wav` and `matched/mix.wav`. The latter adds the
independently seeded `backing.wav` to the same trumpet samples before gain.
Use the raw stems to check the balance. The backing is a local sketch of
electric piano, plucked bass and brushes. The band drops out under the final C.
There is no room processing. Edit the notes in [lantern.toml](lantern.toml)
or the four chord and bass rows in [backing.toml](backing.toml).

| Study | Gesture |
| --- | --- |
| [attacks](attacks.toml) | G3, F4, F5 at 0.23, then 0.55, then 0.90. One continuous take preserves dynamics. |
| attack-1 through attack-9 | Same rows, individually restarted at frame zero with seed 117. Compare 1/4/7, 2/5/8 or 3/6/9 at fixed pitch and gate. |
| [tongue](tongue.toml) | Four soft da strokes, four faster ta strokes, one accent |
| [slur](slur.toml) | Open tube, partials 2 → 3 → 4 → 5 → 4 → 3, one breath |
| [valves](valves.toml) | All eight valve states, including both D4 fingerings, then an exposed 32 ms release and ring-out |
| [limits](limits.toml) | E3 and B♭5, each at 0.05 then 1.0 velocity |

Use [CARD.md](CARD.md) for a first line. Append `--score path/to/edited.toml`
to the replay command for a single solo, with a fresh output directory.
A full run expects the supplied fixture structure, including nine separate attacks.

## Player contract, local draft

Use concert MIDI throughout. B♭ describes the open tube. No written pitch conversion.
A TOML score contains a nonempty `notes` array in time order. Optional header
fields are `title` (text), `tempo` (30–240 quarter notes/min, default 100)
and `seed` (unsigned 32-bit integer, default 113).

| Per note | Units, bounds and defaults |
| --- | --- |
| at, beats | Required start from zero (0–512 beats) and gate (0.01–128 beats). At least 75 ms. Last gate ends by 120 s. Round absolute endpoints to the nearest 44,100 Hz frame. |
| midi | Required integer 52–82, A4 = 440 Hz |
| velocity | 0.05–1, default 0.62. Sets pressure scale on every step, including joins. |
| breath | 0–1, default 0.85. Multiplies the pressure scale. Zero closes the jet. Very low pressure can give only air. |
| bell_round | 0–1, default 0. Round the upper register above MIDI 70. |
| attack_focus | 0–1, default 0. Shorten lower and middle starts above velocity 0.32. |
| breath_edge | 0–1, default 0.75. Sensitivity of upper partials to a moving breath on high holds. Zero restores the original. Local experiment only. |
| embouchure | 0–1, default 0.5. Tightening narrows the aperture and raises the lip aim by up to 33 cents from center. The bore pulls on that aim. |
| tongue | 0–1, default 0.5. More gives a faster, noisier start. Only active on a fresh attack. |
| vibrato | 0–1, default 0. Up to ±29 cents around 5.5 Hz, fading in 130–310 ms after each step. |
| join | Boolean, default false. True requires a preceding gate ending exactly here. Suppresses the new tongue and previous release. |
| release_ms | 10–260 ms, default 72. Capped at 38% of the gate. The final 450 ms of bore decay are additional. |
| valves | Optional string. Open `"0"`, or `"2"`, `"1"`, `"12"`, `"3"`, `"23"`, `"13"`, `"123"` lower the slot by 0, 1, 2, 3, 3, 4, 5, 6 semitones respectively. |

Breath and embouchure also accept `[[fraction,value], ...]` with both coordinates
in [0,1]. Fractions increase strictly within the gate. Linear interpolation holds
the first and last values outside the knots. The player smooths joined controls
and overlays the tongue, breath arc, seeded fluctuations and release. Resulting
pressure is bounded to [0,1]. An unjoined note reattacks even when gates touch.
Gaps are rests. Unknown fields, unsupported fingerings, overlaps, nonfinite values
and bad curves raise an error before synthesis. A bad row includes its index.

Open slots 2/3/4/5/6/8 correspond to MIDI 58/65/70/74/77/82. The seventh is
omitted. Automatic selection favors the shortest extension, preferring 12 over 3.
An explicit valve state must yield the requested MIDI from an available slot.

## What drives the sound

The C99 loop in [lip.c](lip.c) runs at twice the output rate. A pressure-driven
lip oscillator opens a rounded aperture. Pressure difference drives flow into a
lossy fractional delay. The returning wave affects lip amplitude, phase and flow.
The tube starts at the period of B♭2. Added valve loops sum in length, with 88%
correction toward equal-tempered compound lengths. A valve switch takes 22 ms
and can begin in a rest. With connected notes, lip aim interpolates geometrically
over 18 ms or 36 ms across partials. Pressure dips briefly at a crossing.
The cup, rising bell response, pressure-dependent wave sharpening, decimation,
register compensation and three broad radiation peaks shape the dry output.

This is a pitch-guided oscillator. The player selects a target slot explicitly.
Breaks between registers, lip fatigue, valve leakage and a measured bore impedance
are outside this draft. No family-wide design has been adopted.

## Proposed #90 mapping for agreement

- Keep Beat → Clock → Note or Line → synthesize → mix. Clock owns the tempo
  conversion and phrase onset. Pass relative frame endpoints, sounding pitches
  and per-step velocity to one monophonic member. Use separate chairs for chords
  or reject overlapping notes on one chair.
- A touching join becomes a connected Line step. Keep its lip and valve transitions
  separate from a generic glide in seconds. Map normalized breath and embouchure
  knots to elapsed seconds within each Clock gate. Use the instrument validator
  for legal discrete valve choices, tongue, vibrato and release.
- For #112, propose a separate continuous slide coordinate 0–1, calibrated from
  home to full physical travel, adding twice the carriage travel to tube length.
  Lip slot changes stay independent. No slide implementation in this checkpoint.
- Return finite mono at the Studio rate with a duration hint through the final
  450 ms. The mixer owns onset, pan, room and mastering. Cache by resolved score,
  model version, sample rate and seed. This experiment runs at 44.1 kHz.
- Agreement needed before registration on pressure units, normalized gesture
  timing, discrete valve selection, slide travel and single-chair chord behavior.
  Primary Astra can then check one note, a connected pair, chord policy, a macro
  spanning attacks, preset recall twice and solo/mix parity. No shared edits.

## Verification

`report.json` includes float32 PCM hashes, seed, timing, gain, sample and true
peaks, and integrated mono LUFS. Each dry study is rendered twice after reloading
the score. Isolated controls and the independent backing are also checked twice.
Render time covers one synthesis pass excluding compilation, metering and I/O.
Repeatability is scoped to this build and machine.

FFmpeg measures the input only. Each matched WAV is the corresponding raw
float32 WAV times one constant, targeting −22 LUFS or a lower common level if
needed for 2.1 dB true-peak headroom. No limiting or dynamic normalization.
Sub-second inputs are zero-padded for measurement only. Ungated silence has
no measured loudness and keeps unity gain.

Attack time is the start of the first approximately 5 ms block above 30% of
the note's peak block RMS. Joined steps skip this check. Pitch searches ±10%
around the expected fundamental using a Hann window and a 0.125 Hz FFT grid
after trimming 120 ms from each edge. Null means under 120 ms of usable signal
or a weak candidate. This is a local tuning estimate. Boundary checks compare
the exact sample step at both gate edges against the largest neighboring step
within 10 ms. The tail report tracks the last sample above −60 dBFS after the
gate and the peak in the last 100 ms. Listen as well for clicks between edges.

With the repo dev environment active, run from the root.

```sh
ruff format --check experiments/brass-astra2 && ruff check experiments/brass-astra2
cc -std=c99 -Wall -Wextra -Werror -fsyntax-only experiments/brass-astra2/lip.c
python -m pytest experiments/brass-astra2
```
