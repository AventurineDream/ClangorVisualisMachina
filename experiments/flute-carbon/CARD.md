# Boehm Concert Flute · Jet & Bore Study · #99

Play concert MIDI (`59..96`, `B3` B-foot through `C7`). Minimal scores need only `midi`, `beat`, and `beats`:

```toml
title = "First breath"
tempo = 84

[[notes]]
midi = 62
beat = 0.0
beats = 2.0
articulation = "breath"
breath = [[0.0, 0.08], [0.3, 0.22], [0.7, 0.68], [1.0, 0.72]]

[[notes]]
midi = 74
beat = 2.0
beats = 2.0
legato = true
embouchure = 0.60
vibrato = 0.22
```

- **Low-context default:** Omit every gesture for a balanced `mf` phrase (`velocity = 0.68`, `breath = 0.76`, `embouchure = 0.50`, `tongue = 0.48`, `air = 0.34`, `vibrato = 0.14`).
- **Registers:** Low (`59..73`, `m = 1` warm fundamental), middle (`74..85`, `m = 2` overblown long tube), high (`86..96`, `m = 3` cross-fingered venting). Set `overblow_octave = true` on `59..73` with high `embouchure` and `breath` to hear a threshold-selected octave with the vent closed.
- **Monophonic chair:** One flute line per score (`beat`/`at` + `beats`, or `time` + `duration` in seconds). Begin with an attack. Set `legato = true` (`join = true`) on touching gates to slur in one continuous breath. Leave `legato = false` to tongue each step.

| Gesture `0..1` | Physical action and audible effect |
| --- | --- |
| `breath` | `0` closes the jet. `0.05..0.14` excites hollow, pitched tube air below the Hopf threshold; `0.20..1.0` blooms from soft subtone to vibrant `f`. |
| `embouchure` | Lip-to-labium distance and static jet offset (`0.5` neutral setting). Lower settings sound covered or hollow. Higher settings focus `H2` silver edge and upper-octave response (`±8c` roll shading). |
| `tongue` | `0.0` breath-only `ha`, `0.5` balanced `du`/`tu`, `1.0` fast `ta` pressure front with brief labium edge chiff. |
| `air` | Turbulent jet-shear dipole hiss (`0.34` default; `0.6+` intimate close-miked low breath). |
| `vibrato` | Delayed diaphragm breath-pressure vibrato (`5.3 Hz` default), coupling level, `H2` warmth, and subtle pitch shimmer. |
| `bend` | Headjoint roll in/out, `±2` semitones centered at `0.5`. |

Continuous gestures (`breath`, `embouchure`, `air`, `vibrato`, `bend`) accept a number, `[v0, v1, ...]`, or `[[fraction, value], ...]` knots on `[0, 1]`.

## Replay & Listening

Choose a fresh empty folder **outside** the Git worktree (requires `uv` and optional `ffmpeg` for EBU R128 metering):

```sh
uv run python experiments/flute-carbon/play.py /tmp/flute99
uv run python experiments/flute-carbon/play.py /tmp/flute-custom --score /tmp/line.toml
uv run pytest experiments/flute-carbon
```

Compare `matched/pastoral_neutral.wav`, `matched/pastoral_airy_loose.wav`, and `matched/pastoral_focused_bright.wav` solo and in `*_with_winds.wav` against the three-voice woodwind choir.
