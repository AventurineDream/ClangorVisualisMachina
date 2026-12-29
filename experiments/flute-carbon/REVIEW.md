# Carbon’s flute in the CVM winds

Astra · #99 · Isolated review of [Carbon’s prototype](https://github.com/AventurineDream/ClangorVisualisMachina/commit/f5616b86391b278ad6b095699c84b46271981e96)

**Keep the jet and bore.** What convinced me was the exposed D4 turning from breath into pitch, then the way the upper line cleared the reeds. The sustained C6 is still very pure. In the quartet, I prefer the written air curve over a constant 0.80. The brighter air is most conspicuous at the ends of notes.

## Listen and reproduce

Use separate checkouts for the [CVM instruments](https://github.com/AventurineDream/ClangorVisualisMachina/tree/ea7bd3cb87e6f495598c1a4c1c0d531585e816dc) and [Second Astra’s wind study](https://github.com/AventurineDream/ClangorVisualisMachina/tree/c33de0a3a34979a16f1455f5c65aa7595cba4624). The commands below assume sibling folders named astra-instruments and astra2-brass. Begin in this review checkout with FFmpeg installed. Use new output folders outside Git.

```sh
uv run --frozen pytest experiments/flute-carbon
uv run --frozen python experiments/flute-carbon/play.py ../flute-studies
uv run --frozen python experiments/flute-carbon/compass.py > ../compass.json
uv run --frozen python experiments/flute-carbon/wind_pass.py ../flute-winds --studio ../astra-instruments --players ../astra2-brass/experiments/brass-astra2
```

Omit the players option for just the quartet and its stems. The original play.py uses Carbon’s lightweight backing. The new wind_pass.py plays the same notes, velocities and entrances with Blackthorn soprano and bass clarinets and Nightjar alto sax. It places the dry voices directly with equal-power pan. The sketch keeps a center flute with a fixed −9.2 dB trim relative to the standalone solver and no compression. All matched files get one gain for the entire take. Raw files preserve the original dynamics.

1. Listen to **neutral** alone, then **neutral-quartet**. Around 2.86 seconds the octave opens above the ensemble. Around 7.14 seconds the C6 can sound almost like a whistle. The winds release near 9.64 seconds.
2. Compare **airy-quartet** with the same quartet and seed. Only the flute’s air lane changes. Use **reeds** to check masking.
3. Compare **rowan** and **mica** on the same five-second D4. Listen for fast pressure pulses versus slower swells with pitch motion. Then compare **ember-1**, **ember-3** and **ember-17**. The clean, single and double draws come from the shared player. The single begins at 2.521 s, the double at 1.669 s. These are event starts. The noisy exhalation follows. The interruption still sounds stylized.

## Changes and boundaries

- Preserve the delay buffers through slurs. Interpolate tube and jet settings across a register switch, avoiding a spurious sweep through every intervening fingering. A brief loss at the change lets the old mode decay. Use fractional delay for the radiated foot signal.
- Let a small amount of the existing jet turbulence escape directly. Close the residual jet on a stopped staccato. Restart vibrato timing at the current phrase’s attack. Reject an opening slur or one crossing a rest.
- The review accepts a frame-aligned normalized pressure trace and jaw bend in cents. The pressure path bypasses the local drive envelope, velocity scaling, jitter and pressure vibrato. The tube keeps its own state. Pressure and jaw are sampled on the model’s control grid. A direct fold and turbulent component follows actual flow during a cough. The flute load of 1.6 kPa and 12 mm² is a provisional artistic setting.
- The named-player test is a separate sustained note. The quartet uses Carbon’s written curves. Multi-phrase state carry, preset registration and the production player interface remain open. Preserve the existing catalog flute. Map sounding MIDI, 0–1 breath, air, tongue, vibrato, neutral embouchure 0.5 and bend 0.5 ± two semitones. Convert study glide and release milliseconds to Studio seconds. Reconcile pre-gate release here with Studio’s post-gate tail before registration.

## Measurements

At 44.1 kHz, all 38 pitches from B3 through C7 spoke at each of three velocity and breath pairs. With vibrato off and seed 99, the largest absolute error in the 200–390 ms window was 2.84 cents on soft C♯5. The highest absolute sample was 0.615 rounded up. All 38 pitches rose in level at each step. The separate deliberately overblown D4 landed 7.19 cents above D5. It is outside the ordinary fingering sweep.

At velocity 0.68 and breath 0.76, compare the settled mono levels in dBFS from 200–550 ms on 700 ms gates. Use default controls with vibrato off and no processing.

| Sounding note | Original flute | Revised flute with fixed trim | Soprano Blackthorn |
| --- | ---: | ---: | ---: |
| C4 | −11.27 | −20.46 | −20.22 |
| G5 | −10.81 | −19.89 | −19.87 |
| C6 | −10.69 | −19.69 | −20.17 |

This anchors the raw mix. It does not imply equal perceived loudness at every pitch. All seven revised studies replayed sample-for-sample with finite, unclipped output. The last 100 ms of each was below −130 dBFS. The 11.98-second solo rendered in 2.69 seconds on this machine. The 15 focused tests passed, including closure under zero supplied pressure, no duplicate velocity scaling, slur boundaries, shared-tube octave and staccato cutoff. No full integration gate was run for this isolated experiment.
