# V1 trailer

A 60-second trailer in two formats, 1920×1080 and 1080×1920, built entirely
from the player itself and the albums' own audio.

```bash
uv run python tools/trailer/render.py                # both masters, placeholder read
uv run python tools/trailer/render.py --takes ~/vo   # recorded lines, one <line id>.wav each
uv run python tools/trailer/render.py --format vertical
```

The albums must be installed in the player's data folder first (`cvm`, then
`a` on each album, or **Install** in the library). Output goes to
`build/trailer/`, which git ignores; nothing is uploaded or published.

| File | What it is |
|---|---|
| `cvm-trailer-v1-landscape.mp4`, `cvm-trailer-v1-vertical.mp4` | The masters, captions burned in |
| `*.srt`, `*.vtt` | Caption sidecars, one pair per master |
| `cvm-trailer-v1-read.md` | The timed read: line, start, slot, notes |
| `cvm-trailer-v1-mix.wav`, `-music-bed.wav`, `-read.wav` | The mix, the music alone and the read alone |
| `*-sheet.png` | One frame every two seconds |
| `cvm-trailer-v1-report.json` | Live counts, durations, loudness and peaks |

## How it works

- `capture.py` runs the real player, library or Commission wizard in a
  pseudo-terminal on a virtual clock, so every frame lands exactly on the
  30 fps grid and scripted keys arrive on the beat; `vt.py` paints the
  terminal output to pixels. Captures are cached under `build/trailer/work/`
  by their spec and the player's source.
- `plan.py` lays out the edit from `trailer.toml`: segments last whole bars at
  their own tempo, so every cut lands on a downbeat, and read-heads describe
  the tape-stop and the scratch for both sound and picture.
- `audio.py` cuts and matches the records, renders play-along notes with the
  player's own synth, places the read, ducks the music under it and masters to
  −14 LUFS under −1 dBTP.
- `overlay.py` writes the title stamps, rolls, labels, end card and captions
  for each format; `picture.py` assembles the frames and encodes.

## Changing it

Counts are read from the live catalog each render: `{bands}`, `{albums}`,
`{tracks}`, `{visual_groups}`, `{themes}` and `{tracks_hundreds}` in a line or
on the end card are filled in on the day. To change the edit, edit the
`[[segment]]`, `[[shot]]` and `[[line]]` tables; the render refuses an edit
past the 60-second cap or a read whose lines overlap. The end card's link and
community entries are placeholders until packaging is final.
