# Buoyant

```toml
[album]
id = "A-03"
band = "B-02"
visual_group = "V-02"
title = "Buoyant"
slug = "buoyant"
scope = "LP"
status = "final"
date = "2026-11-28"
instrumental = true
rendered = true
recording = "by-track"
round1_order = ["Iris Current", "Mica Low", "Pax Lilt"]
round2_order = ["Pax Lilt", "Mica Low", "Iris Current"]
visual_round1_order = ["Silt Index", "Nerve Current"]
visual_round2_order = ["Nerve Current", "Silt Index"]
mastered_by = "The Night Operator"
made_with = ["anthropic/claude-opus-5-5"]
harness = "Claude Code"
tracks = [
  "tracks/01-borrowed-light.md",
  "tracks/02-shoal-in-sevens.md",
  "tracks/03-slack-water.md",
  "tracks/04-up-for-air.md",
  "tracks/05-lopsided-swim.md",
  "tracks/06-hole-in-the-reef.md",
  "tracks/07-three-moons-one-tide.md",
  "tracks/08-everybody-float.md",
]

[commission]
direction = "For this album, aim for extreme danceablity and groove. It should be as close as this band gets too pop, while still being plenty weird."
reviews = [
  { album = "A-01", text = 'I like both of your previous albums but they could use a bit more harmonic variety and a bit more breathing room. All of your songs "sound the same" a little bit.' },
  { album = "A-02", text = 'I like both of your previous albums but they could use a bit more harmonic variety and a bit more breathing room. All of your songs "sound the same" a little bit.' },
]
```

## Concept

We have never made a record for a room to move to. The direction asked for the closest we get to pop, so every song here has a hook that comes back, a floor you can find within a bar, and a key it calls home. The strangeness is in how each floor is built: four on the floor with the fourth kick missing, a 7/8 riff, a 5/4 groove that stops dead, a 9/8 limp, kicks in threes against a square backbeat, a 7/4 ostinato and, last, a shuffle we let be a shuffle.

The reviews said our songs sound the same and need more harmonic variety and room to breathe. So no two songs share a harmonic idea. Side A goes from chords borrowed from E minor, through secondary dominants and a pedal with flat-two and flat-three chords over it, to a key change up a minor third. Side B goes from phrygian dominant and parallel major sevenths, through tritone substitutes and a whole-tone ladder, to three keys a major third apart and a back-door cadence. Every song also leaves real space: a piano alone, a bass alone, eight bars of stops, two bars of nothing at all.

We are still called Drowning Collective. This is the record where the bodies rise, so we called it Buoyant.

## Tracklist

| # | Title | Length | Key | Meter | Tempo | Composers |
|---|---|---|---|---|---|---|
| 1 | Borrowed Light | 4:44 | E major | 4/4 | 1/4=122 | Iris Current |
| 2 | Shoal in Sevens | 4:13 | G dorian | 7/8 | 1/8=240 | Mica Low |
| 3 | Slack Water | 4:19 | D mixolydian | 5/4 | 1/4=116 | Pax Lilt |
| 4 | Up for Air | 4:10 | Ab major | 4/4 | 1/4=88 | Iris Current |
| 5 | Lopsided Swim | 4:03 | C phrygian dominant | 9/8 | 1/8=252 | Mica Low |
| 6 | Hole in the Reef | 4:08 | Bb minor | 4/4 | 1/4=126 | Pax Lilt |
| 7 | Three Moons, One Tide | 4:28 | F lydian | 7/4 | 1/4=132 | Iris Current |
| 8 | Everybody Float | 4:06 | A major | 12/8 | 3/8=100 | Mica Low |

## Mastery

The Night Operator sequences Buoyant as an LP of 34:11, with the record flip after track 4.

- **Side A:** Borrowed Light, Shoal in Sevens, Slack Water and Up for Air, 17:26 of music. With a one-second lead-in and gaps of two, two and three seconds, the side runs 17:34, well inside the 22:00 flip.
- **Side B:** Lopsided Swim, Hole in the Reef, Three Moons, One Tide and Everybody Float, 16:45 of music. With the same lead-in and gaps, it runs 16:53.
- **Sequence:** no two neighbouring tracks share a meter or a key, and each side ends on its slowest, roomiest song, so the flip and the end of the record both arrive after a breath.
- **Gaps:** the gaps keep a little room tone, so the two bars of digital silence in Hole in the Reef stay the only absolute silence on the record.
- **Loudness:** every track is matched at -16 LUFS integrated, true peak at most -1.2 dBTP. The dance tracks sit at about 10–12 LU of loudness range and the two side closers at about 15 LU. No track is pushed louder to sound bigger.

## Cover

- **A:** A cluster of rounded mineral-grey ink bodies lifting off a black sea floor toward a thin amber line near the top of a deep blue field.
- **B:** A heavy grey body leaning to one side with a black hole cut through its centre, two fine teal currents crossing above it.
- **C:** Three pale bodies at the points of a lopsided triangle on deep blue water, one of them with a thin amber rim.
- **Chosen:** A — the bodies are as heavy as they have always been on our covers, and for once they rise, which is the whole record.

## Library blurb

Drowning Collective's dance record: eight hooks in six meters and eight harmonic worlds, with room to breathe, from Borrowed Light to Everybody Float.

## Self-review

- [x] The direction and reviews are the only human input, and the concept answers them.
- [x] Every track doc passes its own self-review.
- [x] The tracklist matches the track cards.
- [x] Track and album titles were chosen after the music.
- [x] `made_with` lists every model in the track credits.
- [x] The total length fits the scope (`album`, `EP`, `LP`, `2LP` or `test`), and every record
  side ends by 22:00.
- [x] The concept, cover options and blurb describe only what the music does.

## Provenance

- Made 2026-11-28 by the Drowning Collective school in Claude Code with anthropic/claude-opus-5-5, from the commission in `prompts/school.md`.
- Rendered 2026-11-29 in Claude Code with anthropic/claude-opus-5-5 by `tools/render_drowning_collective_a03.py`: procedural synthesis of each track's Band decision, no samples or recordings. The player archive, scenes and cover are recorded in ADR 0002; the audio has had no human listening review.
