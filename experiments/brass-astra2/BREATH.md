# One player across the winds · standalone #113 review

Second Astra's offline wind experiment. The local breath-planning interface
is a proposal for discussion with the #90 owner. No shared registration.
The [card](BREATH-CARD.md) starts with the silent forecast.

## Replay

From the repository root with uv, FFmpeg and a C99 compiler, choose a fresh output
directory outside Git.

```sh
uv run --no-project --python 3.12 --with numpy==2.5.5 --with scipy==1.18.1 python experiments/brass-astra2/breath.py ../one-player
```

Add `--score experiments/brass-astra2/eight.toml` for just one take. To inspect
before playing, replace `breath.py ../one-player` in the full command with
`forecast.py experiments/brass-astra2/margin.toml --suggest --at 5`.

1. Compare `trumpet-failed` with `trumpet-saved`, then the tenor pair. Same gate end,
   one earlier note shortened by a quarter note and the next one rearticulated.
   The forecast tests the candidate, the replay checks it against `saved.toml`.
   The composer keeps the decision.
2. `ties` splits the long D, `blocks` also starts a block on that tie. Both
   must match the unsplit PCM and all reservoir, pressure and strain samples.
   `swap` switches from trumpet to tenor with a deliberately limited catch breath.
3. `eight.toml` is the original eight-bar study *The far buoy*. Each horn plays
   the same events at smoke 0, 0.5, 1 and a continuous sweep over the held G
   from beat 10 to 14. Only smoke changes within a set. Refer to `fixed/` to
   keep the gain identical. `raw/` retains unscaled mono float PCM and
   `matched/` applies a single measured gain per take, targeting −22 LUFS
   subject to a common true-peak guard. No compression.
4. `draw-3` and `draw-17` change only the cough seed. The score seed drives
   attack noise, support, jaw, refill, wheeze and rasp streams independently.
   The runs check horn noise, jaw and support hashes and raw PCM recall.
   `card-*` renders each editable starter. No audition implies an artist's choice.

Each text file is a short forecast. `report.json` contains resolved score inputs,
probe times, events, control snapshots, pressure and volume samples, timings,
raw and matched levels, audio hashes and measured outcomes. A single forecast
with `--json PATH` creates a new file. A forecast builds the control requests
(including seeded jitter) and never compiles or runs the acoustic loops.

## What the numbers mean

- One player per performance, one tempo, quarter-note beats from zero, meter
  1–16 quarter notes (default 4). Event bar and beat are one-based. Sample
  times begin at zero. A control tick spans 44 samples at 44.1 kHz, about 1 ms.
  Sections use absolute beats. One initial fill is a fraction of starting
  effective capacity. Only a new performance starts fresh.
- The control solver first prepares the full gesture timeline and its rest
  windows. At each block or requested sample boundary it advances to the next
  control tick and carries litres, pressure command, compliant mouth pressure,
  effort debt, forced-breath position and elapsed time. Geometry smoothing,
  motor phases and seed streams share the global clock. No rest is inferred
  from a split. A real rest of at least 120 ms permits the following note's
  `inhale` amount. The final ring-out is 450 ms with no automatic free refill.
  The offline adapter buffers a continuous acoustic pass per horn before
  yielding PCM chunks. It needs the entire score in advance. It cannot resume
  an arbitrary live bore from a respiratory snapshot.
- The litre ledger obeys start + replenished = spent + leak + spill + final.
  Only air admitted counts as replenished. Spent is the useful share of lung
  outflow, including air committed to cheek storage. Leak is the share assigned
  to the open seal plus a low-reserve bypass. Used = spent + leak. The ratio
  uses end capacity and can exceed 1 after draws. Phrase rows exclude gaps.
  Global totals include them. Samples every 250 ms, at attacks, at the minimum
  and at the end include effective capacity and written time to zero.
- A pressure-dependent leak can exhaust the last air. Below 12% reserve the
  session model routes a growing fraction of the seal leak upstream of the
  weakened mouth. The bypass scales with the square root of the available
  commanded pressure. Only a supply-limited outflow actually reaching zero
  counts as empty. No arbitrary near-zero tolerance. An initially empty
  player is reported separately from the first positive-to-zero crossing.
  After exhaustion a reflex draw can begin after 45 ms and lasts at most
  about half a second. It spends real intake time. A broken slur needs a fresh
  articulation to speak again. The earlier standalone studies retain their
  original low-air path.
- The held projection freezes the current pressure request, geometry, opening,
  load and automation while the same flow, recoil and strain equations advance
  in 10 ms increments up to 60 s. A sealed low-air limit, no drain, no driving
  pressure or an exceeded horizon earns no finite estimate. The written
  projection uses the actual control ticks through the score, with automation,
  draws and interruptions. No crossing through the end makes no promise about
  a longer score. The JSON linear rate is only litres divided by instantaneous
  L/s. Phrase probes use 250 ms after onset or the last tick if shorter.
  `--at BEAT` samples the current tick for another probe.
- Cut is a pressure warning inside a gate, allowing up to 110 ms to speak
  and excluding the taper and deliberate cough suppression. Local thresholds
  are 0.005 of trumpet scale and 0.06 of tenor scale. Strain marks debt
  crossing 0.45. Rasp and wheeze use control levels 0.15 and 0.015. A cough
  draw reports scheduling. Driven requires a live gate and at least 0.025 kPa
  during the first pulse. Audibility depends on the horn and context.
- Audio evidence is independent. The final note check uses 60 ms Hann windows
  every 10 ms, requiring four successive windows with at least 12% of spectral
  energy near the expected fundamental, above a −35 dB relative amplitude
  floor. It can lose a weak or noisy note early. A forced inhale can be louder
  than the last tone. Draw windows give RMS difference against the clean take
  over 400 ms. The difference can include previous changes to pressure or phase.
  For attack, pitch, seam and tail checks see [WIND.md](WIND.md).
- Suggestions try at most eight edits at touching seams before the first
  failure, preferring bar lines. They borrow 0.5–4 beats from the previous
  gate. Each candidate reruns the full forecast. A rewrite flag means this
  search did not find a single successful mark. Other edits may still work.

## Controls and adapter boundary

Body TOML contains physical settings only. Learned motor habits live in
`habits.toml`. `surf` (0–1) colours the real intake with low, slowly shifting
turbulence, scaled by motion. Scores supply fill, breath, inhale, articulation
and local changes. [WIND.md](WIND.md) has the physical bank and [HABITS.md](HABITS.md)
has the original motor controls and legacy history-only cough.

Use `python design.py tidal inlet --capacity 0.6 --leak 0.4` in this folder
to save a new body without overwriting one. Give it `habit="tidal"` in the
score when using motion. The optional unit controls map linearly to the
same existing fields. Unspecified fields are copied exactly.

| Control 0–1 | Destination |
| --- | --- |
| capacity, pressure | vital_l 1–9 L, max_pressure_kpa 1–22 kPa |
| refill, leak | inhale_lps 0–6 L/s, leak_mm2 0–3 mm² |
| resistance | airway_kpa_per_lps 0.04–2.5 kPa per L/s |
| note breath, attack | normalized pressure request and tongue, also accept the card's words |
| note throat, inhale | constriction at 0 to open at 1, preceding refill fraction |
| tension, aperture | −16 to +16 reference cents, 0.5–1.5 times the lip opening |
| rasp | low-reserve roughness with no exposure history required |
| smoke | artistic exposure amount independent of categorical history |

Tension, aperture, rasp and smoke accept constants or strictly increasing
absolute `[[beat,value],...]` pairs with linear interpolation and held ends.
Tension and aperture default to 0.5. The other two default to zero.
The smoke lane scales effective capacity by 1 − 0.42 × smoke. Capacity loss
spills any surplus immediately. Increasing capacity never fills it. The lane
occupies the remaining range of the saved obstruction and fatigue curves.
It reduces intake speed, increases pressure loss and effort, brings up terminal
rasp below 42% reserve and adds strain-dependent wheeze on actual intake.
Set `inhale_sound` above zero to hear intake and wheeze. Zero smoke preserves
the saved history path. For a clean exposure baseline use a clean body or
disable its `smoke_response` too. All mappings are fictional sound design.

With smoke automation active and cough enabled, an uncoughed control pass
sets hazard from exposure, delivered pressure and effort. A cumulative
hazard draw uses its own seed. The final solve applies the actual interruption
to pressure and reserve. Later risk comes from the rehearsal, without recursive
rescheduling. Amount zero guarantees no cough. The static earlier history
path retains its previous draws when the additional lane is zero.

### Proposal for Primary Astra

See [jet_example.py](jet_example.py) and `test_zero_effect_and_bridge`.
The instrument supplies a normalized demand vector (one velocity and attack
mapping), an ordered load per note in kPa and mm² and an absolute clock.
`respiration.deliver` returns the common control clock, performance, motion,
intake wheeze and inspection details. Interpolate delivered kPa once.
Apply horn-specific pitch, aperture, gate and interruption response. The
reference jaw is in cents, interruption is 0–1 and the synthetic throat
source needs pressure coupling. Do not apply another velocity envelope or
vibrato. The proposed example gives an ideal free-jet speed in m/s for a
chosen load. Flute tuning and validation remain with the adapter owner.
One session spans all blocks for that player. Cache the entire deterministic
session including the body, habits, loads, timeline and seeds. A production
streaming contract would need carried acoustic state and rest lookahead.
