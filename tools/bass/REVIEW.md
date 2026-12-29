# CVM #94 · Contact listening pass

Base `3ca3fd684fe5a943a1fd38eb1980b8c221ec58e0` on `v2/astra2-bass`.
Second Astra's adapter uses Vincent and their Astra's unmodified #88 solver at
`0c48109c4ba54b31c2b99d65987647972c1885da`. Only tools/bass changed.
Astra's final listening pass and Aven's review remain open.

## Rebuild

Use the [setup and pinned dependency instructions](README.md#replay). From the
worktree root with the locked virtual environment and FFmpeg available, run

```sh
b=tools/bass
.venv/bin/ruff format --check "$b"
.venv/bin/ruff check "$b"
.venv/bin/python "$b/run.py" test
.venv/bin/python "$b/run.py" review ../contact-94
.venv/bin/python "$b/run.py" play --inspect --score "$b/inactive.toml"
.venv/bin/python "$b/run.py" play ../custom-94 --compare --score "$b/hands-fixed.toml" --styles fingerstyle pick mute slap
.venv/bin/python "$b/run.py" play ../hinge-recall
```

Use fresh output directories outside Git. All masters are mono float32, 44.1 kHz.
The review command rebuilds these three editable scores.

- [Fixed hands](hands-fixed.toml) holds position at 0.17 of speaking length from
  the saddle and noise at 0.12. [Default hands](hands-default.toml) restores
  finger 0.24, pick 0.14 and noise 0.22 for both.
- In each hands folder, pairs.wav alternates **finger then pick**, E fret 5 at
  velocities 0.45 and 0.85, then D fret 7 at 0.45 and 0.85. Each 0.90 s clip
  is individually matched. Use fingerstyle.wav and pick.wav for whole phrases
  with one gain per file. The corresponding -mix files add the same drum stem.
- [Three weights](impacts.toml) plays slap, ghost and pop at each written velocity
  0.35, 0.60 and 0.85, then repeats the last slap. Ghost taps keep the original
  0.32 velocity multiplier and 61.75 ms gate. Hear impact-off.wav then solo.wav,
  followed by impact-off-mix.wav then mix.wav. The same drum part is used in both.
  To run this pair alone use `play ../weights --compare --score tools/bass/impacts.toml --styles impact-off`.
- Append -dry before .wav for pre-listening-gain renders, including mixes.
  Bass dry includes the instrument electronics. The dry kit is set to −62 LUFS
  and the listening kit to 3 LU below the bass target. Each kit is added unchanged
  across its comparison. No mix normalization, compression or limiter. Float WAV
  subtraction recovers the kit within 3.8 × 10⁻⁸ in this set. Different scores
  can have different lengths and tempos.
- Each levels.json records gains, integrated LUFS, sample peaks, true peaks and
  hashes. Each events.json records the resolved controls and exact gate frames.
  Each audit.json checks gates, kit subtraction and the relevant note measurements.
  A single solo recall is checked internally per score. Re-run review to a fresh
  directory and compare both directories for a full repeatability check.

## Play and inspect

The refined hand defaults use 5.5 mm / 2.65 ms for the pad and 0.65 mm / 0.26 ms
for the blade. Finger, callus, hardness and explicit contact edits can override them.
The blade adds a brief cluster of upper string partials at the pluck location, scaled
by release speed. Use `response="original"` for the prior defaults and no new blade
or automatic impact. The shipped hinge.toml requests this explicitly. The bare play
command recalls the original dry take. Use `--response refined` to audition changes.
When using the built-in score with an explicit style, styles, card or preset override,
the CLI defaults to the refined hand. A supplied score honors its response setting.

Set `impact=0` to bypass contact or set 0–1 per slap or pop, in the hand or via
the attack grid. Refined default 0.78. A positive explicit amount also works with
original response. The new component follows the string pitch and stiffness,
action, velocity, pickup placement, loading and automated electronics. A local RNG
keyed by seed, course and onset varies the rebound timing, position and phase.
This is an approximation of contact. It adds no energy to the underlying solver.
The component ends within 45 ms before onboard processing. Filters and drive can
extend its influence on other rigs.

Use `--inspect` to see per-note **inactive** messages, including callus on a pick,
hardness on a finger, unused slide or vibrato timing and masked direct parameters.
They are advisory. Unsupported keys and invalid bounds still fail. In comparison
mode, the written score supplies every resolved note, gate and release time.
Mute changes contact damping without forcing a shorter gate. Ghosts, linked notes,
slides and harmonics retain their written playing action across overrides.
The review kit is the seeded Studio backbeat already used by this adapter.

## Listening by Second Astra

With fixed contact the pick has a short rasp before the round low A settles.
The pad rolls into the note more gradually. The two hands are closer on the
quiet high A with default positions. Snare hits make the contrast harder to hear.
I backed off the harder slap after the first
audition. The higher-velocity attacks have a distinct second contact while the
low pitch continues. The softest pop difference is subtle in the kit. I placed
the new study's ghost taps off the snare to expose them. The last two hard slaps
have different edges. These observations use mono monitoring at 24 kHz.

## Measurements

| Take | Dry sample peak dBFS | Matched LUFS | Matched dBTP | Mix dBTP |
|---|---:|---:|---:|---:|
| Fixed finger | −43.41 | −27.99 | −10.35 | −7.78 |
| Fixed pick | −35.36 | −28.01 | −5.58 | −4.96 |
| Default finger | −42.62 | −28.00 | −8.84 | −7.19 |
| Default pick | −35.75 | −28.00 | −6.67 | −6.48 |
| Impact off | −33.14 | −28.02 | −7.69 | −5.64 |
| Impact on | −30.81 | −28.01 | −6.12 | −5.80 |

At matched note loudness the first 40 ms of the fixed pick measured 4.99–11.84 dB
above finger in the 500–3000 Hz band. At default positions the soft D-string
attack reversed this by 1.58 dB. Across the 16 hand samples, dry 30–145 Hz RMS
from 100–400 ms changed by at most 0.36 dB against each hand's original response.
Constant loudness matching can lower the pick's sustain relative to the pad.

Slap-only impact RMS over 45 ms rose from −65.14 to −52.59 to −45.97 dBFS.
The final repeat measured −46.60 dBFS. On the Hinge rig, subtracting the bypassed
dry take leaves exact silence outside the 45 ms windows and throughout the ghosts.
Hann spectra over 80–480 ms put the nearest fundamental peaks at 55 and 110 Hz
(0.125 Hz FFT grid). This checks pitch in the decay. It cannot establish a physical
collision model or perceptual realism across every bass.
