# Studio performance scores

Run `cvm render path/to/album` with FFmpeg and its libmp3lame encoder on PATH. Studio
reads one TOML file per movement from the album's `performance/` directory in
filename order. Name tracks with a zero-padded number such as `01.toml`.

```toml
title = "Example movement"
duration = 8.0
tempo = 104
beats_per_bar = 4
seed = 231
room_seconds = 0.45

[[notes]]
member = "Iris"
instrument = "piano"
voice = "right"
time = 0.25
duration = 3.5
midi = 65
velocity = 0.68
pan = 0.15
pedal = true

[[notes]]
member = "Mica"
instrument = "sub-bass"
time = 1.0
duration = 6.5
midi = 41
bite = 0.2
bite_to = 0.6
glide_from = 39
glide_seconds = 0.2
```

Times are in seconds, and MIDI pitch can be fractional. Write each phrase as the
chosen performance, with distinct openings and the intended articulation,
voicing, rests, and dynamics. Pan ranges from −1 (left) to 1 (right), room send,
velocity, brightness, pressure and bite from 0 to 1. Use General MIDI pitches for
drum hits. For sustained instruments, vibrato rate is in hertz, depth in
semitones, and delay in seconds. Microtiming is a signed offset of up to 0.25 s.
Articulations include staccato, tenuto, ghost, muted, harmonic, and slide.

The command writes an MP3 and a native visualizer score JSON per movement, plus
`audio-qa.json`. It publishes the output directory after every movement passes
the audit. The default directory is `rendered/` inside the album. Use
`--output` to render into another new directory. Repeat renders of the same
input with the same dependency and FFmpeg versions produce identical files.
