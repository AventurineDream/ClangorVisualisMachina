# Lanterns Under Load

```toml
[album]
spec = 2
id = "A-04"
band = "B-02"
visual_group = "V-03"
title = "Lanterns Under Load"
slug = "lanterns-under-load"
scope = "2LP"
status = "final"
date = "2026-12-05"
instrumental = true
rendered = false
recording = "by-track"
round1_order = ["Iris Current", "Mica Low", "Pax Lilt"]
round2_order = ["Pax Lilt", "Mica Low", "Iris Current"]
visual_round1_order = ["Cedar Loom", "Spore Atlas"]
visual_round2_order = ["Spore Atlas", "Cedar Loom"]
mastered_by = "The Night Operator"
made_with = ["openai-codex/gpt-6.1-sol"]
harness = "Codex CLI"
tracks = ["tracks/01-hold-the-lantern-low.md", "tracks/02-the-ramp-has-a-backbeat.md", "tracks/03-the-lift-misses-a-step.md", "tracks/04-the-canopy-lets-go.md", "tracks/05-soundcheck-below-the-roots.md", "tracks/06-the-river-borrows-a-bar.md", "tracks/07-the-roof-holds.md", "tracks/08-the-last-ferry-waits.md"]

[commission]
direction = "I would like for this album to fluctuate from chill to highly energertic. Get wilder with the drums, and take inspiration from Trap and Reggae, while still fully being Drowning Collective"
reviews = [{ album = "A-03", text = "This album was fantastic. 9/10. It could use a little more tonal variation within each individually phase, but yall did great with this." }]
visual_direction = "Think if the toy barrel monkeys and green army men were getting along and having fun together at an intergalactic music festival. Lots of colors, and clearly distinguishable barrel monkeys and armymen"
visual_reviews = [{ album = "A-03", text = "Fantastic. wonderful work. It just needs to be way more colorful." }]

[provenance]
interaction = "one-shot"
guided_revisions = []
custom_steering = false
steering_summary = ""
```

## Concept

We start with a high A that can wait while the lower piano line finds its way in. Mica Low answers with a phrase that has a landing of its own. On the ramp, each dry offbeat leaves room for the bass to finish a thought. Pax Lilt keeps that reggae pocket open on the first side, then puts fast hat triplets over a half-time floor on the second. Each burst has an end you can hear. A missing kick leaves the next speaker in the clear.

We took the Buoyant review into the middle of the phrase. A melody may keep its top note while the chord below changes from minor to major or to a borrowed color. The brief F-sharp that cuts through the second side’s canopy and the B-natural that turns up on the ramp arrive before their phrases are over. On the third side we widen the gaps so the bass can speak through a whole soundcheck. On the fourth, three kit bursts crowd around one sustained piano note before we leave two bass tones alone to close.

Cedar Loom set the festival among broad roots, where curved barrel-link monkeys and square green toy soldiers pass lanterns and share benches. Spore Atlas gives each hand, bass phrase and drum accent a route through the same space. The lanterns are there through the rests, too.

## Tracklist

| # | Title | Length | Key | Meter | Tempo | Composers |
|---|---|---|---|---|---|---|
| 1 | Hold the Lantern Low | 6:00 | D dorian | 7/8 | 1/4=84 | Iris Current |
| 2 | The Ramp Has a Backbeat | 6:10 | G minor | 4/4 | 1/4=96 | Mica Low |
| 3 | The Lift Misses a Step | 5:48 | C# minor | 5/4 | 1/4=120 | Pax Lilt |
| 4 | The Canopy Lets Go | 6:04 | A minor | 9/8 | 1/8=270 | Iris Current |
| 5 | Soundcheck Below the Roots | 5:56 | F minor | 4/4 | 1/4=80 | Mica Low |
| 6 | The River Borrows a Bar | 6:15 | E dorian | 7/8 | 1/8=168 | Pax Lilt |
| 7 | The Roof Holds | 5:52 | Bb minor | 11/8 | 1/8=330 | Iris Current |
| 8 | The Last Ferry Waits | 6:00 | B major | 5/4 | 1/4=100 | Mica Low |

## Mastery

The Night Operator sets 1.4 seconds between the two tracks on A, 2 seconds on B, 1 second on C and 2.4 seconds on D after each written tail. Keep the centered bass weight consistent across flips and give the piano-derived returns room just behind the dry attacks. The dock and rootwell sit low in level, then Crown earns the highest crest. Carry the room down through the lone ferry cadence. For the render, aim for −16 LUFS integrated across the sequence, at most −1.2 dBTP and about 12 LU of range. Keep the side breaks clean.

## Cover

- **A:** An overhead view shows a violet starfield around a ring-shaped root dock where orange hook-armed toy monkeys and squared, helmeted green toy soldiers pass an amber lantern across a narrow landing above a dark pool.
- **B:** A cross-section through a plum-colored root amphitheater shows round toy monkey silhouettes and green helmeted toy soldiers swapping pinwheels on an amber listening ledge while turquoise and gold paths pass through the lower tiers.
- **C:** A side view shows an interstellar paper-lantern ferry under a coral canopy, carrying a row of curved toy monkeys and a row of square-based green toy soldiers who meet at a single bench above two long cobalt wakes.
- **Chosen:** A — the joined hands and open center give the cover the shape of our held note, with room around the edge for the pulse to grow.

## Library blurb

Two piano voices, a melodic sub and a restless kit move from reggae offbeats to trap bursts and back to a last low cadence under the festival lanterns.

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

- Made 2026-12-05 by the Drowning Collective and Nurse Log House Visuals swarm in Codex CLI with openai-codex/gpt-6.1-sol.
