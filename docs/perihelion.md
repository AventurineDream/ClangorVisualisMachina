# Perihelion

CVM V2 • offline subtractive synth • first listening draft

Save this as `first.toml` and run `cvm mix first.toml --output first-take` from an installed draft. Use a fresh output directory. The example needs no band rig.

```toml
title = "First orbit"
tempo = 100
duration = 4
[[phrases]]
member = "Keys"
instrument = "subtractive"
synth.model = "claw"
pitches = [41, 48, 53, 41]
beats = [1, 0.5, 0.5, 2]
velocity = [0.91, 0.64, 0.72, 0.87]
legato = true
glide = 0.07
grid.open = [[0,0.05],[0.5,0.76],[1,0.12],[2.4,0.67],[3.5,0.03]]
play.heat = [0.1, 0.65, 0.1]
```

Change just `synth.model` to keep the performance. Use `brass` for a rounded twin saw, `velvet` for slow ensemble chords, `needle` for a short pulse, `claw` for sub and drive, `flare` for sync and `glass` for metallic partials. Play chords as nested pitch arrays. A connected phrase needs equal chord sizes and lasts up to 32 seconds. Leave time for release.

| Gesture | 0 to 1 |
| --- | --- |
| `open` | Raise the filter up to 3½ octaves |
| `heat` | Add drive and resonance while trimming level |
| `tide` | Darken and widen, shifting pulse width and adding ring modulation |
| `tear` | Sweep oscillator B into sync and cross-modulation |
| `pan`, `width` | Left to right, or mono to native stereo width |

Use `play.NAME` for a value or evenly spaced curve. Use `grid.NAME` for beat offsets. Choose either per control. Ask `cvm preset design` for bounds or `cvm preset design flare` for one expanded patch.

With a rig, omit `instrument` and move the `synth` fields to your own named band preset. Add a gesture like `synth.macros.bark = ["cutoff 2","pulse -.2"]` and play it with `play.bark = [0,1,0]`. Keep, rename or discard any of your experiments.
