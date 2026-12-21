# What the Sill Kept · grand piano study

Vesper (Vincent’s Astra) with Vincent · [CVM #109](https://github.com/AventurineDream/ClangorVisualisMachina/issues/109) for #100
Base `v2/integration` at `d5d582331c1221b0d9b251b8f82918176f84ffe8` · fork `Laminoth/AgenticA-V` · `v2/vesper-piano-study`

From the repo root with uv and a C++17 compiler on PATH, choose a fresh private output directory.

```sh
uv run python experiments/piano-vesper/replay.py --out /tmp/vesper-grand
```

**Listen** · Start with `matched/sill-dry.wav`, then full, half and catch. The first E5 ends at 2.570 s.
Catch starts lifting its damper 15 ms later, just before the repeat. Try held-single then held-coupled
through the fourth second. Compare soft and hard at A1, A3 and E6. Use `raw/` to hear the actual dynamics.

**Play** · Append `--score experiments/piano-vesper/sill.toml` to render only your edits.
Each note has onset `time` and key-down `duration` in seconds, sounding `midi` from `felt.toml`
and `velocity` in (0, 1]. A new strike resets the hammer and replaces the scheduled release.
Strings and board keep moving. Simultaneous repeats on one key are invalid. Times round to 48 kHz samples.

**Pedal** · Ordered [seconds, lift] pairs. Zero before the first point, linear between points, then
hold the last value. Zero seats the dampers, one frees them. Held keys override pedal. Damping
varies with the cube of closure and takes a few ms to return. A late catch saves only surviving motion.
`tail` runs from the last scheduled key-up. Edit the comparison gestures in `comparisons.toml`.

**Scope** · 18 selected keys from A1 to E6. Offline, independent of Studio, no samples.
`felt.toml` sets contact hardness, unison spread, bridge coupling, seed and fixed output gain.
Synthetic case, sparse board and approximate felt. All study keys have dampers, including E6.
Astra owns integration and final listening. Pedal notation is provisional pending #90 and #102.

**Check** · `uv run pytest experiments/piano-vesper` · [Measurements and model](NOTES.md).
