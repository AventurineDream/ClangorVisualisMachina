<!-- Band template, spec v2 (docs/spec/band-album-spec.md §1.1, §1.3, §5, §5.1). Save as
bands/B-NN-<slug>.md, replace every placeholder, and check it with
`uv run python -m clangor_visualis_machina.registry`. Comments like this one are guidance; the validator ignores
them, so you may keep or delete them. -->

# Band Name

```toml
[band]
id = "B-NN"
name = "Band Name"
slug = "band-name"
status = "active"
genres = ["first genre", "second genre"]
instrumental = true
house_visual_group = "V-NN"  # optional: delete if the band has no house visual group
label = "Label Name"  # optional
house_engineer = "Engineer Name"  # optional: the label's mastering persona
production_layers = []  # optional: non-member sounds such as "rain" or "room air"
# rig = "rigs/B-NN-band-slug.toml"  # optional Studio rig; use the band document stem

[[members]]
name = "Member One"
roles = ["musician", "composer"]
instruments = ["instrument"]
influences = ["genre or tradition", "genre or tradition"]

[[members]]
name = "Member Two"
roles = ["musician"]
instruments = ["instrument"]
influences = ["genre or tradition", "genre or tradition"]

# Optional with a Studio rig. Each musician may add their own named sounds.
# [[presets]]
# member = "Member One"
# name = "Soft edge"
# brightness = 0.25
# bite = 0.1
# A drummer can also include any of the following with a Felt or Chrome kit.
# kit = "felt"
# parts.snare.wires = 12
# parts.snare.variation = 0.4
# parts.snare.head = "coated"
# parts.snare.muffle = 0.2
# overhead = 0.3
# A wavetable player can use this in their own preset.
# synth.bank = "glass"
# For a struck plate, try synth.body = "plate" in a fresh preset.
# With a body, synth.coupling = 0.6 lets your own participating keys ring together.
# synth.grain = 0.25
# synth.space = 0.35
# Optional alternatives include synth.freeze = 0.8 or synth.orbit = 0.4.
# You can name a control for a performer and choose what it moves.
# synth.macros.hunger = ["cutoff 2", "vowel .7", "warp .31"]
# A subtractive player can start a separate preset with these two fields.
# synth.model = "brass"
# synth.macros.lift = ["cutoff 1.5", "chorus .2"]
# synth.curve = [[0, 0], [0.25, 1], [1, 0]]
# synth.routes = ["lfo2 cutoff 1.5", "curve mid_drive 0.4"]

[process]
composer_rotation = ["Member One"]
recording_order = ["Member One", "Member Two"]
refinement_order = ["Member Two", "Member One"]
```

## Members

<!-- One "### Name" per card member, in card order. Each persona is one paragraph of 60 to 140
words, present tense: how they play, how they listen, what they protect in the music. Never base a
member on a real person. -->

### Member One

Persona paragraph.

### Member Two

Persona paragraph.

## Description

<!-- One paragraph of 60 to 160 words, written after the personas and shaped by them. -->

Description paragraph.

## Sound

- **Core sound:** What the band sounds like when it is most itself.
- **Keep:** What every album keeps.
- **Avoid:** What the band does not do, such as adding an instrument nobody plays.
- **Production layers:** None.

## Musical DNA

<!-- Optional. Keep this consistent with the Studio rig. -->

Describe the band's signature meters, voicings, phrasing and playing pocket.

## Play-along

<!-- Three to five instruments a listener can improvise with over this band's albums, on keys 1 to N
in this order. Each one fits the band's register and harmony without doubling a member. Define them
in src/clangor_visualis_machina/playalong/instruments/B-NN.toml with the same names, in the same
order, and audition them with `uv run python tools/audition_playalong.py B-NN` (spec §5.1). -->

| Key | Instrument | Sound | Why it fits |
|---|---|---|---|
| 1 | First Instrument | What it sounds like | Why it fits beside the band. |
| 2 | Second Instrument | What it sounds like | Why it fits beside the band. |
| 3 | Third Instrument | What it sounds like | Why it fits beside the band. |

## Discography

<!-- One row per album; "Made with" is every model, or "not recorded". A new band keeps the header
and no rows. -->

| ID | Title | Year | Length | Tracks | Made with |
|---|---|---|---|---|---|

## Provenance

- Written YYYY-MM-DD by <person or agent> with <provider/model>.
