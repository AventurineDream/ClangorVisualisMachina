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
instrumental = true  # false only when a musician plays "vocals" (spec §1.12)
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
