# Tidal lights and shared artwork

Start at the root of the CVM visuals checkout with Python 3.11+, uv and FFmpeg. You can make a still before choosing a song.

```sh
uv run --frozen python tools/tidal/show.py --presets
uv run --frozen python tools/tidal/show.py --new lotus crossfire --palette lagoon --out ../stage.toml
uv run --frozen python tools/tidal/show.py ../stage.toml --frame 2 --png ../stage.png
uv run --frozen python tools/tidal/show.py ../stage.toml /path/to/music.wav
```

In the second light row of the new file, change the light's spread to `[[0,0.04],[6,0.70],[10,0.12]]`. Press **r** to reload. A bad edit keeps the last valid picture running. Use `--check` to locate the error. Press **q** to leave. Export commands require a fresh filename.

## Pick a drawing

| Family | Presets | What changes |
| --- | --- | --- |
| Mandala | lotus, lace | Open nested petals or weave a fine rotating mesh |
| Mandala | cutglass, sundial | Counterrotate angular facets or trace a radial dial |
| Fractal | julia, coast | Pan and scale a precomputed Julia set or Mandelbrot boundary |
| Fractal | coral, snow | Flex branching fans or a radial frost pattern |
| Laser | crossfire, harp | Sweep two crossing fans or a bank of narrow beams |
| Laser | silk, tunnel | Scan translucent sheets or travel through polygon rings |

Choose **ion**, **orchid**, **lagoon**, **ember**, **glacier** or **acid** for the whole card or an individual light. A custom card can supply `ink` in place of `palette`. Inks 0 and 1 usually form the background. The default beam colors are `colors=[2,3,4,5]`, with the hot core last.

```toml
scene = "canvas"
palette = "ion"
layers = [
  {light="coral", detail=5, depth=4, drive="mid", amount=0.3, gain=0.52},
  {light="silk", palette="orchid", spread=[[0,0.1],[6,0.5]], gain=[[2,0],[4,0.56]]},
]
```

Rows draw in order, so a character after a beam can block it. Place up to 16 lights at the top level. Start with one or two on a small terminal. Each additional light costs a full image pass.

| Control | Meaning |
| --- | --- |
| x, y, turn | Center in 640 × 360 drawing units and rotation in degrees. Defaults are 320, 180 and 0. |
| scale, spread | Scale up to 5. Spread from 0 to 1 controls opening, branching angle or field travel. |
| rate, offset | Animation speed from −3 to 3 and phase offset in seconds. Offset leaves written keyframes on the scene clock. |
| drive, amount | Choose low, mid, air or a score member. Amount runs from 0 to 1 and scales the motion response. |
| pulse | Optional intensity response to drive, −1 to 1. Zero keeps the written gain. |
| gain, glow | Exposure and halo from 0 to 1. Gain accepts a number or eased time points. Keep changes gradual. |
| detail | 3–24 spokes or rays, 3–12 branching arms or 10–56 field iterations. |
| depth, width | 1–6 rings, branch levels or projectors and 0.35–3 stroke multiplier. Omit both on julia and coast. |

Position, turn, scale and spread take [canvas motion controls](CANVAS.md), including keyed paths and periodic or music-driven offsets. Gain uses scene time. Use `amount` for geometry and `pulse` for light. For example, `{light="silk",drive="low",amount=0,gain=0.45,pulse=0.6}` raises gain from 0.45 to 0.72 at peak bass. Negative values dip on the beat. The renderer multiplies the written gain by `1 + pulse × signal` and clips to 0–1, so a fade to zero stays dark. Leave headroom below 1 for a positive pulse. Check the busiest passage for overlapping light changes. Use `--motion reduced`, `--motion still` or `--mono` as needed. Review new combinations at the actual playback size. The flash meter is a regression check with viewing assumptions.

## Bring a character into another scene

List the names first. Save a copy to separate the character from future changes to its original card.

```sh
uv run --frozen python tools/tidal/show.py tools/tidal/above.toml --symbols
uv run --frozen python tools/tidal/show.py tools/tidal/above.toml --save-symbol whale --out ../whale.toml
uv run --frozen python tools/tidal/show.py ../whale.toml --frame 3 --png ../whale.png
```

The copy includes the whale, fluke, fin, sparkle, local animation, palette and existing credits. Use `--credit "…"` to append attribution. To follow future edits, link to the original card instead. Here is a complete new card to save beside the exported whale.

```toml
scene = "canvas"
palette = "glacier"
credits = ["Whale from Astra · Above the Timberline"]
library.sky = {file="whale.toml", recolor={8="#76edf4"}}
layers = [
  {light="snow", gain=0.62},
  {use="sky.whale", x=[[0,60],[12,500]], y={base=172,amp=20,period=6}},
]
```

Use `library.sky="whale.toml"` to keep every original color. Swaps use the source ink numbers and affect only that alias. For a live link, edit the source and press **r** in the player. Keep the character and all its parts local to one source file. A linked file's own imports are not followed. Up to 12 sources can live in the card folder or subfolders, each a TOML file of at most 512 KiB. Include source files when sharing linked cards and carry their credits into your own card.

## Replay the studies

Both are experimental Astra studies with existing Coupon Séance recordings. Install the two albums in CVM first. The Saturn file is one continuous recording.

```sh
saturn=$(uv run --frozen python -c 'from clangor_visualis_machina.native import extract_album; print(extract_album("coupon-seance-saturn.html.gz").tracks[6].audio)')
ghost=$(uv run --frozen python -c 'from clangor_visualis_machina.native import extract_album; print(extract_album("coupon-seance-buy-one-haunt-one-free.html.gz").tracks[3].audio)')
uv run --frozen python tools/tidal/show.py tools/tidal/receipt.toml "$saturn" --start 623.046 --seconds 24
uv run --frozen python tools/tidal/show.py tools/tidal/sounding.toml "$ghost" --start 96 --seconds 24
```

- **After Closing** follows “We Kept the Receipt.” The flower folds into the snare roll and the beam fans open onto the kick around 14.75 seconds.
- **Sounding** follows “The Ghost in the Coin Return.” The two whales share one linked drawing from `above.toml`. Change the second whale's offset to synchronize their fins.

Use `uv run --frozen pytest tools/tidal` to exercise the cards, palette swaps, independent copies, error messages and renderer. The player remains a standalone authoring study for #105.
