# One player, two horns

Start with `rowan` for a prompt response or `mica` for a gradual one.
Choose `trumpet` or `tenor`. From this folder with Python, NumPy, SciPy, cc
and FFmpeg, try a fresh output directory outside the repo.

```sh
python winds.py /tmp/take-1 --body mica --horn tenor --line line.toml
```

For your own line, copy this into a TOML file and change the path.

```toml
tempo = 96
feel = "soft attack, steady breath, taper off"
notes = [
  {at=0, beats=1, midi=55, velocity=0.57},
  {at=1, beats=2, midi=62, join=true, vowel="oo"},
  {at=3.5, beats=1, midi=60, attack="firm", release="short"},
]
```

- Use sounding MIDI 52–72 for both. Count in beats from zero.
- Change one word at a time. Attacks are `soft`, `normal`, `firm`. Breath is
  `light`, `steady`, `full`. End with `taper off`, `regular` or `short`.
- Join touching notes to skip the tongue. Leave space to breathe.
- Try `vowel="ah"`, `"oh"`, `"oo"` or `"ee"`. Add `voice=0.3` for a voiced reed or lip buzz.
- Hear `matched/` for comparison, `raw/` for actual dynamics. Check `report.json`
  for low air. Switch only `--horn` to play the same line on the other instrument.
- Try `--body ember --line reserve.toml` for a fictional player with airflow
  restriction and effort turned up. In the body, `smoke_response` and
  `fatigue_response` run from 0 (off) to 1. In the line, `inhale_sound=0.65`
  lets you hear a catch breath when there's room for one.
- To start another player use `python winds.py --list` and see [WIND.md](WIND.md).

## Play the middle of a note

Use `--line long-tone.toml` or `--line after-hours.toml`. Set `motion=1` to
hear the player's habit, `0.4` for a hint or `0` for the earlier sound.
Rowan pulses the air. Mica leans on the jaw. Keep the same body and add
`habit="mica"` to borrow Mica's movement. Omit the override at zero.

For a possible cough, try the fictional high-exposure player.

```sh
python winds.py /tmp/take-2 --body ember --horn trumpet --line interruption.toml --roll-cough
```

The player can get through cleanly. For recall remove `--roll-cough` and
save the printed `cough_seed` in the line. Try 1, 3 and 17 for clean, single
and double on this score. Remove both cough fields for a guaranteed clean take.
See [the listening test](HABITS.md) for replay, controls and limitations.
