# Draw a Tidal scene in TOML

For light layers, built-in palettes and characters from other cards, see [Lights and shared artwork](LIGHTS.md).

Work on a copy. Every shape, pivot and motion in these three cards is editable. The renderer has no knowledge of the subjects. Use the visuals checkout with Python 3.11+, uv and FFmpeg including ffplay for listening. Start at the repo root.

```sh
cp tools/tidal/bloom.toml ../my-flower.toml
uv run --frozen python tools/tidal/show.py ../my-flower.toml --check
uv run --frozen python tools/tidal/show.py ../my-flower.toml --frame 4 --png ../flower.png
uv run --frozen python tools/tidal/show.py ../my-flower.toml /path/to/music.wav --seconds 16
```

Change `count=12,step=30` to `count=6,step=60`. Press **r** to reread during playback. Try setting the petal's drive to `"air"` for high notes. Keep a good pose on screen while editing by running the still command again with a fresh filename. Supply audio to the still command for the actual band response. The default excerpt lasts 16 seconds. Set `--seconds` to cover the pose. A broken reload keeps the previous scene playing. Use `--check` in another terminal for diagnostics. **q** or **Esc** exits.

## A blank page

```toml
scene = "canvas"
seed = 5
motion = 1
response = 1
ink = ["#182536","#512e52","#fff9cc","#ed7f51","#badad5","#8dc2f7"]
paper = [0,1]
layers = [
  {use="flag", x=[[0,110],[8,530]], y=175, turn={amp=8,period=3}},
]
[symbols]
flag = [
  {path="M0 80 L0 -60",edge=2,width=4},
  {path="M0 -60 Q40 -85 90 -40 L0 0 Z",ink=3},
]
```

Start with one picture in `layers`. Add depth by putting distant rows first. Reuse a shape by naming its list of rows in `[symbols]`. The flag rotates around its local origin. Move the pole and cloth together by moving the parent. For an elbow or a fluke, make another symbol around that joint. Put all top-level fields above `[symbols]`.

| Field | Meaning |
| --- | --- |
| ink, paper, grain | 6–16 RGB colors. Paper takes 1–16 zero-based ink indices, blended top to bottom. Grain 0–32 adds a fixed, seeded texture. |
| box, oval | Centered [width, height] in pixels on a 640×360 stage, y down. |
| path | A single contour. M starts, L draws a line, Q takes a control and endpoint, C takes two controls and endpoint. Optional final Z closes the stroke. Coordinates are absolute within the symbol. |
| ink, edge, width on a shape | Fill, outline or both. Width is in local pixels. A fill closes the contour. |
| use | Draw a group of rows, e.g. `use="flag"`. Choose exactly one of use, path, box or oval per row. |
| x, y, turn, scale, sx, sy | Position, clockwise degrees, uniform scale and axis multipliers. A negative axis mirrors. Transforms apply around the local origin, then translate. |
| count, dx, dy, step | Up to 128 copies. Shift each by dx and dy in the parent and add step degrees. For a wheel, place a spoke away from zero inside a group and repeat the group. |
| offset, delay | Advance local time by offset seconds and subtract delay seconds per copy. Applies to children and animation curves. The live music signal stays on the playhead. |

A transform accepts a number, 2–96 increasing `[local second, value]` pairs, or a small table. A curve holds its endpoints. In `y={base=110,amp=8,period=4,phase=0.25,drive="low",amount=-16}` the shape floats around y=110, starts a quarter cycle in and rises up to 16 pixels with the bass. Base can itself be a curve. Period is in seconds. Drive takes low, mid, air or a score member name supplied through `--events`. An absent signal contributes zero. Use drive and amount together. For light intensity, use the optional `pulse` control in [Lights](LIGHTS.md). Check fast motion and dense patterns at multiple sizes.

The renderer limits nesting to eight levels including the root, with 2,500 expanded rows and 60,000 sampled points. Split long contours into simpler shapes or reduce count if a check fails. Old `[[mark]]` overlays still use the first six inks. Use `--motion reduced`, `--motion still` or `--mono` for alternative views.

## Play the two studies

With these two catalog albums installed, select the tracks by their zero-based positions. Use any other local song by replacing the audio path and choosing an excerpt it contains. No audio is bundled here.

```sh
sky=$(uv run --frozen python -c 'from clangor_visualis_machina.native import extract_album; print(extract_album("quiet-machinery-soft-ground-overhead.html.gz").tracks[8].audio)')
beat=$(uv run --frozen python -c 'from clangor_visualis_machina.native import extract_album; print(extract_album("coupon-seance-antiphons-for-heavy-shoes.html.gz").tracks[2].audio)')
uv run --frozen python tools/tidal/show.py tools/tidal/above.toml "$sky" --start 75.79 --seconds 24
uv run --frozen python tools/tidal/show.py tools/tidal/twelve.toml "$beat" --start 192 --seconds 24
```

- **Above the Timberline** uses Quiet Machinery’s “Lighter Than the Ground” by Vela Ring. Follow `pair` to `whale` to `fin`. Change the calf's offset to 0 to synchronize the tails.
- **Twelve** uses Coupon Séance’s “Twelve Strikes on the Subfloor” by Dale Rebate. Follow `deck` to `disc` to `rim`. Increase the hammer delay to send a slower wave around the record.

These Astra studies leave the original album visuals and credits intact. Both use only the three mixed audio bands. For movie output append `--raw 640 180` and pipe 640×360 RGB24 frames at 24 fps to FFmpeg. The review movies enlarge pixels twofold and fade the audio at the edges.
