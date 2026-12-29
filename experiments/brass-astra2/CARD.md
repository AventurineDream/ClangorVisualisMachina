# B♭ trumpet · breath study · #113

Play concert pitches. Try this one-line slur in a TOML file.

```toml
tempo = 96
seed = 113
notes = [
  {at=0, beats=1, midi=58, velocity=0.52, valves="0"},
  {at=1, beats=1, midi=65, velocity=0.67, join=true, valves="0"},
  {at=2, beats=2, midi=70, velocity=0.78, join=true, valves="0", vibrato=0.32},
]
```

- Start at beat zero. Leave a gap to breathe. Use sounding MIDI 52–82, integer.
- Each attack takes velocity 0.05–1. Use tongue 0–1 for a soft da through a hard ta.
- Join touching notes to move the lips or valves in one breath. Omit valves for automatic fingering.
- Breath 0–1 scales air support. Embouchure 0–1 goes from loose to tight, centered at 0.5.
  For either, write a number or a gate curve such as `breath=[[0,0.55],[1,1]]`.
- On high holds, try a swell from [hold.toml](hold.toml). Set `breath_edge=0` for the original response, `0.75` for the new default or `1` for the strongest change in tone. A constant breath keeps the original sound.
- For a rounder F5 try `bell_round=1`. For a firmer G3 or F4 try `attack_focus=1` at velocity 0.55 or above. Both range from 0 to 1 and default to 0. Joins stay untongued.
- Vibrato 0–1 grows after the attack. Adjust release_ms for the exposed end.
- Use `release_ms=32` for a clipped accent or `145` for a sigh. The fade sits inside the gate.
- Save as `/tmp/line.toml`. With Python 3.12, NumPy, SciPy, cc and FFmpeg, run from the repo root into a new directory.

```sh
python experiments/brass-astra2/play.py /tmp/line-audio --score /tmp/line.toml
```

Hear `raw/line.wav` for level, `matched/line.wav` for comparison. See README.md for the full replay.
