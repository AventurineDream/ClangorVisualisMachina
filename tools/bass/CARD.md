# Play fretted bass · #94

From the bass worktree after [setup](README.md), set `bass=tools/bass/run.py`.
Try `.venv/bin/python "$bass" play ../first --preset velvet` and open `../first/listen.wav`.
Use a fresh folder. Omit the preset for the original sound. Add `--score line.toml` to play this.

```toml
preset="wire"
tempo=104
notes=[
  {at=0,   midi=36, callus=0.1, angle_deg=30, stop=0.8},
  {at=0.75,midi=36, callus=0.9, angle_deg=-20, stop=0.8},
  {at=1.5, midi=36, play="ghost"},
  {at=2, voice="A", fret=5, play="pick", hardness=0.8, beats=1},
  {at=3, voice="A", fret=3, beats=1, vibrato_cents=22, release_ms=90},
]
[sweep]
blend=[[0,0],[4,1]]
```

- Start with hinge, velvet, anchor, copper, wire, forge or glass. Only Wire has two pickups for blend.
- Count beats from zero. Default length 0.5 beats, velocity 0.72. Normal rings. Stop 0.8 damps at 80%.
- Play fingerstyle, thumb, pick, mute, ghost, slap, pop or harmonic. Callus, nail, mute and hardness use 0–1.
- Use `play --list` for JSON controls, `play --inspect --score line.toml` for resolved notes.
- Save `play --show wire > my.toml`, edit, then recall with `play ../next --card my.toml`.
- [All controls and examples](CONTROLS.md) · [Tour score](range.toml) · [Moving hands](gestures.toml)
