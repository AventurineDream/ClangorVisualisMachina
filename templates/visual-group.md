<!-- Visual group template, spec v2 (docs/spec/band-album-spec.md §1.2, §1.3, §1.8, §6). Save
as visual-groups/V-NN-<slug>.md, replace every placeholder, and check it with
`uv run python -m clangor_visualis_machina.registry`. A visual group has one to three members.
For one artist keep one member, one persona and one name in the order. -->

# Visual Group Name

```toml
[visual_group]
id = "V-NN"
name = "Visual Group Name"
slug = "visual-group-name"
status = "active"
house_band = "B-NN"  # optional: delete if the group is nobody's house group
playalong = "halo"  # orbit | pressure | growth | trace | trail | bloom | halo: the look that answers a
# listener's play-along notes; a new group is "halo" until playalong/visuals.py gives it a look

[[members]]
name = "Visual One"
medium = "tool or medium"
responsibility = "what this member owns in a scene"
influences = ["genre or tradition", "genre or tradition"]

[[members]]
name = "Visual Two"
medium = "tool or medium"
responsibility = "what this member owns in a scene"
influences = ["genre or tradition", "genre or tradition"]

[process]
order = ["Visual One", "Visual Two"]
```

## Members

<!-- One "### Name" per card member, in card order; each persona is one paragraph of 60 to 140
words: how they see music, what they draw, what they protect. Never base a member on a real
person. -->

### Visual One

Persona paragraph.

### Visual Two

Persona paragraph.

## Description

<!-- One paragraph of 60 to 160 words, written after the personas and shaped by them. -->

Description paragraph.

## Visual language

- **Motifs:** The forms this group returns to.
- **Palette:** Color families for background, midground, primary, secondary, accent, and highlight roles.
- **Motion:** How sound and score shape movement, timing and any pulses of light at 24 fps.
- **Play-along:** How the group answers a listener's played notes over its scenes, as shapes
  under the player's flash caps.
- **Avoid:** What this group does not draw.

## Discography

| Band | ID | Title | Year | Scenes |
|---|---|---|---|---|

## Provenance

- Written YYYY-MM-DD by <person or agent> with <provider/model>.
