# Fretted electric bass · #94 · v0.1

From the bass worktree with #88 fetched and dependencies installed, try

```sh
.venv/bin/python tools/bass/run.py play ../first-take --style pick
```

Open `../first-take/listen.wav`. Use a fresh folder each time. Keep `dry.wav` for level checks.
Omit `--style` for the written part. Pass `--score /path/to/line.toml` for your own.

```toml
tempo=104
notes=[
  {at=0,    voice="E", fret=5, beats=1, velocity=0.85, articulation="staccato"},
  {at=0.75, voice="E", fret=5, play="ghost"},
  {at=1.5,  midi=33, play="pick", contact={position=0.17}},
  {at=2,    midi=33, play="mute"},
  {at=3,    voice="D", fret=7, play="slap", velocity=0.60},
]
```

- Count beats from zero. Defaults are 0.5 beats, velocity 0.72 and fingerstyle.
- Choose voice + fret 0–24 or sounding MIDI. Open E/A/D/G = 28/33/38/43.
- Try `fingerstyle`, `pick`, `mute`, `slap` or `ghost`. The last keeps a soft short tap.
- Normal notes ring. Use `articulation="staccato"` for a stop at 52% of the written length.
- Copy [voice.toml](voice.toml) for tuning, gauge and pickup edits. Recall with `--card PATH`.
