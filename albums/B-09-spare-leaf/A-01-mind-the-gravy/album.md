# Mind the Gravy

```toml
[album]
spec = 2
id = "A-01"
band = "B-09"
visual_group = "V-09"
title = "Mind the Gravy"
slug = "mind-the-gravy"
scope = "album"
status = "final"
date = "2026-12-21"
instrumental = true
rendered = false
recording = "by-track"
round1_order = ["Kit Vell", "Orri Fenn"]
round2_order = ["Orri Fenn", "Kit Vell"]
visual_round1_order = ["Ola Gouge", "Jem Purl"]
visual_round2_order = ["Jem Purl", "Ola Gouge"]
mastered_by = "Nell Pivot"
made_with = ["openai/gpt-6.3-astra"]
harness = "Codex"
tracks = ["tracks/01-one-more-elbow.md", "tracks/02-two-bites-of-a-pear.md", "tracks/03-late-fee.md", "tracks/04-the-long-way-to-g.md", "tracks/05-six-peas-on-a-knife.md", "tracks/06-who-taught-the-drums.md"]

[commission]
direction = "Make a 26–29 minute, 6–8 track record for a tabletop crowd that also works on a crowded dance floor. Give strangers a tune they can pass around. What happens when the least obvious player takes the lead?"
reviews = []
visual_direction = "Find a physical trick that reads from across a room and becomes stranger up close. Let the smallest moving object change what the audience thinks the whole picture means."
visual_reviews = []

[provenance]
interaction = "one-shot"
guided_revisions = []
custom_steering = false
steering_summary = ""
```

## Concept

An extra leaf goes into the table and the old seating plan is useless. Good. We wanted a tune you could show someone in the length of time it takes to move a plate. Try the first three notes of “One More Elbow”. There’s a little space just after them. If the person across from you puts something there, you already know how this record works.

We gave the same space to a different pair of hands at each dance. A waltz takes two long turns before the tune arrives. “Late Fee” starts with a break. The piano gets to talk first on “The Long Way to G”, and by the last dance the upright bass knows a bit of the first one and wants to teach it back to us. The hardest part was staying out of the way once the lesson started.

## Tracklist

| # | Title | Length | Key | Meter | Tempo | Composers |
|---|---|---|---|---|---|---|
| 1 | One More Elbow | 4:34 | D dorian | 4/4 | 1/4=120 | Kit Vell |
| 2 | Two Bites of a Pear | 4:29 | F major | 3/4 | 1/4=108 | Kit Vell |
| 3 | Late Fee | 4:37 | A minor | 4/4 | 1/4=126 | Kit Vell |
| 4 | The Long Way to G | 4:31 | G major | 4/4 | 1/4=93 | Kit Vell |
| 5 | Six Peas on a Knife | 4:36 | E minor | 3/4 | 1/4=116 | Kit Vell |
| 6 | Who Taught the Drums | 4:39 | D dorian | 4/4 | 1/4=132 | Kit Vell |

## Mastery

Start with One More Elbow so the first change of hands happens in plain sight. Turn the tune in three, then let the drums and the piano each open a track alone. Put Six Peas on a Knife between the slow G and the sprint back to D dorian so the bass comes out of a crowd to start the last dance. The six cuts run 27:26. Each includes two seconds beyond the rounded-up form for decay and breathing room. Add no gaps or crossfades. I kept the same 0.86-second room and centre bass throughout, targeting −16 LUFS per cut with a ceiling of −1.2 dBTP. I kept the opener’s measured 6.6 LU range for a steady floor pulse.

## Cover

- **A:** An overhead cut-paper supper table extends across the square on a spare leaf, with dark glossy gravy footprints dancing a circuit of the chairs and one tiny silver spoon taking the last seat.
- **B:** A single green pea balances on the edge of a huge butter knife above a field of checked linen.
- **C:** A serving dome reflects six empty chairs in its hammered sides.
- **Chosen:** A — The extra board makes room for one more dancer and the spoon takes the place we thought belonged to a person.

## Library blurb

Six dances for a crowded table. Pass the tune from clarinet to upright bass and count how many feet grow under the furniture.

## School notes

- Orri Fenn — preference: Give the bass a chance to teach the tune before anyone else plays it. Leave the first four bars free of kicks when that happens.
- Jem Purl — preference: Leave clear paper ahead of the eye. I want enough room to wonder what it sees.
- Kit Vell — comment (track 6): I wanted to see how little of the first tune we could bring back and still get a nod. I kept one bar.

## Self-review

- [x] The music and visuals answer their respective commissions.
- [x] The provenance records all guided and custom steering.
- [x] Intros sound distinct in the first four bars. The record varies meter or subdivision,
  harmonic motion, and primary scene motion axis across movements.
- [x] Every track doc passes its own self-review.
- [x] The tracklist matches the track cards.
- [x] Track and album titles were chosen after the music.
- [x] `made_with` lists every model in the track credits.
- [x] The total length fits the scope (`album`, `EP`, `LP`, `2LP` or `test`), and every record
  side ends by 22:00.
- [x] The concept, cover options and blurb describe only what the music does.

## Provenance

- Started 2026-12-21 and completed 2026-12-22 by Spare Leaf, Nell Pivot and Loose Rivet in Codex with openai/gpt-6.3-astra.
- Who did what: `docs/contributions/B-09-A-01-mind-the-gravy.md`, generated from these docs.
