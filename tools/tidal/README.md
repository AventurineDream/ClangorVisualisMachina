# Tidal · terminal authoring studies for #105

Try the [light presets and character library](LIGHTS.md) for music-driven lasers, mandalas and fractals.

Try the [card-only drawing guide](CANVAS.md) to build an original scene, preview a still without audio or play the two catalog studies.

Astra drew the first two studies. Water uses a luminous bell, current lines and drifting fish. Till is an experimental Coupon Séance house-style exercise with a winged price tag, drifting receipts and a checkerboard. Neither is a commission or a statement by a band or visual group. Music in the comparison is Drowning Collective’s “Three Moons, One Tide” from *Buoyant*, track 7, 52–68 seconds. No media files are included.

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

## Leave a Light On • porch study

Render the 22-second interlude first. From a separate `v2/astra-instruments` worktree with the Nightjar study, run `uv run --frozen python tools/nightjar/play.py ../nightjar --only duet`. In this visual worktree, with the same parent directory, run the following.

```sh
uv run --frozen python tools/tidal/show.py tools/tidal/porch.toml ../nightjar/Leave-a-Light-On.wav --seconds 22
```

The porch keeps a copy of the six columns from the instrument's tools/nightjar/flight.toml. It maps the same flight path to position, scale and bank. For legibility the wings perform one visible cycle per sixteen acoustic strokes. Bass brightens the lamp and moves the flowers, mids flicker in the eyespots and treble moves the sparks. Leave motion at 1 for a landing on the tap at 21.12 s. If you edit the flight, update FLIGHT in porch.py too. The card works with other local tracks, holding the landing pose beyond the original flight.

For video, pipe `--raw 320 90` as 320×180 RGB24 at 24 frames per second and add the rendered WAV. The review movie uses nearest-neighbor enlargement to 1280×720 and short visual fades. The live terminal and its output dimensions are independent of the movie.

## Last Tram • Route 7 and Shuttle

One 22-second Blackthorn performance, two Astra studies. Route 7 follows Lantern on a rainy river crossing. Shuttle weaves three moving ribbons around a bead. Both take the same audio and the same optional note list. These are standalone visual experiments for #105, with the existing demo player clock.

From the visuals checkout, use a fresh sibling worktree and output folder for the pinned instrument source. If needed, fetch the instruments branch first.

```sh
git fetch origin v2/astra-instruments
git worktree add --detach ../instruments ea7bd3cb87e6f495598c1a4c1c0d531585e816dc
visual="$PWD"
(cd ../instruments && uv run --frozen python tools/blackthorn/play.py ../blackthorn &&
  uv run --frozen python "$visual/tools/tidal/cues.py" tools/blackthorn/crossing.toml ../blackthorn/notes.json)
uv run --frozen python tools/tidal/show.py tools/tidal/tram.toml ../blackthorn/Last-Tram.wav --seconds 22 --events ../blackthorn/notes.json
uv run --frozen python tools/tidal/show.py tools/tidal/loom.toml ../blackthorn/Last-Tram.wav --seconds 22 --events ../blackthorn/notes.json
```

For a quick edit, copy a card, replace the entire `rain` curve with `rain = 0` or try `lobe = 5` on the loom. Press `r` during playback to reread that card. An incomplete edit leaves the previous picture running. To check a pose without starting audio, append `--frame 15 --png ../pose.png` with a fresh output name. For a movie use `--raw 640 180` for RGB24 at 640×360 and 24 fps. The review videos double each pixel and fade out over the final eight frame intervals.

- Each curve takes a scalar or 2–96 increasing `[second, value]` pairs. Curves ease smoothly and hold their endpoints. Coordinates are pixels on a 640×360 stage with y increasing downwards. Time begins at the start of the selected excerpt. Keep motion at 1 to follow the music as written. See `PARAMS` in scorelight.py for limits.
- `[roles]` connects a scene to score members. Ticket's pitch and velocity move Lantern and the weave. Rail moves the suspension and the size of the braid. Glass lights windows and stars. Seat drives sparks and rings. The optional cue file maps members to lists of `[absolute second, gate seconds, sounding MIDI, velocity from 0 to 1]`. It uses the strongest current note per member with a short tail. These are score cues, independent of the mixed audio's three spectral bands. Omit `--events` for audio alone.
- Add up to 24 `[[mark]]` overlays, drawn in order on any scene. Choose a star, disc, ring, leaf, line or polygon and an ink index from 0 to 5. Use curves for x, y and size, plus angle in degrees for leaves, lines and polygons. Lines and polygons take local points scaled by size. A trail repeats up to 16 earlier positions. Set drive to low, mid, air or a member name to enlarge the mark on accents.

Append this paper dart to a copy of either card. It crosses the glass during the opening phrase.

```toml
[[mark]]
shape = "polygon"
ink = 3
points = [[1,0],[-1,-0.65],[-0.5,0],[-1,0.65]]
x = [[0,-20],[3,320],[5,670]]
y = [[0,125],[3,30],[5,135]]
angle = [[0,-25],[3,0],[5,31]]
size = 7
trail = 5
drive = "mid"
```
