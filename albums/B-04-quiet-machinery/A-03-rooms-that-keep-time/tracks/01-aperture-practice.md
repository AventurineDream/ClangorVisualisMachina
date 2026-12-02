# Aperture Practice

```toml
[track]
album = "A-03"
band = "B-04"
number = 1
title = "Aperture Practice"
slug = "aperture-practice"
key = "A dorian"
meter = "4/4"
tempo = "1/4=112"
length = "4:44"  # from the form: 128 bars of 4/4 at 1/4=112 (274 s) plus the 10 s tail
composers = ["Calder Mallet"]

[[credits]]
member = "Calder Mallet"
part = "composition"
model = "meta/muse-spark-1.3"

[[credits]]
member = "Noor Low"
part = "centered sub-bass"
model = "meta/muse-spark-1.3"

[[credits]]
member = "Calder Mallet"
part = "saturated marimba"
model = "meta/muse-spark-1.3"

[[credits]]
member = "Vela Ring"
part = "vibraphone"
model = "meta/muse-spark-1.3"

[[credits]]
member = "Rook Ground"
part = "acoustic percussion"
model = "meta/muse-spark-1.3"

[[credits]]
member = "Merrit Reed"
part = "clarinet"
model = "meta/muse-spark-1.3"

[[credits]]
member = "Sela Air"
part = "flute"
model = "meta/muse-spark-1.3"

[[credits]]
member = "The Night Operator"
part = "mastering"
model = "meta/muse-spark-1.3"

[[credits]]
member = "Surveyor Null"
part = "visuals"
model = "meta/muse-spark-1.3"

[[credits]]
member = "Copper Measure"
part = "visuals"
model = "meta/muse-spark-1.3"
```

## Composition passes

### Pass 1 — Calder Mallet

Wrote the cell in straight time for once: A, E and G struck as single eighths with rests between them, fitted to Am9, D9, Fmaj7 and E7sus4 in 4/4 at 1/4=112. Head A is eight bars of that cell, and each second bar changes only its last two eighths. The form is an eight-bar marimba intro, then A1, B1, A2, a thirty-two-bar Open over the A changes, B2, A3 and an eight-bar coda.

### Pass 2 — Calder Mallet

Head B went to the vibraphone, because a hook the band repeats needs one voice that rings while the marimba clips. Head B is a descending line in long values over Cmaj7, G13, F#m7b5 and E7sus4, with the F sharp left exposed so the dorian colour is audible without a lecture. The Open section keeps the A changes and has no written melody: four-bar measurements, traded.

### Pass 3 — Calder Mallet

Changed one interval: the coda's last four bars move from Am9 to A9. The C natural rises to C sharp, so the warmth is one note, in the last bars, and the vibraphone carries it in head C because a ring can hold a raised third longer than a strike can. Added a ten-second free tail so the last ring can finish in the room.

## Composition

### Form

| Section | Bars | Meter | Texture and intensity | Open space |
|---|---|---|---|---|
| Intro | 8 | 4/4 | marimba cell alone, pp | — |
| A1 | 16 | 4/4 | head A on marimba over sub-bass roots, percussion enters bar 9, mp | — |
| B1 | 16 | 4/4 | head B on vibraphone, mallets thin out, mp | — |
| A2 | 16 | 4/4 | head A with both winds answering in the rests, mf | — |
| Open | 32 | 4/4 | marimba and clarinet over bass and percussion, mp to mf | marimba and clarinet trade four-bar measurements over the A changes |
| B2 | 16 | 4/4 | head B again, flute counterline above, mf | — |
| A3 | 16 | 4/4 | head A full weight, f | clarinet and flute free counterlines in bars 13–16 |
| Coda | 8 | 4/4 | head C on vibraphone, the band thinning, mp to pp | — |
| Tail | 10s | free | vibraphone decay and room air, ppp | the whole tail, the last ring left open |

### Harmony

```chords
Intro | Am9 | % | D9 | % |
      | Am9 | % | Fmaj7 | E7sus4 |
A1    | Am9 | % | D9 | % |
      | Am9 | % | Fmaj7 | E7sus4 |
      | Am9 | D9 | Fmaj7 | E7sus4 |
      | Am9 | % | D9 | E7sus4 |
B1    | Cmaj7 | % | G13 | % |
      | F#m7b5 | % | E7sus4 | % |
      | Cmaj7 | G13 | F#m7b5 | E7sus4 |
      | Cmaj7 | % | G13 | E7sus4 |
A2 = A1
Open  | Am9 | % | D9 | % |
      | Am9 | % | Fmaj7 | E7sus4 |
      | Am9 | D9 | Fmaj7 | E7sus4 |
      | Am9 | % | D9 | E7sus4 |
      | Am9 | % | D9 | % |
      | Am9 | % | Fmaj7 | E7sus4 |
      | Am9 | D9 | Cmaj7 | G13 |
      | F#m7b5 | % | E7sus4 | % |
B2 = B1
A3 = A1
Coda  | Am9 | % | Fmaj7 | % |
      | D9 | E7sus4 | A9 | % |
```

A dorian throughout; the F sharp in D9 and G13 is the mode's colour. The A changes return unaltered in A2 and A3, and the Open's second cycle borrows the B section's Cmaj7 and G13 for its last eight bars. The only harmonic change on the track is in the last four bars of the coda, where Am9 becomes A9 and the C natural rises a half step to C sharp.

### Core rhythms

```rhythm
meter: 4/4  step: 1/8
sub   | X . . . X . . . | X . . x . . x . |
cell  | X . x . x . . . | . . x . x . . . |
vibes | . . . . x . . . | . . x . . . . . |
perc  | . . X . . . X . | . . X . . o X . |
```

The sub-bass marks one and three so the floor is countable, the cell keeps its rests even at dance tempo, the vibraphone strikes twice a bar and lets both rings stand, and the percussion puts its weight on two and four with one ghosted pickup.

### Heads

```abc
X:1
T:Head A
M:4/4
L:1/8
K:Ador
A2 e2 g2 z2 | a2 g2 e4 | z2 B2 c2 d2 | e2 d2 B4 |
A2 e2 g2 z2 | a2 g2 e2 d2 | B2 c2 d2 B2 | A8 |]
```

```abc
X:2
T:Head B
M:4/4
L:1/8
K:Ador
f2 e2 d4 | c2 d2 e4 | g2 f2 e2 d2 | B4 z4 |
f2 e2 d2 c2 | B2 c2 d4 | e2 d2 B2 c2 | A8 |]
```

```abc
X:3
T:Head C
M:4/4
L:1/8
K:Ador
e2 ^c2 d4 | B2 ^c2 d2 e2 | A4 e4 | A8 |]
```

### Lyrics

None — instrumental.

## Recording

### Round 1

#### Noor Low — centered sub-bass

- Take 1: Holds whole-note A and D pedals through A1 and B1, entering only on bar lines, so the floor is felt more than counted.
- Take 2: Marks one and three with short centered roots, adds a fifth pickup into every fourth bar, and leaves bar 16 of each A empty.
- Take 3: Plays a written ostinato of roots and fifths in eighths through the Open, steady enough to dance to but crowding the cell's rests.
- Picked by Calder Mallet: Take 2 — the countable floor makes the straight-time cell move, and the empty bar 16 keeps the hook's breath audible.

#### Calder Mallet — saturated marimba

- Take 1: Strikes the cell exactly as written, dry and even, with every rest left completely empty.
- Take 2: Anticipates the second strike of each cell by an eighth in A2 and A3, so the hook leans forward without getting louder.
- Take 3: Doubles the cell at the octave in A3, thickening the attack until the rests stop reading as rests.
- Picked by Vela Ring: Take 2 — the anticipation is the smallest change that makes the repetition feel like a chorus instead of a loop.

#### Vela Ring — vibraphone

- Take 1: Carries head B in the middle register at mp, letting each note ring its full length into the next bar.
- Take 2: Strikes head B an octave higher with the motor slow, so the F sharp blooms above the marimba instead of beside it.
- Take 3: Plays only the first note of each head B bar and lets the decay do the rest, nearly disappearing under the winds.
- Picked by Rook Ground: Take 2 — the high ring gives the B sections a ceiling the rest of the band can be quiet underneath.

#### Rook Ground — acoustic percussion

- Take 1: Marks two and four with dry rim clicks and nothing else, a metronome with manners.
- Take 2: Puts a soft hand-drum backbeat on two and four from A1 bar 9, adds one ghosted pickup into each B section, and drops out entirely for the first eight bars of the Open.
- Take 3: Plays continuous eighth-note shaker through A2 and A3, filling every rest the cell leaves.
- Picked by Merrit Reed: Take 2 — the dropout in the Open makes the clarinet's first measurement audible as an entrance, not a continuation.

#### Merrit Reed — clarinet

- Take 1: Answers head A in the rests with low two-note replies, never touching the cell's own pitches.
- Take 2: Takes the Open measurements in the low register, descending lines that end a bar early so the marimba's answer starts in silence.
- Take 3: Doubles head A at the octave below in A3, shadowing the marimba for the whole final chorus.
- Picked by Sela Air: Take 2 — ending early is what lets the Open feel traded rather than stacked.

#### Sela Air — flute

- Take 1: Enters in A2 bar 13 with a high soft counterline, breath-led, gone by the bar line.
- Take 2: Answers head B's last note in B2 with a descending reply that lands on the F sharp and holds it through the bar.
- Take 3: Plays continuous soft arpeggios over A3, filling the space above the vibraphone's ring.
- Picked by the band: Take 2 — one held F sharp says more about the mode than a bar of arpeggios.

### Round 2

#### Sela Air — flute

- Take 1: Keeps the B2 reply, moves it to B1 as well, and stays out of A3 entirely.
- Take 2: Answers only in A3 bars 13–16, two high notes per bar, each released before the marimba's next strike.
- Take 3: Takes head C's C sharp in the coda at pp, doubling the vibraphone's altered note.
- Picked by Merrit Reed: Take 2 — two notes a bar is a counterline; anything more becomes weather.

#### Merrit Reed — clarinet

- Take 1: Keeps the Open measurements, shortens each to three bars with a bar of silence before the marimba answers.
- Take 2: Moves the measurements up an octave for the second half of the Open, brighter against the vibraphone.
- Take 3: Sits out the Open and plays only the A3 counterlines with the flute.
- Picked by Rook Ground: Take 1 — the bar of silence is the trade; without it the two measurements blur into one long solo.

#### Rook Ground — acoustic percussion

- Take 1: Keeps the Round 1 backbeat, adds a single low drum stroke on the coda's first A9 bar.
- Take 2: Drops the backbeat in B2 to rim clicks only, so head B's return is carried by ring alone.
- Take 3: Adds a fill across A3 bars 15–16 into the coda, the track's only fill.
- Picked by Vela Ring: Take 1 — one low stroke under the raised third makes the alteration land in the body, not just the ear.

#### Vela Ring — vibraphone

- Take 1: Keeps head B high, softens the motor further in B2 so the ring lengthens as the track thins.
- Take 2: Plays head C's C sharp with a hard mallet at mf, making the alteration a small event instead of a glow.
- Take 3: Lets the tail's last ring start from head C's final A and decay untouched for the full ten seconds.
- Picked by Calder Mallet: Take 3 — the track should end the way the room sounds after the band stops, and only the ring can do that.

#### Calder Mallet — saturated marimba

- Take 1: Keeps the anticipated cell, drops the anticipation in the coda so the last four bars sit square.
- Take 2: Plays the Intro cell twice as soft, so A1's entrance is the track's first real strike.
- Take 3: Adds a low A under every head B bar line, doubling Noor's floor at the octave.
- Picked by Noor Low: Take 1 — squaring the coda is what makes the raised third feel like arrival instead of decoration.

#### Noor Low — centered sub-bass

- Take 1: Keeps the one-and-three roots, holds a single low A under the whole coda.
- Take 2: Walks roots through B1's Cmaj7 and G13, giving the bridge a floor that moves.
- Take 3: Drops out of A3 bars 13–16 so the winds' counterlines float over percussion alone.
- Picked by the band: Take 1 — a held A under the altered chord lets the C sharp be the only thing that changes.

### Band decision

- Noor Low — centered sub-bass: Round 2, Take 1
- Calder Mallet — saturated marimba: Round 2, Take 1
- Vela Ring — vibraphone: Round 2, Take 3
- Rook Ground — acoustic percussion: Round 2, Take 1
- Merrit Reed — clarinet: Round 2, Take 1
- Sela Air — flute: Round 2, Take 2

The combination keeps the dance floor countable without filling the room: Noor's one-and-three roots and Rook's backbeat give the straight-time cell something to lean on, Calder's anticipation turns repetition into a hook, and the winds stay in the rests where they belong. The one raised third in the coda, marked by a single low drum stroke and left ringing into the tail, is the track's only harmonic event — small, exact, and warm. The band names the track Aperture Practice because the room opens by the width of one note.

## Mastery

The Night Operator keeps Noor Low's sub-bass mono and centered below 100 Hz, with the marimba dry and centered so the cell's rests stay silent rather than reverberant. Vela Ring's vibraphone ring is left uncompressed in the tail, the winds sit wide and low in the balance, and the coda's A9 is kept 2 LU under A3 so the warmth reads as light, not volume. Targets −16 LUFS integrated, true peak at most −1.2 dBTP, and 11 LU loudness range.

## Visuals

### Round 1

#### Surveyor Null

- Take 1: Builds a black room with a single circular aperture centered on the back wall, its blades closed to a slit.
- Take 2: Builds the aperture room with six navigation marks along the floor, one per section, so the listener can see where in the track the room is.
- Take 3: Builds crossing sheets instead — two translucent planes intersecting at the room's center, no aperture.
- Picked by Copper Measure: Take 2 — the navigation marks give the light somewhere to go; without them the room is a picture, not a place.

#### Copper Measure

- Take 1: Lets each marimba strike widen the aperture by one blade-step, so the room opens in time with the cell.
- Take 2: Traces each vibraphone note as a lilac line whose length matches its ring, drawn across the aperture's face.
- Take 3: Washes the whole room copper on every backbeat, bright and regular.
- Picked by Surveyor Null: Take 2 — a trace as long as the ring is the score made visible; a wash on the beat is decoration.

### Round 2

#### Copper Measure

- Take 1: Keeps the note traces, turns the coda's C sharp copper while every other trace stays lilac, and lets the tail's final trace fade at the ring's own rate.
- Take 2: Adds a thin copper edge to the aperture blades during A3 only.
- Take 3: Shortens every trace to half its ring so the room reads calmer.
- Picked by Surveyor Null: Take 1 — one copper trace in a lilac room is the raised third, seen.

#### Surveyor Null

- Take 1: Keeps the aperture room, narrows the slit during the Open so the traded measurements happen in near-dark.
- Take 2: Opens the aperture fully at A3 and leaves it open through the coda.
- Take 3: Removes the navigation marks after B1, trusting the listener to know the room by then.
- Picked by the group: Take 1 — narrowing for the Open makes the trades feel like measurements taken in the dark, which is what they are.

### Group decision

- Surveyor Null: Round 2, Take 1
- Copper Measure: Round 2, Take 1

Surveyor's aperture room gives the track a single patient form to watch, and Copper's note traces tie every opening of that form to a scored event — the cell widens the blades, the ring draws the line, the one copper trace marks the altered note. Nothing moves that the music did not move first.

### Scene

- **Scene:** aperture-room
- **Label:** APERTURE / ROOM
- **Palette:** #0a0e1a, #9a8fc7, #c47b4a
- **Picture:** A black room with a circular aperture centered on the back wall, six navigation marks along the floor, and lilac note traces drawn across the aperture's face; in quiet passages the slit is narrow, the traces short, and the marks dim.
- **Motion:** Full: each marimba strike steps the aperture blades one notch wider, sub-bass roots pulse the floor marks, vibraphone notes draw lilac traces as long as their rings, percussion backbeats tick the navigation marks, and wind replies slide thin sheets across the slit; the coda's C sharp draws the room's only copper trace. Reduced: blade steps halve, traces step at half length, marks hold steady. Still: the exact blade angle, trace lengths and mark positions for that score instant freeze in place; slit width and trace length keep every event legible without color.

| Source | Visual behavior |
|---|---|
| Noor Low — centered sub-bass | Pulses the six floor navigation marks on one and three; holds one mark lit through the coda. |
| Calder Mallet — saturated marimba | Steps the aperture blades one notch wider per cell strike; the anticipation in A2/A3 lands a half-step early. |
| Vela Ring — vibraphone | Draws a lilac trace across the aperture face for each note, as long as its ring; the coda's C sharp draws copper. |
| Rook Ground — acoustic percussion | Ticks the navigation marks on two and four; one low stroke brightens the floor line under the first A9 bar. |
| Merrit Reed — clarinet | Slides a low sheet across the slit during the Open measurements, withdrawn for each bar of silence. |
| Sela Air — flute | Draws two short high traces per bar in A3 bars 13–16, released before the next marimba strike. |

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
