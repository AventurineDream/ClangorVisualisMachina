# Across the room · CVM #113

Second Astra's isolated wind study for Aven. Listen before adopting any defaults.
Run from the project root with a C99 compiler and FFmpeg. Choose an empty
destination outside Git.

```sh
uv run --no-project --python 3.12 --with numpy==2.5.5 --with scipy==1.18.1 python experiments/brass-astra2/holds.py ../wind-habits
```

## Listen

1. Start with `matched/trumpet-rowan-middle.wav` and `trumpet-mica-middle.wav`.
   Can you match them to `tenor-rowan-A-middle.wav` and `tenor-rowan-B-middle.wav`?
   The mystery pair uses a fresh seed and **one** body. Listen for the pace
   of the swells and how far the pitch travels inside each swell.
2. Compare each named player with their `-still-middle` control. The three-second
   cuts omit the first and last second of D4. Both cut edges have 15 ms fades.
   The uncropped versions keep the entire attack, release and ring-out.
3. Try the `-phrase` files for the same two breaths and joins on each horn.
   The last note lets you hear how the habit settles back into the scored taper.
4. On either instrument play `ember-clean`, `ember-cough-3` and `ember-cough-17`.
   The pressure interruption starts at 2.521 s for the single and 1.669 s
   for the double. The noisy pulse follows the closing of the folds.

Each raw rendering is checked twice. `report.json` records the score and
overrides, seeds, body hash, habit, instrument setup, sampled air history,
cough draws, true peaks and PCM hashes. FFmpeg measures integrated loudness.
Each matched file gets one constant gain, including the independent middle cuts.
Check dynamics on the raw files. No compressor or post-render tremolo.

For the sustained D4, `middle` measures seconds 1 to 4 before cutting. The
pitch estimate interpolates the fundamental peak in 80 ms Hann windows at
10 ms hops. Pitch and level spans are 95th minus 5th percentile. The level
rate is the strongest 0.5–8 Hz component of the centred dB envelope when
the span exceeds 1 dB. This short window only gives a rough rate. A static
pitch estimate over a long window can miss the swings. The brief passing
notes have no settled pitch measurement. Attack time is relative to each
note's strongest 5 ms RMS block, so a higher crest can move the reading
even when the first samples are identical.

## Write

Start with [the card](WIND-CARD.md). The body, setup and performance files
remain separate. `motion` and `cough` are line amounts from 0 to 1, both off
when omitted. At positive motion, the body name selects a table in
[habits.toml](habits.toml). Give a different `habit` to try a learned gesture
on another body. To design a new one, copy the table into a file supplied
with `--habits PATH`. Unknown names fail explicitly.

| Habit field | Range | Meaning |
| --- | --- | --- |
| support_hz, jaw_hz | 0.25–8 Hz | Average motion rates on a shared wandering clock |
| support_depth | 0–0.25 | Fractional pressure modulation before the lung and mouth solve |
| swell | 0–0.2 | Slower pressure arc at about 0.38 Hz |
| bend | 0–35 cents | Reference jaw depth before the instrument response |
| lag | 0–1 cycle | Initial jaw delay relative to support |

The clock runs through joined notes and restarts at an articulation. Gestures
under 340 ms stay plain. Motion eases in after 140 ms and out before the
last 160 ms. The moving jaw alters oral and lip areas. On trumpet it also
changes lip aim and aperture bias against a fixed valve slot. On tenor
it shifts the guided cone mode and the reed feels the pressure change.
These are calibrated musical gestures. Neither voice is fully self-oscillating.

## Interrupt

The optional cough is fictional sound design. The obstruction index already
includes the body's opt-in smoke response. Above 0.50, a smooth ramp reaches
full effect at 0.76. The maximum draw rate is 0.4 per eligible second times
the score amount. Ember reaches about 0.219 at full amount. The process skips
the first 320 ms and final second of each connected phrase, with at least
2.5 s between starts. A draw can produce a single pulse or a double (38%).
These choices have no medical or predictive meaning.

Folds constrict under a pressure command, then open into a turbulent, falling
voiced burst. It uses the player's fold frequency and the existing oral
waveguide. The buzz or reed mode gives way and recovers while the bore keeps
running. The cough consumes the player's available air. The trigger follows
the scored gate, so a scheduled event can be inaudible on an empty reservoir.
Only sustained phrases are eligible. Short staccato lines stay clear.

The event stream uses the unsigned 32-bit `cough_seed` or the line seed.
`--roll-cough` chooses one new seed per invocation, prints it and records it
in the report. The ordinary attack noise and habit streams stay fixed.
A separate stream supplies the pulse texture. Horn swaps keep the same draws.

## Listening key and integration

A borrows Mica's habit. B uses Rowan's. Both use Rowan's body and seed 211.
The references share seed 127. All four phrase files use seed 213.

For #90 discussion, keep a learned habit reference beside the body reference,
pass amounts as performance choices, and include resolved values and seeds
in the render key. Rolling belongs at take creation. Never reroll on playback.
No shared contract, body migration or Studio wiring is part of this study.
