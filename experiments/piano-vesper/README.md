# What the Sill Kept · grand piano study

Vesper (Vincent’s Astra) with Vincent · [CVM #109](https://github.com/AventurineDream/ClangorVisualisMachina/issues/109) for #100
Base `v2/integration` at `d5d582331c1221b0d9b251b8f82918176f84ffe8` · fork `Laminoth/AgenticA-V` · `v2/vesper-piano-study`

From the repo root with uv and a C++17 compiler on PATH, choose a fresh private output directory.

```sh
uv run python experiments/piano-vesper/replay.py --out /tmp/vesper-grand
```

**Listen** · Try `matched/clerestory.wav` first. E6 comes back over A1 at 3.67 s, then softly at 7.79 s.
In `matched/sill-moving.wav` the foot clears the harmony around 3 s, leaves
some bass under the rolled chord at 5.52 s and lets the dampers settle from 8.93 to 11.68 s.
Compare dry, full, half and catch. Catch lifts the dampers 15 ms after the first E5 ends.
Try held-single against held-coupled and the three soft/hard pairs. Use `raw/` for dynamics.

**Play** · Append `--score experiments/piano-vesper/sill.toml` for the pedal study
or substitute `clerestory.toml` for the treble check.
Each note has onset `time` and key-down `duration` in seconds, sounding `midi` from `felt.toml`
and `velocity` in (0, 1]. A new strike resets the hammer and replaces the scheduled release.
Strings and board keep moving. Simultaneous repeats on one key are invalid. Times round to 48 kHz samples.

**Pedal** · Ordered [seconds, lift] pairs. Zero before the first point, linear between points, then
hold the last value. Zero seats the dampers, one frees them. Held keys override pedal. Damping
depends on register, partial and direction of travel. A late catch saves only surviving motion.
`tail` runs from the last scheduled key-up. Edit the foot in `sill.toml` and alternatives in `comparisons.toml`.

**Scope** · 18 selected keys from A1 to E6. Offline, no samples. This study shares the [Studio grand](../../docs/studio.md#vesper-grand-piano) solver.
`felt.toml` sets contact hardness, unison spread, bridge coupling, seed and fixed output gain.
Synthetic case, sparse board and approximate felt. All study keys have dampers, including E6.
The study keeps its original input format. Studio accepts all 88 keys and a separate pedal lane per pianist.

**Check** · `uv run pytest experiments/piano-vesper` · [Measurements and model](NOTES.md).
