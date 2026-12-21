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
key = "F dorian"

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

`key` copies the track doc's key, such as `"D dorian"` or `"Bb major"`, into the
native score. Play-along's key lock reads it to decide which notes a listener's
keys may play; a movement without one has its key estimated from the score.

Hand percussion is unpitched, so its MIDI number picks a stroke: `washboard`
taps on 69, scrapes on 73 (short) and 74 (long) and rings its cup bell on 56;
`cajon` plays a bass tone on 36, a fingertip on 37 and a wired slap on 38;
`brush-snare` taps on 38, accents on 40, clicks the rim on 37 and sweeps on 39
for the note's whole gate.

The command writes an MP3 and a native visualizer score JSON per movement, plus
`audio-qa.json`. It publishes the output directory after every movement passes
the audit. The default directory is `rendered/` inside the album. Use
`--output` to render into another new directory. Repeat renders of the same
input with the same dependency and FFmpeg versions produce identical files.

## Band rigs

Use `cvm render path/to/album --rig bands/rigs/B-02-drowning-collective.toml`.
With a rig, use the exact member name in each score event and omit
`instrument`, `pan`, `room_send`, and `microtiming`. The rig supplies those
values and maps score velocity to the member's dynamic range. An event can
also use a named production layer such as `Piano memory`. List only the
overrides allowed by that voice's `controls` array.

A band can reference its rig from its Markdown card with
`rig = "rigs/B-NN-band-slug.toml"`. The registry checks the rig version, band
ID, roster, expression bounds, and production layers. The room seed fixes
the impulse response independently of the track seed. Change a band's room
or a member's instrument and core settings in the rig alongside the band
doc.

## Sung parts

A band that sings (spec §1.12) gives its singer `instrument = "vocals"`. Each sung note carries one
syllable as `lyric`, written in the voicebank's phonemes: onset consonants, one vowel, coda consonants,
space-separated. English voicebanks use lowercase ARPAbet (`docs/voice/recording-checklist.md` has the
key), so "street" is `s t r iy t`.

```toml
[[notes]]
member = "Wren"
instrument = "vocals"
voicebank = "VB-01"
formant = 2
lyric = "l aa"
time = 1.0
duration = 0.55
midi = 64
vibrato_depth = 0.3
```

Notes less than 0.08 seconds apart are sung joined: the vowel flows into the next consonant. A longer
gap ends the note with a release into silence. Pitch, glide, vibrato, velocity, pan and room send behave
as they do for other sustained instruments. `formant` (−6 to 6 semitones) changes the apparent size of
the voice without changing its pitch. In a rig, `voicebank` and `formant` belong to the singer's preset
and are locked:

```toml
[[members]]
name = "Wren"
instrument = "vocals"
voicebank = "VB-01"
formant = 2
controls = ["vibrato_depth", "vibrato_rate", "glide_from", "glide_seconds"]
velocity = [0.45, 0.9]
```

`cvm render` finds voicebanks under `$CVM_VOICEBANKS`, or
`~/.local/share/clangor-visualis-machina/voicebanks`, or the folder given with `--voicebanks`. A render
with sung parts prints and records each voicebank's SHA-256 in `audio-qa.json`. A missing voicebank,
or a lyric whose sample has no label, stops the render with the voicebank and alias named.

`cvm voice ds performance/01.toml --member Wren -o wren.ds` exports a singer's part in DiffSinger's
`.ds` format, for a neural voice trained later (decision 0008).

## Preview rendered movements

Set `scene` in the performance score to the scene key understood by the album
painter. Preview the stage against the rendered audio before bundling it, then
audit every movement against the visual group's style, as the album submission
gate does:

```sh
uv run python -m clangor_visualis_machina.viz.preview <family> 1 --rendered <album-dir>/rendered --live
uv run python -m clangor_visualis_machina.viz.preview <family> all --rendered <album-dir>/rendered --audit --style visual-groups/styles/<V-NN>.toml
```

A new visual group adds its own `visual-groups/styles/<V-NN>.toml`; any ID the
registry accepts loads, and `resin` and `bloom` stay reserved for V-05 and V-06.
