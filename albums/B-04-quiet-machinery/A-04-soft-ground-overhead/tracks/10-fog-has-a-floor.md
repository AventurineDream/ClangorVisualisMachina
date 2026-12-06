# Fog Has a Floor

```toml
[track]
album = "A-04"
band = "B-04"
number = 10
title = "Fog Has a Floor"
slug = "fog-has-a-floor"
key = "A phrygian"
meter = "5/4"
tempo = "1/4=96"
length = "3:58"  # from the form: 76 bars of 5/4 at 1/4=96 (237.5 s)
composers = ["Noor Low"]
side = "D"

[[credits]]
member = "Noor Low"
part = "composition"
model = "anthropic/claude-opus-5-5"

[[credits]]
member = "Noor Low"
part = "centered sub-bass"
model = "anthropic/claude-opus-5-5"

[[credits]]
member = "Calder Mallet"
part = "saturated marimba"
model = "anthropic/claude-opus-5-5"

[[credits]]
member = "Vela Ring"
part = "vibraphone"
model = "anthropic/claude-opus-5-5"

[[credits]]
member = "Rook Ground"
part = "acoustic percussion"
model = "anthropic/claude-opus-5-5"

[[credits]]
member = "Merrit Reed"
part = "clarinet"
model = "anthropic/claude-opus-5-5"

[[credits]]
member = "Sela Air"
part = "flute"
model = "anthropic/claude-opus-5-5"

[[credits]]
member = "The Night Operator"
part = "mastering"
model = "anthropic/claude-opus-5-5"

[[credits]]
member = "June Orbit"
part = "visuals"
model = "anthropic/claude-opus-5-5"

[[credits]]
member = "Lena Memory"
part = "visuals"
model = "anthropic/claude-opus-5-5"
```

## Composition passes

### Pass 1 — Noor Low

Wrote a second ostinato for the album, this time in A phrygian, where the band's half-step rub is already in the scale: Bb sits a half step above the tonic, so the floor itself carries the dissonance. The ostinato is two bars of 5/4 grouped two and three at 1/4=96, and its first bar ends on Bb.

### Pass 2 — Noor Low

Wrote head A for flute, twelve bars that hover above the ostinato over Am11 and Bbmaj7#11, and head B for marimba in Ab lydian, a half step down, so the B section sinks through the floor before E7alt lifts the band back to A. A key a half step below is one the album has not used as a move yet.

### Pass 3 — Noor Low

Gave myself the Solo, sixteen bars of sub-bass with only percussion, the one time this album lets the floor speak. The chart under it moves slowly, two bars per chord, so every note has room. The Coda ends on four bars of Am11 with the ostinato alone.

## Composition

### Form

| Section | Bars | Meter | Texture and intensity | Open space |
|---|---|---|---|---|
| Intro | 8 | 5/4 | sub-bass ostinato, then percussion, p | — |
| A1 | 12 | 5/4 | head A on flute, mallets comp, mp | — |
| A2 | 12 | 5/4 | head A on flute, clarinet below, mf | — |
| B | 8 | 5/4 | head B on marimba in Ab lydian, mf | — |
| Solo | 16 | 5/4 | sub-bass and percussion only, mf | sub-bass solo over the slow changes |
| A3 | 12 | 5/4 | head A full band, f | — |
| Coda | 8 | 5/4 | thinning to the ostinato alone, mp to pp | — |

### Harmony

```chords
Intro | Am11 | Bbmaj7#11 | Am11 | Bbmaj7#11 |
      | Am11 | Bbmaj7#11 | Am11 | E7alt |
A1    | Am11 | Bbmaj7#11 | Am11 | Bbmaj7#11 |
      | Gm9 | Fmaj9 | Em7b5 | Bbmaj7#11 |
      | Am11 | Dm9 | Bbmaj7#11 | E7alt |
A2 = A1
B     | Abmaj7#11 | Bb13 | Abmaj7#11 | Bb13 |
      | Fm11 | Gm7 C7#9 | Dbmaj9 | E7alt |
Solo  | Am11 | % | Bbmaj7#11 | % |
      | Am11 | % | Bbmaj7#11 | % |
      | Gm9 | % | Fmaj9 | % |
      | Em7b5 | % | Bbmaj7#11 | E7alt |
A3 = A1
Coda  | Am11 | Bbmaj7#11 | Am11 | Bbmaj7#11 |
      | Am11 | % | % | % |
```

A phrygian, the Bb a half step above the tonic built into the scale and into Bbmaj7#11. The B section drops a half step to Ab lydian; E7alt, the phrygian's borrowed dominant, brings it back.

### Core rhythms

```rhythm
meter: 5/4 (2+3)  step: 1/8
low drum  | X . . x X . . . . . |
snare     | . . . . . . X . . o |
hand drum | x o . o x o x o . o |
sub       | X . . . X . . . x . |
cell      | . . x . . x . . . x |
```

```abc
X:1
T:Ostinato
M:5/4
L:1/8
K:A phrygian
A,,3 z E,,2 A,,2 B,,2 | A,,4 z2 G,,2 E,,2 |]
```

The bar is two short beats and three long ones. The snare falls in the middle of the three-group, beat four, and the hand drum ghosts lean the eighths slightly behind. The ostinato's Bb lands at the end of the first bar, every time.

### Heads

```abc
X:2
T:Head A
M:5/4
L:1/8
K:A phrygian
e3 d c2 A4 | d3 e f2 a4 | e3 g a2 e4 | f3 e d2 B4 |
d3 B A2 G4 | c3 e g2 a4 | g3 f e2 d4 | f6 z4 |
e3 d c2 A4 | a3 g f2 e4 | d3 e f2 b4 | ^g3 f d2 e4 |]
```

```abc
X:3
T:Head B
M:5/4
L:1/8
K:Ab lydian
c2 z e2 z d2 z c | d2 z f2 z g2 z f | c2 z e2 z g2 z a | f4 z2 d4 |
A2 z c2 z e2 z B | B2 z d2 z =e2 z _e | f2 z A2 z c2 z _d | ^G2 z D2 z F2 z =E |]
```

### Lyrics

None — instrumental.

## Recording

### Round 1

#### Noor Low — centered sub-bass

- Take 1: The ostinato as written, the Bb played as loud as the A.
- Take 2: The ostinato with the Bb played softer and longer, leaning into the next bar's A.
- Take 3: The ostinato an octave up with a slide into every A.
- Picked by Calder Mallet: Take 2 — a soft, long Bb sounds like the floor giving a little before it holds.

#### Calder Mallet — saturated marimba

- Take 1: Head B with every rest dead silent, hard mallets.
- Take 2: Head B with a muffled ghost stroke in each rest.
- Take 3: Head B rolled on the long notes.
- Picked by Vela Ring: Take 1 — dead silent rests make head B the driest moment on side D.

#### Vela Ring — vibraphone

- Take 1: Comps A1 with long chords on beat one.
- Take 2: Comps A1 with two-note shapes on beat four only, sliding down a half step every other bar.
- Take 3: Doubles the flute in A1 an octave down, every note struck and left ringing.
- Picked by Rook Ground: Take 2 — the sliding shapes on beat four sit on the backbeat and sink with the B section's key.

#### Rook Ground — acoustic percussion

- Take 1: The written groove, plain, the same pattern from Intro to Coda.
- Take 2: In the Solo, plays a pattern grouped in threes across the 5/4, so the bass solo floats over an accent that moves through every beat.
- Take 3: In the Solo, plays nothing but the hand drum.
- Picked by Merrit Reed: Take 2 — threes moving across five under the bass solo give the floor something to push against.

#### Merrit Reed — clarinet

- Take 1: A2 counterline in long low notes.
- Take 2: A2 counterline that moves only when the flute holds.
- Take 3: A2 counterline doubling the ostinato's top notes.
- Picked by Sela Air: Take 2 — moving only when the flute holds keeps both lines clear.

#### Sela Air — flute

- Take 1: Head A breathy and soft, each phrase starting a little late.
- Take 2: Head A with the long notes bent down a quarter tone at their ends.
- Take 3: Head A an octave lower, in the flute's dark bottom register.
- Picked by Merrit Reed: Take 2 — the bends make the flute sink like fog settling.

### Round 2

#### Sela Air — flute

- Take 1: Keeps the bends and in A3 holds a high Bb over the last Am11.
- Take 2: Plays A3 without bends, every note held level to its end.
- Take 3: Plays A3 with flutter-tongue on the long notes.
- Picked by Merrit Reed: Take 1 — a high Bb over A minor is the floor's rub moved to the ceiling.

#### Merrit Reed — clarinet

- Take 1: Keeps the moving counterline and in the Coda plays the ostinato's Bb once, low, then stops.
- Take 2: Plays the counterline an octave higher.
- Take 3: Drops out of A3, leaving the flute alone above the band.
- Picked by Rook Ground: Take 1 — one low Bb in the Coda echoes the floor before it goes quiet.

#### Rook Ground — acoustic percussion

- Take 1: Keeps the threes in the Solo and drops the low drum in the Coda.
- Take 2: Plays the Coda with brushes on the snare.
- Take 3: Plays the threes in A3 as well.
- Picked by Vela Ring: Take 1 — losing the low drum in the Coda leaves the ostinato alone at the end.

#### Vela Ring — vibraphone

- Take 1: Keeps the sliding shapes and in the B section plays them up a half step instead.
- Take 2: Plays long held chords in A3 instead of the sliding shapes.
- Take 3: Rests through the B section, leaving the marimba's head bare.
- Picked by Calder Mallet: Take 1 — sliding up while the key drops down makes the B section pull two ways.

#### Calder Mallet — saturated marimba

- Take 1: Keeps the dead silent rests and plays the cell, A, C and E, once in each Solo bar on beat five.
- Take 2: Plays head B an octave lower.
- Take 3: Keeps the dead silent rests in head B and sits out the Solo completely.
- Picked by Noor Low: Take 3 — the Solo belongs to the bass and percussion, and the marimba's silence gives the floor the whole room.

#### Noor Low — centered sub-bass

- Take 1: Keeps the soft Bb and plays the Solo in long notes, three or four per four bars, each sliding into the next.
- Take 2: Plays the Solo in fast runs.
- Take 3: Keeps the soft Bb and plays the Solo as the ostinato with one note changed each pass.
- Picked by the band: Take 3 — changing one note of the ostinato each pass is how this band develops a cell, and it keeps the floor recognizable while it speaks.

### Band decision

- Noor Low — centered sub-bass: Round 2, Take 3
- Calder Mallet — saturated marimba: Round 2, Take 3
- Vela Ring — vibraphone: Round 2, Take 1
- Rook Ground — acoustic percussion: Round 2, Take 1
- Merrit Reed — clarinet: Round 2, Take 1
- Sela Air — flute: Round 2, Take 1

The floor is the subject: Noor's ostinato with its soft Bb, then the Solo where Noor changes one note of it each pass while Rook's threes move across the five underneath and the marimba stays silent. Sela's bent notes sink like fog, Merrit moves only when the flute holds, and Vela's shapes climb while the B section drops a half step. At the end Sela's high Bb and Merrit's low one frame the ostinato alone. The band names the track Fog Has a Floor because however much the upper voices drift, the ostinato is always under them.

## Mastery

The Night Operator keeps the ostinato mono and centered and lets it come forward in the Solo without raising the overall level, by lowering the room air instead. The flute's bends are kept wide and soft, the marimba dry and slightly left. Targets −16 LUFS integrated, true peak at most −1.2 dBTP, 12 LU loudness range.

## Visuals

### Round 1

#### June Orbit

- Take 1: A yellow slime mold spreads across a floor drawn in deep perspective, its veins reaching toward the horizon.
- Take 2: A slime mold in a circle that pulses.
- Take 3: A slime mold climbing a wall.
- Picked by Lena Memory: Take 1 — a floor in perspective is the title, and the veins can reach a long way.

#### Lena Memory

- Take 1: Beads of protoplasm stream along the veins, back and forth, on each ostinato bar.
- Take 2: Where the mold retreats it leaves a faint blue trail on the floor.
- Take 3: A haze of spores drifts over the floor.
- Picked by June Orbit: Take 2 — the retreat trails are the mold's memory of where it has been, which is what slime molds actually leave.

### Round 2

#### Lena Memory

- Take 1: Keeps the retreat trails and in the Solo draws a new branch each time the ostinato changes a note.
- Take 2: Makes the trails brighter and wider each time the mold retreats.
- Take 3: Adds spore haze in the B section.
- Picked by June Orbit: Take 1 — a new branch per changed note makes the bass solo's development visible.

#### June Orbit

- Take 1: Keeps the spreading veins, and in A3 the mold surges forward and engulfs a field of pink bacteria colonies in three lunges.
- Take 2: The mold pulls back to the centre in the Coda.
- Take 3: The mold spreads faster in A2.
- Picked by the group: Take 1 — three lunges that swallow the colonies make the loudest section a feast.

### Group decision

- June Orbit: Round 2, Take 1
- Lena Memory: Round 2, Take 1

June's slime mold spreads across a floor that runs to the horizon, and its surge in A3 is a living blob eating living globs, as the direction asks. Lena's retreat trails remember every path the mold has given up, and the new branches in the Solo grow one for each note Noor changes.

### Scene

- **Scene:** slime-mold-floor
- **Label:** SLIME MOLD / FLOOR
- **Palette:** background=#03071e, midground=#370617, primary=#ffba08, secondary=#00b4d8, accent=#f72585, highlight=#b5e48c
- **Layers:** perspective floor, retreat trails, plasmodium veins, bacteria colonies
- **Groups:** Noor Low / plasmodium veins, Calder Mallet / food colonies, Vela Ring / pulse rings, Rook Ground / streaming beads, Merrit Reed / retreat trails, Sela Air / spore haze
- **Axis:** depth
- **Picture:** A yellow slime mold spreads across a dark red floor drawn in deep perspective, its veins reaching toward the horizon past pink bacteria colonies; in quiet passages the veins hold still and the trails are faint.
- **Motion:** Full: veins reach deeper toward the horizon each ostinato bar, branch once per changed note in the Solo, and in A3 the mold surges forward in three lunges and swallows the colonies. Reduced: the reach advances every two bars and the surge is one slow advance. Still: each score instant holds its exact vein shape, trails and colonies; line and position read without color.

| Source | Visual behavior |
|---|---|
| Noor Low — centered sub-bass | Extends the plasmodium veins toward the horizon each bar; each changed note branches them. |
| Calder Mallet — saturated marimba | Places food colonies on the floor for each head B note. |
| Vela Ring — vibraphone | Sends pulse rings along the veins for each sliding shape. |
| Rook Ground — acoustic percussion | Streams beads along the veins on each hit; the threes in the Solo run them across the beat. |
| Merrit Reed — clarinet | Draws the retreat trails where veins withdraw, one per counterline move. |
| Sela Air — flute | Lowers a spore haze toward the floor with each bent note. |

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
