# The River Borrows a Bar

```toml
[track]
album = "A-04"
band = "B-02"
number = 6
title = "The River Borrows a Bar"
slug = "the-river-borrows-a-bar"
key = "E dorian"
meter = "7/8"
tempo = "1/8=168"
length = "6:15"
composers = ["Pax Lilt"]
side = "C"

[[credits]]
member = "Pax Lilt"
part = "composition"
model = "openai-codex/gpt-6.1-sol"

[[credits]]
member = "Iris Current"
part = "acoustic piano"
model = "openai-codex/gpt-6.1-sol"

[[credits]]
member = "Mica Low"
part = "pitched electronic bass"
model = "openai-codex/gpt-6.1-sol"

[[credits]]
member = "Pax Lilt"
part = "drum kit"
model = "openai-codex/gpt-6.1-sol"

[[credits]]
member = "The Night Operator"
part = "mastering"
model = "openai-codex/gpt-6.1-sol"

[[credits]]
member = "Cedar Loom"
part = "visuals"
model = "openai-codex/gpt-6.1-sol"

[[credits]]
member = "Spore Atlas"
part = "visuals"
model = "openai-codex/gpt-6.1-sol"
```

## Composition passes

### Pass 1 — Pax Lilt

Wrote seven eighth notes with a missing rim answer and a second grouping across the same bar. Opened Raceway long enough for the re-accent to gather a little speed before the floor opens up.

### Pass 2 — Pax Lilt

Put the same six-note contour over a Dorian lift and an Aeolian turn. Carried that turn inside Link and Return, then gave the last cadence fifteen free seconds to come to rest.

## Composition

### Form

| Section | Bars | Meter | Texture and intensity | Open space |
|---|---|---|---|---|
| Dry Track | 12 | 7/8 | porous rim-led pulse, p | — |
| Link | 24 | 7/8 | long gates and short answers, mp | — |
| Shoal | 24 | 7/8 | suspended midrange, mp to mf | piano improvisation in bars 9–16 |
| Raceway | 24 | 7/8 | 3+2+2 grouping with abrupt breaks, f | kit feature in bars 9–16 |
| Breakwater | 24 | 7/8 | quiet gaps into a quick crest, p to f | bass feature in bars 9–16 |
| Return | 24 | 7/8 | low-register head against a shifted accent, mf to p | — |
| Mouth | 12 | 7/8 | wider gaps at every cadence, pp | — |
| Drift | 15s | free | spaced decay, pp | free exchange throughout |

### Harmony

```chords
Dry Track | N.C. | % | % | % | Em9 | % | A13 | % |
| Cmaj7 | % | B7sus4 | % |
Link | Em9 | % | A13 | % | Cmaj7 | % | B7sus4 | B7b9 |
| Em9 | Dmaj7 | A13 | % | Am9 | Cmaj7 | Fmaj7 | B7b9 |
| Em9 | % | Gmaj7 | % | Cmaj7 | A7sus4 | B7sus4 | % |
Shoal | Gmaj9 | % | Bm7 | % | Cmaj7 | % | D6 | % |
| Gmaj9 | D/F# | Em9 | % | Am9 | % | Fmaj7 | B7sus4 |
| Em9 | % | A13 | % | Cmaj7 | F#dim7 | B7sus4 | B7b9 |
Raceway | Em9 | % | A13 | % | Bm7 | % | Em9 | % |
| Em9 | % | Cmaj7 | % | Am9 | % | B7sus4 | N.C. |
| Em9 | % | A13 | Dbmaj7 | Cmaj7 | % | B7sus4 | B7b9 |
Breakwater | Em9 | % | Em6 | % | Am9 | % | Cmaj7 | % |
| Em9 | % | A13 | % | Gmaj7 | % | Cmaj7 | B7b9 |
| Em9 | Gmaj7 | Dmaj7 | A13 | Fmaj7 | % | B7sus4 | B7b9 |
Return | Em9 | % | A13 | % | Cmaj7 | % | B7sus4 | B7b9 |
| Em9 | Dmaj7 | A13 | % | Am9 | Cmaj7 | Fmaj7 | B7b9 |
| Em9 | % | Gmaj7 | % | Am9 | A13 | Em6 | % |
Mouth | Em6 | % | Cmaj7 | % | Em9 | % | Am9 | % |
| Em6 | % | Em9 | % |
```

Link lets E remain present as A13 opens the Dorian sixth. C major and A minor bring the Aeolian C-natural in before the phrase closes. Raceway compresses the move from A13 to Cmaj7 through a single chromatic upper neighbor, Dbmaj7. In the last four bars of Return, C-natural gives way to C-sharp while the E center holds.

### Core rhythms

```rhythm
meter: 7/8 (2+2+3)  step: 1/16
kick | X . . . . . x . . . . . . . |
rim  | . . . . X . . o . . . . . . |
hat  | . . x . . . x . . . x . . . |
```

```rhythm
meter: 7/8 (3+2+2)  step: 1/16
kick | X . . . . x . . . . X . . . |
rim  | . . . . . o X . . . . . . . |
hat  | . . x . x . . . x . . . . . |
```

### Heads

```abc
X:1
T:Link piano head
M:7/8
L:1/8
V:RH
V:LH
K:Edor
V:RH
B2 e3 f2 | e2 d B3 z | A2 c3 e2 | d2 B A3 z |
B2 e3 f2 | e2 d B2 z2 | =c2 e2 d2 z | B2 A F2 ^D2 |]
V:LH
E,3 B,2 z2 | G,2 A,2 B,3 | A,3 E2 z2 | z2 C2 E3 |
=C,3 G,2 z2 | A,2 E2 G2 z | B,2 F2 E3 | F2 ^D2 B, z2 |]
```

```abc
X:2
T:Link bass head
M:7/8
L:1/8
K:Edor
E,,3 z2 B,,2 | D,2 E,2 G, z2 | A,,2 E,2 ^C2 z | B,2 G, A,3 z |
=C,3 G,,2 z2 | E,2 G,2 A,2 z | B,2 F,2 E,2 z | ^D,2 B,, E,3 z |]
```

### Lyrics

None — instrumental.

## Recording

### Round 1

#### Iris Current — acoustic piano

- Take 1: Start Link two octaves above the rim and cut the upper notes off early at mezzo-piano. In Shoal, let the left hand trade bars with short high answers and use the final open bar for a rest.
- Take 2: Keep the right-hand gates full and thread the left hand under each held upper note. In Shoal, keep the improvised line at speaking volume, letting the left hand sustain across the first re-accent.
- Take 3: Let the hands answer close together in the middle register, using light pedal to separate the chords. Take Shoal's open space as three lower phrases at piano, then pause into Raceway.
- Picked by Mica Low: Take 2 — a held upper note lets the left hand carry the seam when the grouping switches.

#### Mica Low — pitched electronic bass

- Take 1: Play short notes low and clean through Link and make the cadence a detached upper fifth. In Breakwater, leave a full beat before each of four clipped answers.
- Take 2: Slide up to the last upper note in Link's second bar and keep the cadence dry and low. In Breakwater, let a mezzo-forte octave rise stop one eighth early, then sound the last low note clear by itself.
- Take 3: Tie the lower pedal through Link's bar lines at piano and lower the whole Return phrase by an octave. In Breakwater, improvise around a sustained E until a rising fourth leads back to the head.
- Picked by Pax Lilt: Take 2 — the cut between the rise and the low answer gives the rim one clean place to speak.

#### Pax Lilt — drum kit

- Take 1: Keep hats shut and brush the snare at piano through the head. Fill the Raceway space with a gentle buzz roll, then go back to the shut-hat edge.
- Take 2: Open on dry displaced rim notes with long holes and play the head at mezzo-piano. In Raceway's feature put a brief rim flurry across the new grouping and leave the next half bar empty.
- Take 3: Start with a low tom at every second phrase, then ramp three toms from soft to loud in the feature. Cut each ramp with a tight closed hat and return to a single tom at Mouth.
- Picked by the band: Take 2 — the empty spaces at the start make the first held piano note feel like an entrance.

### Round 2

#### Pax Lilt — drum kit

- Take 1: Put the kick a sixteenth ahead of each Raceway re-accent against the chosen climbing bass. Let two soft floor-tom strokes mark the open bars, then double the kicks as Breakwater climbs.
- Take 2: Retain the dry rim, add a very quiet ghost before the new accent and leave a full eighth of room before the pickup. In the feature strike a short rising tom double, play one hi-hat triplet, then cut two consecutive hits. Breakwater returns to the rim at piano, then opens the hats once at the crest.
- Take 3: Keep the selected opening and run quiet hat triplets under the middle half of the track. Use the open Raceway to move the triplet to louder snare and cymbal pairs, leaving the kick out until Return.
- Picked by Mica Low: Take 2 — the ghost ends early enough for the rest to carry the approaching bass note.

#### Mica Low — pitched electronic bass

- Take 1: Retain the selected short rest and let a high octave answer cross the kit's hole in Breakwater. Delay the dry cadence one eighth and leave the round-one piano notes sustained beneath a brighter, tighter edge.
- Take 2: Keep the rising slide, blunt the rest with short gritty notes and play the answer close to the piano's middle register. In Breakwater, build two clipped questions at forte while holding low E clean.
- Take 3: Drop beneath the selected rim cells into a soft rounded register. In Breakwater, skip the first open phrase and play a falling turnaround over the last two, ending two bars early.
- Picked by Iris Current: Take 1 — the upper bass skips past the held piano in a clear register of its own.

#### Iris Current — acoustic piano

- Take 1: Keep the selected long upper gates and let the left hand bring the Link contour back low on Return, one eighth before the upper reply expects it. Use the open Shoal bars for a quiet rising line, then step out of the way at the Breakwater crest.
- Take 2: Cut the selected opening gates into firm legato pairs, with the left hand moving downward whenever the right moves up. Keep the symmetry through the improvised phrase, then lift both lines at Return.
- Take 3: Let the left hand take the brighter upper subject and send the right-hand answer an octave down at the last cadence. Leave the first half of Shoal's opening empty and put the second half close to the keys at piano.
- Picked by the band: Take 1 — the low return gets a little ahead of the upper voice and makes the re-accent feel physical.

### Band decision

- Iris Current — acoustic piano: Round 2, Take 1
- Mica Low — pitched electronic bass: Round 2, Take 1
- Pax Lilt — drum kit: Round 2, Take 2

The rim leaves one clean gap before the pickup. Mica Low's upper answer travels across that gap while Iris Current holds the upper piano line and brings the first contour back below it. All three parts register the return at different moments.

## Mastery

The Night Operator preserves the snare onset and keeps the piano gate tails quiet and wide. Keep the bass fundamental centered and tuck its upper edge under the brief Raceway roll. Let Drift fall to room level. Aim near −16 LUFS integrated with a ceiling of −1.2 dBTP on render.

## Visuals

### Round 1

#### Cedar Loom

- Take 1: Carry a raft beneath two bent roots with a low ceiling and set its clearance from the lowest scored bass notes.
- Take 2: Build two banks around a wide horizontal river channel, under riveted festival boards and orange-to-violet root terraces.
- Take 3: Build an overhead map with small crosshatched banks, putting the raft on the outside bend when the meter's grouping changes.
- Picked by Spore Atlas: Take 2 — the long channel gives the wake room for a whole phrase.

#### Spore Atlas

- Take 1: Move the ferry a few cells on each scored piano attack and let the distance follow the played register.
- Take 2: Set a dash just off the main current for each written offbeat, drawing a small fork where the rim answer is omitted.
- Take 3: Let each bass gate set the distance between two wake marks, with a held final note leaving a long gap between wakes.
- Picked by the group: Take 3 — the wake passes in phrases and can move below the raft without affecting the silhouettes.

### Round 2

#### Spore Atlas

- Take 1: Keep the chosen bass wakes under the lower line of the raft and draw each piano hand as its own pitch lane above the current. Set the kit's small river dashes apart when the rim leaves a hole.
- Take 2: Keep the wakes within the chosen channel but set them all the same distance apart, using each scored bass onset for one new mark.
- Take 3: Let the outer banks shift one phase step together at each phrase boundary, while the raft and the chosen bass wake stay near the center.
- Picked by Cedar Loom: Take 1 — the two hand tracks remain distinct and the rooted banks stay put.

#### Cedar Loom

- Take 1: Hang a low canopy over the chosen channel and mask the end of each ferry trail behind the root shadows.
- Take 2: Raise that canopy to clear the channel and set two open rows on the raft, one with hook-handed toy monkeys and the other with helmeted green toy soldiers holding paper lanterns.
- Take 3: Keep the raft as a fixed viewing deck with seats at the ends, leaving the chosen wake to move through narrow openings in the decking.
- Picked by the group: Take 2 — the two outlines stay clear and the wake remains low enough to read.

### Group decision

- Cedar Loom: Round 2, Take 2
- Spore Atlas: Round 2, Take 1

The side view separates the toy silhouettes and preserves both banks as the river marks move. When the last low bass wake passes, the dock lamps, canopy and two rows still compose the screen.

### Scene

- **Scene:** seven-step-river
- **Label:** SEVEN / STEP RIVER
- **Palette:** background=#111329, midground=#673b87, primary=#ff8a44, secondary=#78cf77, accent=#4bdced, highlight=#ffdb79
- **Layers:** canopy roots, far bank lights, ferry figures, piano lanes, current marks
- **Groups:** Iris Current / high pitch lanes, Iris Current / low pitch lanes, Mica Low / bass wakes, Pax Lilt / rim dashes
- **Axis:** horizontal
- **Picture:** A paper-lantern ferry crosses a violet root corridor with open space beneath the canopy. Low bases, square helmets and squared shoulders identify green toy soldiers, while curled tails and hook arms identify the orange barrel-link toy monkeys. The two rows trade lanterns at the central bench. Double outlines mark the raft, solid silhouettes distinguish the passengers, and dot hatching marks the banks even in grayscale. The river stays composed without new marks during Drift.
- **Motion:** Full: evaluate horizontal paths from score position, note index, pitch and gate duration, then carry the chosen frame into Drift with a fixed quiet taper. Reduced: shorten all paths, updating only at phrase boundaries. Still: hold the current score-time frame on demand, with both banks and passenger rows intact. The fixed palette and score-time evaluation give the same moment the same geometry.

| Source | Visual behavior |
|---|---|
| Iris Current — acoustic piano | Put the right and left hands in separate horizontal pitch lanes. Each gate supplies the length of its own trace. |
| Mica Low — pitched electronic bass | Set the space between wake curves by bass gate length and the curve band by pitch. |
| Pax Lilt — drum kit | Place a short broken dash at scored rim onsets, and leave drawn space between dashes at written rests. |

## Self-review

- [x] Composition holds only form, harmony, core rhythms, heads and lyrics.
- [x] Each composer logged two or three passes.
- [x] Every bar adds up in the form, chords, rhythms and heads, and the length matches the form.
- [x] Every recording slot has three audibly different takes per round, picked by another member.
- [x] The band decision names one take per slot, and the title came after it.
- [x] Mastery was done by the album's mastering member.
- [x] The visual group ran both rounds; the scene moves geometry and reads reduced, still and
  without color.
- [x] Every member who worked on the track is credited with a model.
- [x] Instrumental and original: no lyrics, quoted melodies or samples.
