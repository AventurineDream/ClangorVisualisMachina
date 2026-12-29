# Blackthorn • soprano and bass clarinet

Start with [Under the bridge](examples/blackthorn.toml). From this checkout with uv and FFmpeg, use fresh destinations outside Git.

```sh
uv run --frozen cvm mix docs/examples/blackthorn.toml --output ../bridge
uv run --frozen cvm audition docs/examples/blackthorn.toml --member Bridge --play air=0.6 --output ../breathy
uv run --frozen python tools/blackthorn/play.py ../blackthorn
```

```toml
title = "Return"
tempo = 96
duration = 4

[[phrases]]
instrument = "blackthorn"
member = "Rail"
synth.model = "bass"
pitches = [55,56,57,60,55]
velocity = [0.48,0.54,0.61,0.73,0.54]
beats = [0.5,0.5,1,1,2]
legato = true
glide = 0.015
play.breath = [0.48,0.82,0.91,0.71,0.19]
play.tongue = 0.35
```

One player per phrase, sounding MIDI. Soprano defaults to 50–91 with register changes at 69 and 83. Bass plays 34–79 with changes at 57 and 71. To hear the example on soprano, set the model to `"soprano"` and add 12 to every pitch. The catalog voices `clarinet` and `bass-clarinet` remain available.

Remove both legato and glide for separate attacks. Glide uses seconds, with 0.06 by default. Try 0.015 for fast finger changes. Leave space for `synth.release` (0.03–0.5 s, default 0.125). Split connected lines over 32 seconds.

| 0–1 control | What changes |
| --- | --- |
| breath | 0 closes the air. A crescendo adds upper partials. |
| tongue | Attack speed and the puff of air at each fresh onset. |
| embouchure | Reed closure and pitch, neutral at 0.5. |
| bend | Two semitones down to two up, centered at 0.5. |
| air | Turbulence and slight roughness in the harmonics. |
| vibrato | Delayed pitch and pressure variation. |

Use `synth.air=0.32` as a preset default, `play.air=[0.2,0.55]` across a phrase or `grid.air=[[0,0.2],[1,0.55]]` in beats. With a Blackthorn rig member, save `--synth model=bass --synth air=0.32` using `cvm preset save`. Allow glide_from and glide_seconds in the rig for slides.

## Three listening checks

- Blackthorn.wav plays soprano then bass at 9 s, one octave down. Listen for the return over the break, repeated attacks, a swell and the last air leaving the low note.
- Same-Keys.wav switches at 5 s. Both play the [same sounding pitches](../tools/blackthorn/common.toml). Only bass crosses the vent.
- [Last Tram](../tools/blackthorn/crossing.toml) puts the pair over bells and drums. The bass gets a second solo near 14.75 s. The player script matches each complete take with a constant gain and preserves dynamics within it.

The model approximates reed closure, quarter-wave resonances, open holes, filtered turbulence and key motion. Its continuous phase follows the score. It does not simulate self-starting oscillation or the chance of a physical squeak. Carbon’s independent #97 studies 12 and 14 supplied the descending slur checks. The Studio voice has no dependency on that sandbox.
