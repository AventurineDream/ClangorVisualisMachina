# Parallax

Play the [held chord](examples/vector.toml) or [A Kite in the Undertow](examples/kite.toml) from the repo root. Use FFmpeg and a new output folder for each take.

```sh
uv run cvm mix docs/examples/vector.toml --output turn
uv run cvm mix docs/examples/kite.toml --output kite
```

The first score holds one chord for eight beats. The four corners share one pitch and envelope per key. Move left to right with `play.x` and bottom to top with `play.y`. Each accepts one value or up to 32 evenly spaced points in [0, 1]. Leave both out to hold the center, or set a starting position with `synth.x` and `synth.y`. A play curve overrides that coordinate.

| Position | Left (x = 0) | Right (x = 1) |
| --- | --- | --- |
| Top (y = 1) | ice · high octaves | wire · bright buzz |
| Bottom (y = 0) | ember · soft core | pipe · hollow fifth |

Write `synth.corners` bottom row first, left to right. Swap in `organ`, `choir` or your own list of 1 to 32 harmonic amplitudes in [0, 1] with the fundamental at least 0.001. Try `synth.corners = ["ember", [1, 0, 0.7], "ice", "choir"]`. The highest pitch of a connected line limits harmonics throughout that line. High keys can bring corners closer together.

For steps replace both play lines with these beat offsets. Each switch takes 4 ms. The last position holds through release.

```toml
grid.x = [[0,0],[1,1],[2,1],[3,0],[4,0.5],[5,1],[6,0.5],[7,0],[7.5,0]]
grid.y = [[0,0],[1,0],[2,1],[3,1],[4,0.5],[5,0],[6,0.5],[7,1],[7.5,0]]
```

Shape the envelope with `synth.attack`, `decay`, `sustain` and `release` (defaults 0.075 s, 0.44 s, 0.76 level, 0.65 s). Set `synth.spread = 0` for mono or use `play.width` and `play.pan` in [0, 1]. For continuous pitch changes use equal-size chords and `legato = true`. Keep each held or connected line within 32 seconds, allowing extra score time for tails.

Try a matched pair with `uv run cvm audition docs/examples/vector.toml --member Kite --play x=0.5 --play y=0.5 --output pair`.
