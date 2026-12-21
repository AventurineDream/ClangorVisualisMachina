# Clarinet-Carbon — V2 Exploratory Waveguide Prototype (#97)

Standalone, self-contained physical model prototype of an ordinary Bb soprano clarinet
for Clangor Visualis Machina V2 ([issue #97](https://github.com/AventurineDream/ClangorVisualisMachina/issues/97),
tracker [#89](https://github.com/AventurineDream/ClangorVisualisMachina/issues/89)).

- **One-screen card:** see [`CARD.md`](CARD.md) (`39` lines).
- **Boundaries & artist credit:** Everything tracked lives strictly under
  `experiments/clarinet-carbon/`. No shared Studio engine, band rig, score, notation,
  string, or subtractive files are touched. Existing CVM clarinet/reed artists and voices
  — **Merrit Reed** (*Quiet Machinery*, clarinet), **Olin Reed** (*Velvet Acacia*, bass
  clarinet), and **Creek Clarinet** (*Tin Pail Hepcats* play-along) — retain all artistic
  choices and credit. Per `#89` / `#96` / `#97`, **an Astra must play, listen in a mix,
  and review anything before production consideration.**

---

## 1. Physical Approach (`clarinet_carbon/model.py`)

One unified single-reed cylindrical digital waveguide spans the entire compass (`MIDI 50..91`,
concert `D3` 146.83 Hz to `G6` 1567.98 Hz) with no samples or wavetable switching:

1. **Curved-lay Bernoulli single-reed solver:** Models normalized reed opening
   `h(dp)` rolling smoothly onto a curved mouthpiece facing (`lay_softness = 0.050`,
   `lay_exponent = 0.18`) coupled to orifice jet flow `u(dp) = zeta * h(dp) * sgn(dp) * sqrt(|dp|)`.
   Because `1 + u'(dp) >= 1 - zeta > 0` everywhere for `zeta = 0.50`, `G(dp) = dp + u(dp)` is
   globally monotonic and pre-inverted onto a 4096-point lookup table for exact `O(1)` per-sample
   evaluation against incoming bore pressure `rhs = gamma - 2 * p_in`.
2. **Two-segment bidirectional cylindrical waveguide with 3-port register vent:**
   Upper (`reed <-> vent`) and lower (`vent <-> open tone-hole lattice`) delay lines use
   centered 4-tap cubic Lagrange fractional delays (`|H(e^{jw})| <= 1` across the unit circle)
   joined by a strictly passive 3-port resistive shunt junction (`alpha_v in (-1, 0]`):
   - **Chalumeau & Throat (`MIDI 50..68`):** vent closed (`alpha_v = 0`), fundamental quarter-wave
     cylindrical mode (`m = 1`).
   - **Clarion (`MIDI 69..82`):** register vent opens (`alpha_v = -0.30`) at `x = L/3`, sitting
     at an exact pressure node (`p_J = 0`) of `m = 3` and its odd multiples (`3, 9, 15 * f_tube`)
     while damping `m = 1`, genuinely overblowing the long cylindrical bore at the twelfth.
   - **Altissimo (`MIDI 83..91`):** venting shifts to `x = L/5` (`alpha_v = -0.34`), favoring
     the fifth mode (`m = 5`).
3. **Tone-hole lattice cutoff, mode-locked phase alignment & radiation:**
   A sign-inverting 1-pole reflection lowpass (`tonehole_cutoff_hz = 1750 Hz` floor) and a
   `3900 Hz` reed compliance filter sit at opposite ends of the bore. Their phase delays are
   compensated on their respective segments using reflection-weighted odd-harmonic (`1, 3, 5`)
   collaborative mode-locking delay so the vent remains centered at `p_J = 0` and steady-state
   pitch stays within a few cents across registers and dynamics. External pickup blends open-end
   monopole radiation (`p_plus + p_minus`), warm lower-bore fundamental pressure, open-vent flow,
   a subtle `1280 Hz` wooden body resonance, and a `20 Hz` DC blocker at fixed linear gain (no
   compressor or limiter).
4. **Turbulence & tongue articulation:** Band-limited jet noise (`700..5400 Hz`, seeded
   deterministically) scales superlinearly with orifice volume flow (`|u|^1.35`). Tonguing
   briefly damps the reed aperture (`~16 ms` closure, `~9 ms` release) while lung pressure
   stays supported, avoiding sluggish air re-ramps on repeated notes.

---

## 2. Local Text Score Format (`clarinet_carbon/adapter.py`)

Scores are tiny UTF-8 TOML files parsed with Python's standard-library `tomllib`:

```toml
title = "Example clarinet phrase"
tempo = 84          # optional BPM (default 96.0) used when notes specify beat/beats
sample_rate = 44100 # optional Hz (default 44100)
seed = 97           # optional deterministic turbulence RNG seed
tail_seconds = 0.45 # optional post-phrase ring-down window (default 0.35)

notes = [
  { midi = 53, beat = 0.0, beats = 1.5, velocity = 0.25 },
  { midi = 69, beat = 1.5, beats = 2.0, velocity = 0.72, legato = true, breath = [[0.0, 0.40], [0.65, 0.96], [1.0, 0.0]] },
]
```

- **Required per note:** sounding `midi` (`[50.0, 91.0]`), exactly one onset key (`time` in
  seconds or `beat`), and exactly one length key (`duration` in seconds or `beats`).
- **Dynamics & simple default:** `velocity` in `(0.0, 1.0]` (default `0.65`). Optional `breath`
  accepts either uniform samples `[b0, b1, ...]` or `[[u, level], ...]` breakpoints in `[0, 1]`
  scaled by `velocity`. When `breath` is omitted, a smooth player breath arch is generated
  automatically.
- **Articulation:** `articulation = "tongued" | "legato" | "staccato"` (or shorthand
  `legato = true`). Monophonic overlaps and out-of-range settings raise explicit `ValueError`s.

---

## 3. Reproducible Commands

Audio outputs default to `../clarinet-carbon-renders` (outside Git).

```bash
# Render all 14 required dry WAV studies + qa_report.json outside Git:
uv run python experiments/clarinet-carbon/run.py --suite

# Render a single editable score to a custom path outside Git:
uv run python experiments/clarinet-carbon/run.py \
  experiments/clarinet-carbon/scores/14_composed_phrase.toml \
  --out-dir /tmp/clarinet-audition

# Run unit + acoustic QA verification tests:
uv run pytest experiments/clarinet-carbon/tests/test_clarinet_carbon.py
```

---

## 4. Measured Acoustic QA Summary (14 Dry WAV Studies)

| Study WAV | Dur | Active RMS | Peak | Pitch Error (mean / max\|err\|) | Max Drift | Tail RMS | NaN / Clip |
|---|---:|---:|---:|---:|---:|---:|---:|
| `01_low_soft.wav` (F3, `v=0.18`) | 2.29 s | -19.38 dB | -16.40 dB | +0.91c / 0.91c | 0.08c | -127.92 dB | 0 / 0 |
| `02_low_medium.wav` (F3, `v=0.54`) | 2.29 s | -13.97 dB | -9.09 dB | +5.52c / 5.52c | 0.01c | -127.95 dB | 0 / 0 |
| `03_low_loud.wav` (F3, `v=0.94`) | 2.29 s | -9.66 dB | -5.18 dB | +4.30c / 4.30c | 0.04c | -127.61 dB | 0 / 0 |
| `04_middle_soft.wav` (C5, `v=0.18`) | 2.29 s | -17.50 dB | -14.48 dB | -1.00c / 1.00c | 0.04c | -129.12 dB | 0 / 0 |
| `05_middle_medium.wav` (C5, `v=0.54`) | 2.29 s | -13.52 dB | -10.52 dB | +2.38c / 2.38c | 0.02c | -129.31 dB | 0 / 0 |
| `06_middle_loud.wav` (C5, `v=0.94`) | 2.29 s | -9.82 dB | -6.85 dB | +0.62c / 0.62c | 0.02c | -129.14 dB | 0 / 0 |
| `07_high_soft.wav` (D6, `v=0.18`) | 2.29 s | -15.03 dB | -11.83 dB | -1.94c / 1.94c | 0.02c | -131.82 dB | 0 / 0 |
| `08_high_medium.wav` (D6, `v=0.54`) | 2.29 s | -12.12 dB | -9.56 dB | +0.16c / 0.16c | 0.00c | -131.74 dB | 0 / 0 |
| `09_high_loud.wav` (D6, `v=0.94`) | 2.29 s | -9.04 dB | -6.34 dB | -1.82c / 1.82c | 0.00c | -131.76 dB | 0 / 0 |
| `10_held_crescendo.wav` (A3 swell) | 4.80 s | -13.71 dB | -5.15 dB | +5.29c / 5.29c | 3.34c | -137.40 dB | 0 / 0 |
| `11_repeated_tonguing.wav` (G3, D5) | 4.17 s | -13.22 dB | -6.99 dB | +4.36c / 6.76c | 0.61c | -130.24 dB | 0 / 0 |
| `12_register_crossing.wav` (break) | 9.18 s | -12.54 dB | -8.74 dB | +5.87c / 8.86c | 1.45c | -131.19 dB | 0 / 0 |
| `13_release_into_silence.wav` (D4) | 3.65 s | -14.57 dB | -9.03 dB | +6.94c / 6.94c | 1.88c | -195.72 dB | 0 / 0 |
| `14_composed_phrase.wav` (*Salt Pillar Breath*) | 18.09 s | -13.97 dB | -7.82 dB | +4.19c / 7.82c | 2.29c | -147.68 dB | 0 / 0 |

- **Odd/even harmonic character:** Chalumeau F3 maintains `H3/H1 = -10.0 to -8.6 dB` against
  `H2/H1 = -26.8 to -35.0 dB`; Clarion C5 maintains `H3/H1 = -12.3 to -9.3 dB` against
  `H2/H1 = -18.3 to -27.9 dB`; Altissimo D6 rolls off upper partials smoothly above the
  tone-hole cutoff (`H3/H1 ~ -16 to -18 dB`).
- **Release & tail behavior:** In `13_release_into_silence.wav`, sliding 10 ms RMS drops below
  `-60 dBFS` within `29.9 ms` of note end and reaches `-195.7 dBFS` in the final 100 ms window
  with `0.0` DC offset.

---

## 5. Break Instability & Known Limitations

1. **Ascending vs. descending break asymmetry (`MIDI 68 <-> 69`):**
   - *Ascending legato slurs* (`68 -> 69`, `65 -> 71`) open the 3-port register vent at
     `x = L/3`, actively damping `m = 1` and locking onto the twelfth (`m = 3`) in **`4–8 ms`**
     with residual `f0 / 3` subharmonic suppressed to **`-78 to -80 dB`**.
   - *Descending legato slurs* (`72 -> 68`, clarion C5 down into throat Ab4) close the register
     vent (`alpha_v -> 0`) while shortening the active bore by ~2.4x. At medium-loud dynamics
     (`velocity >= 0.50`), residual high-energy `m = 3` wave packets trapped in the newly
     unvented buffer take **`52–96 ms`** to decay (producing an audible brief woodwind register
     carryover/chirp, compared to `20–24 ms` at `velocity <= 0.20`), matching a real clarinet's
     tendency to hang briefly when slurring down across the break without lip cushioning.
2. **Sub-threshold break dropout (`velocity < 0.10`):** Below normalized effort `0.10`
   (`gamma < gamma_th ~ 0.341`), loop gain drops below unity; crossing the break at
   `velocity <= 0.08` fails to lock into `m = 3` oscillation and yields quiet resonant air
   (`-57 to -59 dBFS`).
3. **Throat tuning brightness & simplified tone-hole geometry:** Short throat fingerings
   (`MIDI 65..68`) read `+6 to +8.8 cents` slightly bright relative to equal temperament, and
   each note uses a single lumped open-end cutoff rather than a full multi-hole branched lattice
   (so fork-fingering timbre shading and multiphonics are not modeled). No vibrato or pitch-bend
   key is wired in the minimal TOML schema yet.

---

## 6. What Transfers to Bass Clarinet (#96) vs. What Needs New Parameters

### Transfers directly
- Monotonic curved-lay Bernoulli reed solver (`G(dp) = dp + u(dp)`) and `|u|^1.35` jet noise.
- Two-segment bidirectional cylindrical waveguide, 4-tap passive cubic Lagrange fractional delay,
  and passive 3-port shunt vent junction.
- Reflection-weighted odd-harmonic phase compensation and decoupled tongue-aperture damping.

### Needs re-parameterization or structural extension for Bb Bass Clarinet
1. **Compass & 2x bore length:** Shift range down one octave to concert `Bb1/C2..E5`
   (`MIDI 34/36..76`), doubling delays (`tau ~ 190` samples at `Bb1` 58.27 Hz at `44.1 kHz`;
   increase circular buffer from `2048` to `4096` if supporting `96 kHz`).
2. **Lower tone-hole cutoff & reed mass/compliance:** Larger bore (~24 mm vs ~15 mm), wider hole
   spacing, and heavier cane reed require lowering `tonehole_cutoff_hz` from `1750 Hz` to
   `~950–1150 Hz` and `reed_cutoff_hz` from `3900 Hz` to `~2100–2500 Hz` so low chalumeau notes
   have Olin Reed's dark wooden edge rather than a scaled-down soprano brightness.
3. **Dual register-vent mechanism:** Real bass clarinets use **two automatic register vents**
   (a neck/upper vent for low clarion and a second body vent for upper clarion/altissimo)
   because a single compromise hole on a ~1.3 m bore cannot sit cleanly at `p_J = 0` across the
   entire twelfth; parameterize two MIDI-switched vent ratios/admittances plus small shunt
   inertance.
4. **Mouthpiece lay, attack inertia & metal bell radiation:** Increase `embouchure_zeta`
   (`~0.56–0.62`), lengthen default attack/tongue ramps (`~32–42 ms` vs `22 ms`), and shift body
   filtering down (`~450–680 Hz` wood resonance + upturned metal bell high-shelf radiation).

---

## 7. How Sound Was Evaluated

- **No physical acoustic monitoring:** This prototype ran in a headless remote Linux VM with no
  physical audio interface, speakers, headphones, or room playback, and was evaluated dry in
  isolation (never in a band mix).
- **Two evaluation channels used:**
  1. *Quantitative DSP QA (`clarinet_carbon/qa.py`):* Automated measurement of parabolic
     autocorrelation `f0`, cents error, early-vs-late pitch drift, FFT partial balance
     (`H2/H1`, `H3/H1`, `H5/H1`), power spectral centroid, active/tail RMS dBFS, sample peak,
     DC offset, NaN/Inf/clip counts, post-release `-60 dBFS` decay time, and register-break
     settling time / `f0/3` subharmonic rejection across all 14 WAVs plus under-blown stress
     probes.
  2. *Multimodal model audio file inspection:* Direct inspection of the rendered `.wav` files
     (`01`, `03`, `05`, `08`, `10`, `11`, `12`, `13`, `14`) through the assistant's multimodal
     audio reader (`view_file`), which caught a sub-threshold air puff on slow breath fade-outs
     (resolved by switching jet turbulence to `|u|^1.35`) and confirmed the descending-break
     carryover transient.
- **Production gate:** Automated metrics and model audio inspection do not clear CVM's listening
  gate. An Astra must play, audition on real monitoring in solo and mix context, and review any
  element considered for `#96`.
