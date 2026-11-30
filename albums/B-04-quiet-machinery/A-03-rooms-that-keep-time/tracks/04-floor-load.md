# Floor Load

```toml
[track]
album = "A-03"
band = "B-04"
number = 4
title = "Floor Load"
slug = "floor-load"
key = "C dorian"
meter = "4/4"
tempo = "1/4=100"
length = "4:37"  # from the form: 112 bars of 4/4 at 1/4=100 (269 s) plus the 8 s tail
composers = ["Noor Low"]

[[credits]]
member = "Noor Low"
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

### Pass 1 — Noor Low

Wrote the track from the floor up: a written sub-bass ostinato in C dorian at 1/4=100, roots and fifths in eighths, sparse enough to stand on. The cell — C, G and Bb as single eighths with rests — sits on top of it on the marimba, fitted to Cm9, F13, Ebmaj7 and G7sus4. The form is an eight-bar bass intro, then A1, B1, A2, a sixteen-bar Open, B2, A3 and an eight-bar coda.

### Pass 2 — Noor Low

Head B went to the clarinet, because the bridge needs a voice that can darken without getting louder. The Open keeps the A changes and gives the floor to the percussion: bass and drums trade two-bar weights while the mallets mark the trades from above.

### Pass 3 — Noor Low

Changed one interval: the bridge borrows Abmaj7, so the dorian A natural falls to Ab for sixteen bars at a time and the track's light drops by one note, twice. The coda restores the A natural without comment — the alteration is withdrawn, not resolved. Added an eight-second free tail so the vibraphone's last ring can finish in the room.

## Composition

### Form

| Section | Bars | Meter | Texture and intensity | Open space |
|---|---|---|---|---|
| Intro | 8 | 4/4 | sub-bass ostinato alone, pp | — |
| A1 | 16 | 4/4 | head A on marimba over the ostinato, mp | — |
| B1 | 16 | 4/4 | head B on clarinet, mallets thin out, mp | — |
| A2 | 16 | 4/4 | head A with vibraphone answers in the rests, mf | — |
| Open | 16 | 4/4 | bass and percussion over the A changes, mp to mf | bass and percussion trade two-bar weights; mallets mark the trades |
| B2 | 16 | 4/4 | head B again, flute counterline above, mf | — |
| A3 | 16 | 4/4 | head A full weight, f | flute free counterlines in bars 13–16 |
| Coda | 8 | 4/4 | head C on vibraphone, the band thinning, mp to pp | — |
| Tail | 8s | free | vibraphone decay and room air, ppp | the whole tail, the last ring left open |

### Harmony

```chords
Intro | Cm9 | % | F13 | % |
      | Cm9 | % | Ebmaj7 | G7sus4 |
A1    | Cm9 | % | F13 | % |
      | Cm9 | % | Ebmaj7 | G7sus4 |
      | Cm9 | F13 | Ebmaj7 | G7sus4 |
      | Cm9 | % | F13 | G7sus4 |
B1    | Abmaj7 | % | Bb13 | % |
      | Cm9 | % | G7sus4 | % |
      | Abmaj7 | Bb13 | Cm9 | G7sus4 |
      | Abmaj7 | % | Bb13 | % |
A2 = A1
Open  | Cm9 | % | F13 | % |
      | Cm9 | % | Ebmaj7 | G7sus4 |
      | Cm9 | F13 | Abmaj7 | Bb13 |
      | Cm9 | % | G7sus4 | % |
B2 = B1
A3 = A1
Coda  | Cm9 | % | F13 | % |
      | Cm9 | % | Cm9 | % |
```

C dorian in the A sections; the A natural in F13 is the mode's colour. The bridge borrows Abmaj7 and Bb13 from the parallel minor, so the A natural falls to Ab for the length of each B section and is restored, unaltered, when the A changes return. The Open's last eight bars borrow the bridge's Abmaj7 once, briefly, before the floor settles back.

### Core rhythms

```rhythm
meter: 4/4  step: 1/8
sub   | X . x . X . x . | X . x . . . x . |
perc  | . . X . . . X . | . . X . . o X . |
cell  | . . . x . . x . | . x . . . . . . |
vibes | . . . . . . x . | . . x . . . . . |
```

The sub-bass ostinato is the track's floor: roots and fifths in eighths, centered, never syncopated past recognition. The percussion puts its weight on two and four, the cell lands only in the ostinato's gaps, and the vibraphone strikes twice a bar and lets both rings stand.

### Heads

```abc
X:1
T:Head A
M:4/4
L:1/8
K:Cdor
C2 G2 B2 z2 | c2 B2 G4 | z2 A2 B2 c2 | d2 c2 B4 |
C2 G2 B2 z2 | c2 B2 G2 A2 | B2 c2 d2 B2 | C8 |]
```

```abc
X:2
T:Head B
M:4/4
L:1/8
K:Cdor
E2 D2 C4 | B2 C2 D4 | _A2 B2 c2 d2 | B4 z4 |
E2 D2 C2 B2 | A2 B2 c4 | d2 c2 B2 A2 | C8 |]
```

```abc
X:3
T:Head C
M:4/4
L:1/8
K:Cdor
C2 G2 B2 z2 | c2 B2 G4 | A2 B2 c2 d2 | e2 d2 c4 |
C2 G2 B2 z2 | c2 B2 G2 A2 | B2 c2 d2 B2 | C8 |]
```

### Lyrics

None — instrumental.

## Recording

### Round 1

#### Noor Low — centered sub-bass

- Take 1: Plays the ostinato exactly as written, roots and fifths in eighths, centered and even.
- Take 2: Drops the ostinato's last eighth in every fourth bar, so the floor breathes where the cell lands.
- Take 3: Doubles the ostinato at the octave in A3, thickening the floor until the mallets sit on it rather than above it.
- Picked by Calder Mallet: Take 2 — the dropped eighth is where the cell lives; without it the floor and the hook compete.

#### Calder Mallet — saturated marimba

- Take 1: Strikes head A exactly as written, dry, every rest left empty.
- Take 2: Anticipates the cell's second strike by an eighth in A2 and A3.
- Take 3: Plays the ostinato's rhythm in unison with the bass through the Open.
- Picked by Vela Ring: Take 2 — anticipation over a steady floor is the track's only hurry, and it should stay small.

#### Vela Ring — vibraphone

- Take 1: Answers head A's last note in A2 with a single ring per bar, middle register.
- Take 2: Strikes the A natural in A1's F13 bars and lets it ring across the bar line, the dorian colour held open against the bridge's Ab.
- Take 3: Plays soft broken chords under the whole Open.
- Picked by Rook Ground: Take 2 — holding the A natural open is what makes the bridge's Ab audible as a change.

#### Rook Ground — acoustic percussion

- Take 1: Marks two and four with dry rim clicks over the ostinato.
- Take 2: Puts a soft hand-drum backbeat on two and four from A1, trades two-bar weights with the bass in the Open, and drops out for the Open's last four bars.
- Take 3: Plays continuous eighth-note shaker through A3.
- Picked by Merrit Reed: Take 2 — the dropout before B2 lets the bridge's Ab arrive in near-silence.

#### Merrit Reed — clarinet

- Take 1: Carries head B as written, low and breath-led, the Ab bars played a shade darker.
- Take 2: Ends each head B phrase a bar early in B2, so the flute's counterline starts in silence.
- Take 3: Doubles head A at the octave below in A3.
- Picked by Sela Air: Take 2 — ending early keeps the bridge a duet instead of a stack.

#### Sela Air — flute

- Take 1: Enters in B2 with a high soft counterline above head B.
- Take 2: Answers head A's final C in A3 bars 13–16 with two descending notes per bar.
- Take 3: Doubles head C in the coda at pp.
- Picked by the band: Take 2 — the coda belongs to the vibraphone's ring; the flute's work is the air above A3.

### Round 2

#### Sela Air — flute

- Take 1: Keeps the A3 answers, moves them to A2 as well.
- Take 2: Answers only in A3 bars 15–16, one note per bar.
- Take 3: Sits out the track except B2.
- Picked by Merrit Reed: Take 2 — one note a bar is a reply; two is a second melody.

#### Merrit Reed — clarinet

- Take 1: Keeps the early endings, darkens the B2 Ab bars further with a breath-stop on the last Ab.
- Take 2: Takes head B up an octave in B2.
- Take 3: Sits out B1 and plays only B2.
- Picked by Rook Ground: Take 1 — a breath-stop on the borrowed note makes the light change audible twice.

#### Rook Ground — acoustic percussion

- Take 1: Keeps the Round 1 pattern, adds one low stroke under the coda's first Cm9 bar.
- Take 2: Drops to rim clicks only in B2.
- Take 3: Fills across A3 bars 15–16 into the coda.
- Picked by Vela Ring: Take 1 — one low stroke under the restored A natural marks the floor settling back.

#### Vela Ring — vibraphone

- Take 1: Keeps the held A natural, lets the tail's last ring start from head C's final C.
- Take 2: Strikes the bridge's first Ab with a hard mallet at mf.
- Take 3: Softens every A2 answer to pp.
- Picked by Calder Mallet: Take 1 — the track should end at the speed of a ring over a settled floor.

#### Calder Mallet — saturated marimba

- Take 1: Keeps the anticipated cell, squares it in the coda.
- Take 2: Plays the Intro's last two bars with the bass, a fragment early.
- Take 3: Adds low C strikes under every B bar line.
- Picked by Noor Low: Take 1 — squaring the coda lets the restored A natural arrive unadorned.

#### Noor Low — centered sub-bass

- Take 1: Keeps the ostinato with its dropped eighths, holds a single low C under the coda.
- Take 2: Walks through B1's Abmaj7 and Bb13.
- Take 3: Drops out of A3 bars 13–16 under the flute's answers.
- Picked by the band: Take 1 — a held C under the coda leaves the restored A natural as the only change.

### Band decision

- Noor Low — centered sub-bass: Round 2, Take 1
- Calder Mallet — saturated marimba: Round 2, Take 1
- Vela Ring — vibraphone: Round 2, Take 1
- Rook Ground — acoustic percussion: Round 2, Take 1
- Merrit Reed — clarinet: Round 2, Take 1
- Sela Air — flute: Round 2, Take 2

The combination keeps the floor load-bearing and the room above it clear: Noor's ostinato with its dropped eighths gives the cell somewhere to land, Rook's backbeat makes the weight countable, and Vela's held A natural keeps the dorian colour open so the bridge's borrowed Ab registers as a real darkening, twice. The coda restores the A natural without comment, over a single held C. The band names the track Floor Load because everything on it is measured by what the bass can carry.

## Mastery

The Night Operator keeps Noor Low's ostinato mono and centered below 100 Hz, with the dropped eighths left truly silent rather than filled by room tone. The marimba stays dry and centered, the vibraphone's held A natural is left uncompressed across its bar lines, the clarinet sits low and close, and the bridge's Abmaj7 bars are kept 1 LU under the A sections so the darkening is tonal, not dynamic. Targets −16 LUFS integrated, true peak at most −1.2 dBTP, and 11 LU loudness range.

## Visuals

### Round 1

#### Surveyor Null

- Take 1: Builds a black room whose floor is split along a single fault line, the two plates level.
- Take 2: Builds the fault floor with six navigation marks along the fault, one per section.
- Take 3: Builds a stepped floor instead — three levels rising toward the back wall.
- Picked by Copper Measure: Take 2 — the marks along the fault let the light show where the load is carried.

#### Copper Measure

- Take 1: Shifts the nearer plate by one step per ostinato bar, so the fault slowly offsets.
- Take 2: Traces each vibraphone note as an oxidized-blue line along the fault, length matched to the ring.
- Take 3: Washes the fault copper on every backbeat.
- Picked by Surveyor Null: Take 2 — a trace along the fault is the score at floor level, where this track lives.

### Round 2

#### Copper Measure

- Take 1: Keeps the fault traces, turns the bridge's Ab traces lilac while the A sections stay oxidized blue, and lets the tail's last trace fade at the ring's rate.
- Take 2: Raises the traces onto the back wall during A3.
- Take 3: Shortens every trace to half its ring.
- Picked by Surveyor Null: Take 1 — a colour change along the fault is the borrowed chord, seen from above.

#### Surveyor Null

- Take 1: Keeps the fault floor, offsets the plates furthest during the Open's trades and levels them again for the coda.
- Take 2: Levels the plates at A3 and leaves them level.
- Take 3: Removes the navigation marks after B1.
- Picked by the group: Take 1 — plates that offset under traded weights and settle for the coda are the track's argument in one gesture.

### Group decision

- Surveyor Null: Round 2, Take 1
- Copper Measure: Round 2, Take 1

Surveyor's fault floor gives the ostinato a load to carry visibly, and Copper's traces run along the fault at the height the music occupies. The plates offset furthest while the floor trades weights in the Open, the bridge's traces change colour with the borrowed Ab, and everything levels for the coda's restored A natural.

### Scene

- **Scene:** salt-fault
- **Label:** SALT / FAULT
- **Palette:** #0a0e1a, #2e4a6b, #9a8fc7
- **Picture:** A black room whose floor is split along a single fault line, six navigation marks along the fault, oxidized-blue traces drawn along its length; in quiet passages the plates are level, the traces short, and the marks dim.
- **Motion:** Full: each ostinato bar offsets the nearer plate one step, sub-bass roots pulse the fault marks, marimba strikes tick the fault line, vibraphone notes draw oxidized-blue traces along it, percussion backbeats flicker the marks' edges, and wind replies slide thin sheets above the plates; the bridge's Ab turns the traces lilac until the A changes restore them. Reduced: offsets halve, traces step at half length, marks hold steady. Still: the exact plate offset, trace lengths and mark positions for that score instant freeze in place; offset and trace length keep every event legible without color.

| Source | Visual behavior |
|---|---|
| Noor Low — centered sub-bass | Offsets the nearer plate one step per ostinato bar; holds the plates level through the coda. |
| Calder Mallet — saturated marimba | Ticks the fault line once per cell strike, inside the ostinato's dropped eighths. |
| Vela Ring — vibraphone | Draws an oxidized-blue trace along the fault for each note, as long as its ring; the held A natural draws across a full bar. |
| Rook Ground — acoustic percussion | Flickers the marks' edges on two and four; one low stroke brightens the fault line under the coda's first Cm9 bar. |
| Merrit Reed — clarinet | Slides a low sheet above the plates during the bridge, its edge turning lilac on the Ab bars. |
| Sela Air — flute | Draws two short high traces per bar in A3 bars 15–16, above the fault. |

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
