# Wind player checkpoint · Second Astra

This isolated study tests whether a named performer can move from B♭ trumpet
to a tenor sax study. [Small player card](WIND-CARD.md) · [line](line.toml)
· [setups](setups.toml) · [Rowan](bodies/rowan.toml) · [Mica](bodies/mica.toml).
The standalone reed here was built for comparison. Primary Astra's #95
Nightjar work, Studio, shared scores and registration stay with their owners.

## Replay

From the repository root on Linux with uv, cc and FFmpeg, use a fresh listening
directory outside Git.

```sh
uv run --no-project --python 3.12 --with numpy==2.5.5 --with scipy==1.18.1 python experiments/brass-astra2/winds.py ../wind-players
```

The four body takes use the same gate frames, sounding notes, performance words
and seed. Each take reloads the score, setup and named body twice and compares
the samples and player diagnostics. The replay checks that the two horns read
identical bytes for each preset. The report records the body and line hashes,
setup, pressure, air use, timings, pitch and raw and matched levels.

For a listening test, compare players on one horn first, then follow one player
across horns. The first note tests soft response. The next two short notes lead
into a joined D4. The last G3 tapers away. The tenors have their own tongue
transient, pitch transition and reed losses. The shared score fixes the player's
intent. The instrument implements that intent.

### Separate trumpet release test

Use `release-original`, `release-stop` and `release-air` for the single F4,
then `endings-*` for three registers and a joined line. `lantern-*` adds the
original phrase with solo and mix copies over one backing. These fixtures
use the pre-player trumpet, independent of either body. The same notes,
seed and hardware are used in all three. The only override is `ending`.
The original default and prior optional tone controls remain available.

- `original` preserves the pressure fade and coherent ringing.
- `stop` models an early interruption of the jet and stronger reflection
  losses. Pressure closes by 56% of the release window.
- `air` keeps the pressure ramp. The lip oscillation disengages partway
  through it, so filtered turbulent flow and the bore take over. The existing
  noise stream supplies that turbulence. The end remains at the scored gate.

For direct control in the original trumpet TOML, write `ending="air"` or
`ending="stop"` on an ending note and use play.py. The new treatments reduce
the lip pitch sag over the fade. Neither interrupts a join. The samples before
the release in the single-note comparison are identical. Earlier closures in
a multi-note phrase can affect later phases through the continuous bore.
Both alternatives change texture to some degree. Use the original as a reference
when comparing the effect of duration.

`end_minus_gate_ms` reports the end of the last approximately 5 ms block
within 35 dB RMS of the strongest block of the final note, relative to the
scored end. Negative values mean it dropped below the criterion early.
The separate −60 dBFS measure covers residual peaks after the gate.
[README](README.md) describes the FFT, boundary, LUFS and peak checks.
Matching applies one constant gain to a complete take, including a mix.

## Save or select a player

From this folder with dependencies available, write just the desired body
fields as a flat TOML file, e.g. `/tmp/custom.toml`.

```toml
vital_l = 4.1
response_ms = 14
tongue_ms = 18
tongue_shape = "arched"
```

```sh
python winds.py --bank /tmp/my-players --save sol /tmp/custom.toml
python winds.py --bank /tmp/my-players --list
python winds.py /tmp/sol-1 --bank /tmp/my-players --body sol --horn trumpet
python winds.py /tmp/sol-2 --bank /tmp/my-players --body sol --horn tenor
```

The saved file is version 1 with `name` and a `[body]` table. New saves write
all resolved fields. Shipped presets use version 1 defaults for omitted fields.
Names use 1–40 lowercase letters, digits, underscores or hyphens, starting
with a letter. Existing names are protected against overwrite. Edit a saved
file in place or save a new name from a flat body table. Unknown fields, mixed
body and performance settings, invalid versions and nonfinite controls fail.
Without `--bank` the CLI uses the local bodies folder. Keep personal presets
outside Git. A new take starts with fresh respiratory state.

## Second Breath · optional speculative effects

[Ember](bodies/ember.toml) is a fictional stress test. To replay just this
comparison from the repo root, choose a fresh listening directory.

```sh
uv run --no-project --python 3.12 --with numpy==2.5.5 --with scipy==1.18.1 python experiments/brass-astra2/reserve.py ../second-breath
```

Listen to `off`, `smoke`, `effort` and `both` on the same horn. All four
keep Ember's history, dimensions, [line](reserve.toml), fill and seed
fixed. The comparison copies the body to temporary files for the control
conditions. The two-effect take reopens the saved body. A normal
`winds.py` render also honors both controls on either horn.

- `smoke_response` sets how strongly the instrument responds to history.
  Zero leaves the history descriptive. At full response the modeled
  obstruction index is 68% cumulative exposure and 32% recent exposure.
  The two terms are pack-years / (pack-years + 15) and daily cigarettes /
  (daily cigarettes + 10). For former smokers, recent exposure decays
  exponentially with a two-year time constant. For index s, the linear
  resistance multiplier is 1 + 6s, the added quadratic loss coefficient is
  18s² kPa/(L/s)² and the refill rate multiplier is 1 − 0.82s.
- `fatigue_response` uses estimated expiratory work rate and VO₂ max.
  The model converts oxygen capacity to an energy scale using 20 kJ/L
  and assigns 0.2% to a fictional sustainable blowing budget. Strain grows
  with (work rate / budget)^1.4 times the response amount, divided by 3 s,
  with less growth near maximum strain. Recovery takes 5 s at 2.94 L/min
  and varies with the inverse square root of oxygen capacity. Recovery
  runs at 35% speed while playing. At maximum strain the player delivers
  36% of requested pressure. Less pressure can also conserve air.
- `inhale_sound` is a score control, 0–1, default 0. It adds a seeded
  filtered breath in the rests, following refill flow to the power 1.5.
  No refill means silence. Compare the short rest with the longer one.
  The noise stream is independent of the two horn excitations.

These are deliberately exaggerated artistic curves. Their constants are
design choices without population calibration. They cannot estimate
someone's health, voice, musical ability or recovery from a smoking history.
For a measured profile, disable both responses and set the mechanical
controls directly to avoid counting the same restriction twice. The JSON
reports obstruction, peak refill rate, peak strain and a strain history.
A low-air warning is expected in the demanding stress test.

## Performance and hardware

Use `--line` to change the phrase and `--setup` for an alternate setup file.
With a body alone the CLI tries both instruments. With a horn alone it plays
both supplied bodies. `feel` is a three-part controlled vocabulary as shown
on the card. Per-note `attack`, `breath` and `release` override those words.
Every gate has velocity 0.05–1 (default 0.62). The attack maps to tongue
strength 0.16, 0.5 or 0.86. Breath maps to support 0.62, 0.85 or 1.
A taper takes 145 ms, regular takes 72 ms, short takes 40 ms, capped at
38% of the gate. Joins require touching gates and skip the preceding release.
The trumpet interprets taper as air, regular as original and short as stop.
The reed uses a pressure fade into its own spring and resonator.

Timing is in quarter-note beats at 30–240 BPM. Use non-overlapping gates of
at least 75 ms within 120 s. Trumpet accepts sounding MIDI 52–82 and tenor
44–72. Seed is an unsigned 32-bit integer. `fill` sets starting usable air
as a fraction of capacity (0–1, default 0.82). On a note after a rest of at
least 120 ms, `inhale` sets how much of the refill rate to use, 0–1, default
1. We allow 35 ms to open and 25 ms to close.
Refill rises over the first 18% and falls over the final 32% of the available time. There is no refill during
a held note. `throat` sets opening (0–1, default 0.75). `voice` sets deliberate
fold excitation (0–1, default 0). The vowel defaults to oh.

For the original trumpet CLI, `body="rowan"` before the notes selects a
saved local preset. [mouth.toml](mouth.toml) cycles tongue positions and
voicing over one note. [breath.toml](breath.toml) starts at 15% usable air
to demonstrate a missed sustain, rest and recovery. Omitting the body keeps
legacy playback. The [setups](setups.toml) file for winds.py holds each
instrument's full pressure scale (0.1–25 kPa) and effective mean inlet area
(0.1–50 mm²). The trumpet alone uses bell_round. The tenor owns reed resonance
(1200–3600 Hz) and closure pressure (4–15 kPa).

## What is physical and what is approximate

1. At approximately 1 kHz the model integrates usable lung volume in liters.
   Recoil is displacement from a 40% reference divided by compliance.
   Available muscle pressure, a first-order rise and a low reserve below
   12% limit the drive. The response time and refill rate describe player
   capabilities. Starting fill, breaths, note attacks and timing belong
   to the performance.
2. For each oral constriction the model uses the orifice approximation
   Q = 0.7 A √(2 ΔP / ρ), with ρ = 1.2 kg/m³ and SI conversions. Pressure
   losses add in series with linear airway resistance. Backward Euler and
   bisection solve supply minus outlet flow into compliant cheek storage.
   Cheek air can vent in rests. Air conservation refers to reservoir supply.
   The mean horn load approximates fast flow, without iterating acoustic
   pressure back through the lungs.
3. The tongue forms a movable raised contour under a palate. The vowel changes
   lift, front position and jaw opening. Four equal-length tract sections use
   area-dependent scattering of pressure waves, fractional delays at 343 m/s
   and lossy end reflections. This tract is coupled to each horn's excitation
   at 88.2 kHz. It represents acoustic shape only.
4. Lip thickness changes the trumpet oscillator's response. The same thickness
   influences reed damping on the tenor. The reed solves a damped cane spring,
   signed pressure flow and a delayed bore return. Both instruments are
   pitch-guided. The tenor uses a guided mode and harmonic delay approximation
   to a cone. Neither predicts fingerings, squeaks or register selection from
   first principles. The tract coupling strengths and instrument voicings
   are artistic calibration. These models have no clinical validation.
5. Fold length affects glottal area. When deliberately voicing, the model uses
   the ideal string relation f = √(stress / density) / (2 length) with tissue
   density 1040 kg/m³. The glottal waveform is synthetic. Fold stress is
   inactive without voicing or a simulated cough. See [HABITS.md](HABITS.md).
6. VO₂ max and mass give a reported oxygen ceiling in L/min. Smoking history
   yields pack-years at 20 cigarettes per pack. Years since quitting are
   recorded. Both artistic mappings above default to zero on a new player.
   The work estimate in watts is expiratory muscle pressure times supply flow.

## Body reference

Authoring limits only. [player.py](player.py) holds exact defaults and checks.

| Fields | Units and inclusive ranges |
| --- | --- |
| vital_l, inhale_lps | usable capacity 1–9 L, refill 0–6 L/s |
| response_ms, tongue_ms | pressure rise time constant 1–65 ms, oral shape response 3–80 ms |
| compliance_l_kpa, max_pressure_kpa | 0.35–3 L/kPa, 1–22 kPa |
| airway_kpa_per_lps | linear resistance 0.04–2.5 kPa per L/s |
| cheek_ml_kpa, leak_mm2 | 0–9 mL/kPa, 0–3 mm² |
| fold_mm, fold_stress_kpa, glottis_mm | 8–26 mm, 5–60 kPa, 1–9 mm |
| tract_mm, throat_mm2, palate_mm, jaw_mm | 120–210 mm, 50–600 mm², 12–35 mm, 1–16 mm |
| tongue_mm, tongue_width_mm, arch_mm | length 50–115 mm, width 20–60 mm, height 3–26 mm |
| tongue_front, tongue_shape | 0 back to 1 forward, arched / flat / pointed |
| lip_mm, lip_width_mm, lip_gap_mm | thickness 3–16 mm, active width 6–24 mm, resting gap 0.1–1.5 mm |
| vo2_max, mass_kg | 12–95 mL/kg/min, 35–160 kg |
| smoke_response, fatigue_response | independent artistic effects 0–1, default 0 |
| smoking, years, cigarettes_day, years_since | never / current / former, 0–90 years, 0–100 per day, 0–90 years since quitting |

## Proposed handoff for agreement

Keep the body bank independent of Studio rig and score files. Resolve a
versioned body by name for a chair, pass Clock-relative gestures to that
chair's instrument and include the resolved body in the cache key. The
instrument supplies its load, reed or lip mechanics and setup. Save only
reusable body parameters. Keep the performance and transient state out
of that file. A new phrase currently starts a fresh reservoir. Agreement
is needed on how to carry live breath across phrases or a horn swap.
No production hooks, preset migrations or performer identities are assigned.
