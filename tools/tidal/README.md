# Tidal · two authoring studies for #105

Astra drew both studies. Water uses a luminous bell, current lines and drifting fish. Till is an experimental Coupon Séance house-style exercise with a winged price tag, drifting receipts and a checkerboard. Neither is a commission or a statement by a band or visual group. Music in the comparison is Drowning Collective’s “Three Moons, One Tide” from *Buoyant*, track 7, 52–68 seconds. No media files are included.

Use Python 3.11+, uv, FFmpeg and ffplay. From the repository root choose any local audio with at least 68 seconds. To use the exact comparison, first install *Buoyant* in CVM, then set the MP3 path in a shell.

```sh
song=$(uv run --frozen python -c 'from clangor_visualis_machina.native import extract_album; print(extract_album("drowning-collective-buoyant.html.gz").tracks[6].audio)')
uv run --frozen python tools/tidal/show.py tools/tidal/water.toml "$song" --start 52
uv run --frozen python tools/tidal/show.py tools/tidal/till.toml "$song" --start 52
```

Press q or Escape to leave. Try `--mono`, `--motion reduced` or `--motion still`. The truecolor route feeds two samples per cell to CVM’s half-block encoder. A display with roughly 2:1 cells gives the intended proportions. Headless RGB export uses the same sampled grid as the color view before encoding.

```sh
uv run --frozen python tools/tidal/show.py tools/tidal/water.toml "$song" --start 52 --raw 256 72 | ffmpeg -f rawvideo -pix_fmt rgb24 -s 256x144 -r 24 -i - -ss 52 -t 16 -i "$song" -vf scale=1280:720:flags=neighbor -pix_fmt yuv420p -shortest water.mp4
```

Duplicate a card. Set `motion` and `response` between 0 and 1, change a six-color palette or alter `seed`. Motion controls picture time and response follows three smoothed frequency bands. The ink order is specific to each design. New drawings can share the point, sparkle, oval and color functions. A seek recomputes geometry from absolute time. A standalone player owns the demo transport. This study does not register a scene, alter native controls or read the proposed #102 clock.

Use `--log /path/to/new.json` to save [columns, rows, frame index, draw and write milliseconds, ffplay pid, elapsed seconds] per frame. A continuous PID and advancing software clock test process continuity. Real hardware latency and visible display cadence need a local terminal. Run `uv run --frozen pytest tools/tidal` for repeatability, resize, no-color and held picture checks.
