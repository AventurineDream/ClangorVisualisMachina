# Plan the air before recording

From `experiments/brass-astra2`, use Python 3.12 with NumPy and SciPy.
No compiler, audio hardware or FFmpeg is needed to forecast.

```sh
python forecast.py margin.toml --at 5 --at 11.5 --suggest --json /tmp/air-1.json
python breath.py /tmp/air-take-1 --score saved.toml
```

The second command renders into a fresh directory with cc and FFmpeg.
Read **lost tone** first. The pressure can fail while the reserve still looks
positive. A forced breath can leave a full-looking ending after the line breaks.
Read **empty**, **minimum** and **events** together. The suggested mark is
optional. The command leaves the score alone. Compare `margin.toml` and
`saved.toml` to see how to take one beat from a note and reattack after it.

Pick a file in `starters/`. Each is an editable idea for one player.

| Start | Try |
| --- | --- |
| `choirboy.toml` | Clear tone, quick refill. Shorten the gap. |
| `tidal.toml` | Let a slow swell ride across a join. A leaky seal spends air. |
| `last-set.toml` | Near the limit. Watch the rasp, cut and catch breath. |
| `thin-air.toml` | Low pressure ceiling with ordinary reserve. Try a full breath. |
| `deep-diver.toml` | Long audible draw into a large reserve. |

```toml
body="tidal"
horn="tenor"
motion=0.8
inhale_sound=1
tempo=96
feel="soft attack, steady breath, taper off"
smoke=[[0,0],[6,1]]
notes=[
  {at=0, beats=6, midi=62},
  {at=7, beats=2, midi=65, attack=0.6, breath=0.8, inhale=1},
]
```

- Count from beat 0. The readout uses one-based bar/beat. Supply sounding MIDI.
- Use `join=true` on a touching change. Use `tie=true` to continue the same note
  with only at, beats and midi. Use `blocks.toml` for a split and `swap.toml` for two horns.
- `--at` can repeat. **Held** freezes demand. **Written** follows the score, including rests.
- Set `smoke=0` to remove the added effect. Set `cough=0` to guarantee no cough.
  Try `smoke=1`, `cough=1`, `cough_seed=17` for an exaggerated take. Omit the
  cough seed when disabling cough. These are fictional sound choices.
- Keep the named body and try `habit="rowan"` with motion above zero.
  All five starting points can change. [Details and units](BREATH.md).
