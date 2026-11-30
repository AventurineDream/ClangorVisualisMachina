# Ring Duration

```toml
[track]
album = "A-03"
band = "B-04"
number = 3
title = "Ring Duration"
slug = "ring-duration"
key = "Eb major"
meter = "6/8"
tempo = "3/8=60"
length = "4:40"  # from the form: 128 bars of 6/8 at 3/8=60 (256 s) plus the 12 s intro and the 12 s tail
composers = ["Vela Ring"]

[[credits]]
member = "Vela Ring"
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

### Pass 1 — Vela Ring

Wrote the cell for the vibraphone: Eb, Bb and D struck as quarter notes in 6/8 at 3/8=60, each left to ring into the next. Head A is eight bars of that cell fitted to Ebmaj7, Fm7, Gm7 and Abmaj7. The form is a free intro for vibraphone alone, then A1, B1, A2, a sixteen-bar Open, B2, A3 and an eight-bar coda.

### Pass 2 — Vela Ring

Head B went to the flute in dotted half notes, because a sway needs one voice that breathes at the bar's own length while the vibraphone rings underneath it. The Open keeps the A changes and trades four-bar phrases between vibraphone and flute, each phrase ending inside the other's decay.

### Pass 3 — Vela Ring

Changed one interval: the coda's last four bars move from Ebmaj7 to Ebmaj7#11. The Ab rises to A natural, so the track's last light is one note, in the last bars, and the flute carries it in head C because a breath can brighten a note without striking it. Added a twelve-second free tail so the last ring can finish in the room.

## Composition

### Form

| Section | Bars | Meter | Texture and intensity | Open space |
|---|---|---|---|---|
| Intro | 12s | free | vibraphone and room air, ppp | the whole intro: vibraphone alone in free time |
| A1 | 24 | 6/8 | head A on vibraphone over sub-bass roots, pp to mp | — |
| B1 | 16 | 6/8 | head B on flute, mallets thin out, mp | — |
| A2 | 24 | 6/8 | head A with marimba cell fragments in the rings, mf | — |
| Open | 16 | 6/8 | vibraphone and flute over bass and percussion, mp | vibraphone and flute trade four-bar phrases over the A changes |
| B2 | 16 | 6/8 | head B again, clarinet counterline below, mf | — |
| A3 | 24 | 6/8 | head A full weight, f | clarinet free counterlines in bars 21–24 |
| Coda | 8 | 6/8 | head C on flute, the band thinning, mp to pp | — |
| Tail | 12s | free | vibraphone decay and room air, ppp | the whole tail, the last ring left open |

### Harmony

```chords
A1    | Ebmaj7 | % | Fm7 | % |
      | Gm7 | % | Abmaj7 | % |
      | Ebmaj7 | Fm7 | Gm7 | Abmaj7 |
      | Ebmaj7 | % | Fm7 | % |
      | Gm7 | % | Abmaj7 | % |
      | Ebmaj7 | Fm7 | Gm7 | Abmaj7 |
B1    | Cm9 | % | F13 | % |
      | Bbmaj7 | % | Gm7 | % |
      | Cm9 | F13 | Bbmaj7 | Gm7 |
      | Cm9 | % | F13 | % |
A2 = A1
Open  | Ebmaj7 | % | Fm7 | % |
      | Gm7 | % | Abmaj7 | % |
      | Ebmaj7 | Fm7 | Cm9 | F13 |
      | Bbmaj7 | % | Gm7 | % |
B2 = B1
A3 = A1
Coda  | Ebmaj7 | % | Abmaj7 | % |
      | Fm7 | Gm7 | Ebmaj7#11 | % |
```

Eb major throughout; the intro sits on an Eb pedal and the tail on Ebmaj7#11. The A changes return unaltered in A2 and A3, and the Open's last eight bars borrow the B section's Cm9 and F13. The only harmonic change on the track is in the last four bars of the coda, where Ebmaj7 becomes Ebmaj7#11 and the Ab rises a half step to A natural.

### Core rhythms

```rhythm
meter: 6/8  step: 1/8
sub   | X . . . . . | X . . x . . |
vibes | x . . x . . | . . x . . . |
perc  | . . o . . o | . . o . x . |
cell  | . x . . x . | . . . x . . |
```

The sub-bass marks the first dotted quarter and lets the second sway, the vibraphone strikes twice a bar and lets both rings stand, the percussion ghosts the offbeats, and the marimba fragments land inside the vibraphone's decay rather than on its attacks.

### Heads

```abc
X:1
T:Head A
M:6/8
L:1/8
K:Eb
E2 B2 d2 | c2 B2 G2 | A2 B2 c2 | B6 |
E2 B2 d2 | f2 d2 B2 | c2 B2 A2 | E6 |]
```

```abc
X:2
T:Head B
M:6/8
L:1/8
K:Eb
G3 B3 | c3 d3 | f3 d3 | B6 |
G3 B3 | A3 B3 | c3 B3 | E6 |]
```

```abc
X:3
T:Head C
M:6/8
L:1/8
K:Eb
B3 d3 | f3 d3 | ^A3 B3 | c6 |
B3 d3 | f3 e3 | ^A3 B3 | E6 |]
```

### Lyrics

None — instrumental.

## Recording

### Round 1

#### Noor Low — centered sub-bass

- Take 1: Holds Eb and Ab pedals across whole A sections, entering only on bar lines.
- Take 2: Marks the first dotted quarter of every bar with a short root, adds a fifth on the second every fourth bar, and rests through the Open's flute phrases.
- Take 3: Plays the cell's rhythm below the vibraphone through A3, doubling the head's shape in the floor.
- Picked by Calder Mallet: Take 2 — the sway needs one marked beat a bar, not two, and the rests keep the rings audible.

#### Calder Mallet — saturated marimba

- Take 1: Strikes single cell fragments inside the vibraphone's rings in A2, dry and even.
- Take 2: Anticipates the last fragment of each A2 bar by an eighth, so the next ring feels pulled forward.
- Take 3: Plays the full cell under head A in A3 at pitch with the vibraphone.
- Picked by Vela Ring: Take 2 — fragments inside a ring are the track's second voice; a doubled head is only a louder first one.

#### Vela Ring — vibraphone

- Take 1: Carries head A in the middle register at mp, motor slow, every note rung full length.
- Take 2: Strikes head A an octave higher in A3 with the motor slower still, so the final chorus blooms instead of pressing.
- Take 3: Plays only the first note of each head A bar in A1 and lets the decay carry the rest.
- Picked by Rook Ground: Take 2 — the high slow bloom is what the sway is for.

#### Rook Ground — acoustic percussion

- Take 1: Ghosts the offbeats with brushes and nothing else.
- Take 2: Adds a soft hand-drum stroke on the second dotted quarter from A2, and drops out entirely for the Open's first eight bars.
- Take 3: Plays continuous eighth-note patterns through A3, evening out the sway.
- Picked by Merrit Reed: Take 2 — the dropout lets the first traded phrase hang in the ring it was played into.

#### Merrit Reed — clarinet

- Take 1: Answers head B in B2 with low two-note replies in the flute's breaths.
- Take 2: Takes the A3 bars 21–24 counterlines in the low register, descending, ending a bar early.
- Take 3: Doubles head B at the octave below in B1.
- Picked by Sela Air: Take 2 — ending early keeps the final chorus a conversation, not a stack.

#### Sela Air — flute

- Take 1: Carries head B as written, breath-led, each dotted half released before the bar line.
- Take 2: Trades the Open phrases ending inside the vibraphone's decay, so each answer starts in a ring.
- Take 3: Plays continuous soft arpeggios over A3.
- Picked by the band: Take 2 — phrases that end inside a decay are the track's whole argument about time.

### Round 2

#### Sela Air — flute

- Take 1: Keeps the Open trades, moves the decay-endings to B2 as well.
- Take 2: Plays head C's A natural with a breath swell, so the brightening arrives gradually.
- Take 3: Sits out A3 entirely, saving the flute for the coda.
- Picked by Merrit Reed: Take 2 — a swelled altered note is light changing, not a light switching on.

#### Merrit Reed — clarinet

- Take 1: Keeps the A3 counterlines, shortens the last to two bars.
- Take 2: Answers head C's first phrase in the coda, low, then stops.
- Take 3: Takes the B1 replies up an octave.
- Picked by Rook Ground: Take 1 — two bars is a reply; four is a second coda.

#### Rook Ground — acoustic percussion

- Take 1: Keeps the Round 1 pattern, adds one low stroke under the coda's first Ebmaj7#11 bar.
- Take 2: Drops to brush ghosts only in B2.
- Take 3: Fills across A3 bars 23–24 into the coda.
- Picked by Vela Ring: Take 1 — one low stroke under the raised fourth grounds the light without announcing it.

#### Vela Ring — vibraphone

- Take 1: Keeps the high slow bloom, lets the tail's last ring start from head C's final Eb.
- Take 2: Strikes the coda's A natural with a hard mallet at mf.
- Take 3: Softens A1 to pp so the Intro's free ring and A1's first strike are the same gesture.
- Picked by Calder Mallet: Take 1 — the track should end at the speed of a ring, not a bar line.

#### Calder Mallet — saturated marimba

- Take 1: Keeps the anticipated fragments, squares them in the coda.
- Take 2: Plays the Intro's last ring with the vibraphone, one fragment early.
- Take 3: Adds low Eb strikes under every B bar line.
- Picked by Noor Low: Take 1 — squaring the coda lets the A natural arrive unadorned.

#### Noor Low — centered sub-bass

- Take 1: Keeps the first-beat roots, holds a single low Eb under the coda.
- Take 2: Walks through B1's Cm9 and F13.
- Take 3: Drops out of A3 bars 21–24 under the clarinet's counterlines.
- Picked by the band: Take 1 — a held Eb under the altered chord leaves the A natural as the only change.

### Band decision

- Noor Low — centered sub-bass: Round 2, Take 1
- Calder Mallet — saturated marimba: Round 2, Take 1
- Vela Ring — vibraphone: Round 2, Take 1
- Rook Ground — acoustic percussion: Round 2, Take 1
- Merrit Reed — clarinet: Round 2, Take 1
- Sela Air — flute: Round 2, Take 2

The combination keeps the sway slow and the rings long: Noor marks one beat a bar, Rook ghosts the offbeats, Calder's fragments land inside the decay, and Sela's phrases end inside the vibraphone's ring so the Open never quite empties. The coda's single A natural, swelled by the flute and grounded by one low drum stroke, raises the track's light by exactly one note. The band names the track Ring Duration because every choice on it is about how long a note is allowed to last.

## Mastery

The Night Operator keeps Noor Low's sub-bass mono and centered below 100 Hz and leaves the vibraphone's rings uncompressed, including the full twelve-second tail. The flute sits high and soft, the clarinet low and close, the marimba fragments dry at the edges of the rings, and the coda's Ebmaj7#11 is kept 2 LU under A3. Targets −16 LUFS integrated, true peak at most −1.2 dBTP, and 12 LU loudness range.

## Visuals

### Round 1

#### Surveyor Null

- Take 1: Builds a room-scale bell hanging in a black room, still, lit only at its rim.
- Take 2: Builds the bell with six navigation marks along the floor beneath it, one per section.
- Take 3: Builds a shallow bowl instead of a bell, wide and low.
- Picked by Copper Measure: Take 2 — the marks give the swing somewhere to be measured against.

#### Copper Measure

- Take 1: Swings the bell by one degree per vibraphone strike, so its motion accumulates like the rings.
- Take 2: Traces each vibraphone note as a lilac arc whose length matches its ring, drawn across the bell's face.
- Take 3: Washes the bell copper on every second dotted quarter.
- Picked by Surveyor Null: Take 2 — an arc as long as the ring is the note, seen at the speed it decays.

### Round 2

#### Copper Measure

- Take 1: Keeps the arcs, turns the coda's A natural arc copper, and lets the tail's last arc fade at the ring's rate.
- Take 2: Doubles the arc length in A3.
- Take 3: Shortens every arc to half its ring.
- Picked by Surveyor Null: Take 1 — one copper arc on a lilac bell is the raised fourth, seen.

#### Surveyor Null

- Take 1: Keeps the bell, stills it completely during the Open's first eight bars so the trades happen against a motionless form.
- Take 2: Swings the bell freely through A3.
- Take 3: Removes the navigation marks after B1.
- Picked by the group: Take 1 — a still bell under traded phrases makes the listener hear the rings instead of watching them.

### Group decision

- Surveyor Null: Round 2, Take 1
- Copper Measure: Round 2, Take 1

Surveyor's bell gives the sway a single patient form, and Copper's arcs tie its motion to the rings themselves — every arc is a note at the length it actually lasted. The still Open and the single copper arc keep the track's two quietest events visible: a trade ending in decay, and one note raised.

### Scene

- **Scene:** bell-room
- **Label:** BELL / ROOM
- **Palette:** #0a0e1a, #9a8fc7, #2e4a6b
- **Picture:** A room-scale bell hangs in a black room above six floor navigation marks, lilac arcs drawn across its face; in quiet passages the bell is still, the arcs short, and the marks dim.
- **Motion:** Full: each vibraphone strike swings the bell one degree and draws a lilac arc as long as the ring, sub-bass roots pulse the floor marks, marimba fragments tick the bell's rim inside the decay, percussion ghosts flicker the marks' edges, and flute phrases slide a thin sheet behind the bell; the coda's A natural draws the room's only copper arc. Reduced: swing halves, arcs step at half length, marks hold steady. Still: the exact bell angle, arc lengths and mark positions for that score instant freeze in place; angle and arc length keep every event legible without color.

| Source | Visual behavior |
|---|---|
| Noor Low — centered sub-bass | Pulses the six floor marks on the first dotted quarter; holds one mark lit through the coda. |
| Calder Mallet — saturated marimba | Ticks the bell's rim once per fragment, inside the vibraphone's decay. |
| Vela Ring — vibraphone | Swings the bell one degree per strike and draws a lilac arc across its face, as long as the ring. |
| Rook Ground — acoustic percussion | Flickers the marks' edges on ghosted offbeats; one low stroke brightens the floor line under the first Ebmaj7#11 bar. |
| Merrit Reed — clarinet | Slides a low sheet behind the bell during the A3 counterlines, withdrawn a bar early. |
| Sela Air — flute | Draws each phrase as a thin sheet behind the bell, ending inside the current arc; the coda's A natural draws copper. |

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
