# Nightjar • alto, tenor, baritone and bass saxophone

In a fresh instruments worktree with Python 3.11+, uv and FFmpeg, run `uv run --frozen cvm mix docs/examples/nightjar.toml --output ../call`. To hear just one change use `uv run --frozen cvm audition docs/examples/nightjar.toml --member Call --play air=0.78 --output ../airy`. Always choose new folders.

```toml
title = "Porch call"
duration = 4
tempo = 100
[[phrases]]
member = "Call"
instrument = "sax"
synth.model = "tenor"
pitches = [50, 53, 55, 57]
beats = [1, 0.67, 0.33, 2]
velocity = [0.55, 0.48, 0.7, 0.82]
legato = true
glide = 0.04
play.breath = [0.4, 0.9, 0.83, 0.31]
play.bend = [0.36, 0.5, 0.5, 0.45]
```

Write sounding MIDI. Choose alto 49–81, tenor 42–74 (default), baritone 36–69 or bass 30–62. A phrase is one player. Use separate members for chords. Standard fingering and vent changes are automatic. Remove legato and glide to tongue each step. Leave room after the last gate for `synth.release` in seconds (0.035–0.6, default 0.16). Keep a connected line within 32 seconds.

| Gesture from 0 to 1 | Listen for |
| --- | --- |
| breath | Closes at 0. More pressure adds edge as well as level. |
| embouchure | Increasing lip tension changes opening and tuning. Neutral at 0.5. |
| tongue | Soft to incisive at each new attack. |
| bend | Down two semitones to up two, centered at 0.5. |
| air | Stronger stream of air and grain in high partials. |
| vibrato | Delayed pitch and pressure movement. |
| growl | Rough modulation of pressure and pitch. |

Use `synth.air = 0.4` for a default, `play.air = [0.8,0.2]` across the phrase or `grid.air = [[0,0.75],[1,0.3]]` at beats. Standard pan is available. With a sax member on a band rig, save `--synth model=alto --synth air=0.32` using `cvm preset save`. Permit glide_from and glide_seconds on that member for connected lines. The existing tenor-sax and baritone-sax voices keep their original sounds.

## Listening session

Run `uv run --frozen python tools/nightjar/play.py ../nightjar`. Choose `--only duet` for the interlude or `--only tests` for the two comparisons. These are private local WAVs. Keep them out of Git.

- **Three at the Screen** uses the [same concert phrase](examples/nightjar.toml) three times at six-second intervals. At 18 seconds it repeats over [the trio](../tools/nightjar/club.toml). Try identifying the three players before checking the order below.
- **Across the Break** plays [one ten-second study](../tools/nightjar/register.toml) per horn, transposed from each low key. Listen for the swell, the vent crossing and bend, four tongue changes and the exposed high release.
- **Leave a Light On** joins [the arrangement](../tools/nightjar/porch.toml) and [Lantern's editable flight](../tools/nightjar/flight.toml). The moth calls first. Keep duration and tempo aligned at 22 s and 100 BPM. The porch scene is in the separate v2/astra-visuals review branch.

The model estimates effective length from the pitch and vent state. A periodic pressure wave drives a closing reed. Its flow excites up to 48 harmonics, colored by the reed response, open holes and bell. Motion includes small pressure fluctuations and a transient dip when crossing the register boundary. The player sets pitch directly. Full bore feedback, alternate fingerings, overblowing failures and individual measured horns are outside this study.

<details>
<summary>Listening key</summary>

Three at the Screen goes bass, alto, tenor in both rounds. Across the Break goes alto, tenor, bass.

</details>
