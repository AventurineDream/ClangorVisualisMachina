# Filigree

Run `uv run cvm mix docs/examples/filigree.toml --output bells` with FFmpeg and a fresh output folder. Change only `synth.model` to compare `pad`, `bell` and `bass` on the same phrase. Try [Night Ferry](examples/salt.toml) for a backing arrangement using all three colors. The score plays on its own and leaves space for the separate #97 solo.

```toml
title = "Rafter"
duration = 5
tempo = 100
[[phrases]]
member = "Loom"
instrument = "additive"
synth.model = "bass"
pitches = [38, 45, 41, 38]
beats = [1, 0.5, 0.5, 4]
legato = true
glide = 0.06
play.bright = [0.15, 0.8, 0.4]
grid.focus = [[0,0],[1,0.8],[2,0.2],[4,0.6]]
```

| 0–1 gesture | What moves |
| --- | --- |
| bright | Upper partial levels, keeping the root steady |
| focus | A band from roughly the second to the 28th harmonic |
| hollow | Attenuation of even groups, using the nearest integer for a bell |
| drift | Slow changes in phase and stereo placement |
| pan, width | Standard Studio controls |

Use a constant `synth.bright` etc. as a preset starting point. `play` and beat grids override that setting. Decay and release continue after the last written step, so leave space at the end. For an A/B run `uv run cvm audition docs/examples/filigree.toml --member Loom --play bright=0.15 --output soft`.

Build a bank with `synth.partials = [[1,1,0],[2.73,0.42,1.4],[5.44,0.2,3]]`. Each row gives the frequency ratio (0.25–48), level (0–1) and exponential decay rate per second (0–50, zero holds). Start with an audible root at ratio 1. Use up to 32 rows. The highest pitch in a connected line sets a common upper limit for its partials. Split wide leaps if the low notes need their full spectrum. Keep notes and connected lines within 32 seconds. For named presets on a band’s additive member, use `cvm preset save` with `--synth model=bell` or `--synth 'partials=[[1,1,0],[2.73,0.42,1.4]]'`.
