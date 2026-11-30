# High Window

```toml
[track]
album = "A-03"
band = "B-04"
number = 5
title = "High Window"
slug = "high-window"
key = "G major"
meter = "5/4"
tempo = "1/4=120"
length = "4:38"  # from the form: 108 bars of 5/4 at 1/4=120 (270 s) plus the 8 s tail
composers = ["Sela Air"]

[[credits]]
member = "Sela Air"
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

### Pass 1 — Sela Air

Wrote the cell for the flute: G, D and F sharp as single eighths with rests between them, grouped 3+2 in 5/4 at 1/4=120, each entry late in the bar the way breath arrives. Head A is eight bars of that cell fitted to Gmaj7, Am7, Bm7 and Cmaj7. The form is an eight-bar flute intro, then A1, B1, A2, a twenty-bar Open, B2, A3 and an eight-bar coda.

### Pass 2 — Sela Air

Head B went to the vibraphone in long values, because a 5/4 sway needs one voice that can hold across the grouping while the flute breathes in pieces. The Open keeps the A changes and trades three-bar phrases between flute and vibraphone, so the trades themselves lean with the meter.

### Pass 3 — Sela Air

Changed one interval: the coda's last four bars move from Gmaj7 to Gm9. The B natural falls to B flat, so the track's brightness is withdrawn by one note, in the last bars, and the clarinet carries it in head C because a low reed can close a window without slamming it. Added an eight-second free tail so the vibraphone's last ring can finish in the room.

## Composition

### Form

| Section | Bars | Meter | Texture and intensity | Open space |
|---|---|---|---|---|
| Intro | 8 | 5/4 | flute cell alone, pp | — |
| A1 | 16 | 5/4 | head A on flute over sub-bass roots, mp | — |
| B1 | 12 | 5/4 | head B on vibraphone, flute rests, mp | — |
| A2 | 16 | 5/4 | head A with marimba cell fragments below, mf | — |
| Open | 20 | 5/4 | flute and vibraphone over bass and percussion, mp to mf | flute and vibraphone trade three-bar phrases over the A changes |
| B2 | 12 | 5/4 | head B again, clarinet counterline below, mf | — |
| A3 | 16 | 5/4 | head A full weight, f | clarinet free counterlines in bars 13–16 |
| Coda | 8 | 5/4 | head C on clarinet, the band thinning, mp to pp | — |
| Tail | 8s | free | vibraphone decay and room air, ppp | the whole tail, the last ring left open |

### Harmony

```chords
Intro | Gmaj7 | % | Am7 | % |
      | Gmaj7 | % | Bm7 | Cmaj7 |
A1    | Gmaj7 | % | Am7 | % |
      | Gmaj7 | % | Bm7 | Cmaj7 |
      | Gmaj7 | Am7 | Bm7 | Cmaj7 |
      | Gmaj7 | % | Am7 | Cmaj7 |
B1    | Em9 | % | Cmaj7 | % |
      | Am9 | % | D13 | % |
      | Em9 | Cmaj7 | Am9 | D13 |
A2 = A1
Open  | Gmaj7 | % | Am7 | % |
      | Gmaj7 | % | Bm7 | Cmaj7 |
      | Gmaj7 | Am7 | Em9 | Cmaj7 |
      | Am9 | % | D13 | % |
      | Gmaj7 | % | Am7 | Cmaj7 |
B2 = B1
A3 = A1
Coda  | Gmaj7 | % | Cmaj7 | % |
      | Am7 | Cmaj7 | Gm9 | % |
```

G major throughout; the F sharp in Gmaj7 and D13 is the key's colour. The A changes return unaltered in A2 and A3, and the Open's middle eight bars borrow the B section's Em9 and Am9. The only harmonic change on the track is in the last four bars of the coda, where Gmaj7 becomes Gm9 and the B natural falls a half step to B flat.

### Core rhythms

```rhythm
meter: 5/4 (3+2)  step: 1/8
sub   | X . . . . X . . . . | X . . . . . . x . . |
perc  | . . . X . . . . X . | . . . X . . o . X . |
cell  | x . . x . . x . . . | . . x . . . x . . . |
vibes | . . . . x . . . . . | . . . . . . x . . . |
```

The sub-bass marks the 3-group and the 2-group separately so the lean is countable, the percussion answers on the group tails, the marimba fragments land inside the flute's rests, and the vibraphone strikes twice a bar across the grouping.

### Heads

```abc
X:1
T:Head A
M:5/4
L:1/8
K:G
G2 D2 F2 z2 A2 | B2 A2 G4 z2 | z2 B2 c2 d2 B2 | A2 G2 D4 z2 |
G2 D2 F2 z2 A2 | B2 c2 d4 z2 | e2 d2 B2 c2 A2 | G8 z2 |]
```

```abc
X:2
T:Head B
M:5/4
L:1/8
K:G
B4 A2 G4 | F2 G2 A4 z2 | B2 c2 d4 z2 | A8 z2 |
B4 A2 G4 | F2 G2 A2 B4 | c2 B2 A2 G4 | G8 z2 |]
```

```abc
X:3
T:Head C
M:5/4
L:1/8
K:G
D2 _B2 A4 z2 | G2 A2 _B4 z2 | D2 _B2 A2 G4 | G8 z2 |]
```

### Lyrics

None — instrumental.

## Recording

### Round 1

#### Noor Low — centered sub-bass

- Take 1: Holds G and C pedals across whole A sections, entering only on bar lines.
- Take 2: Marks the 3-group and the 2-group with short roots, adds a fifth pickup into every fourth bar, and rests through B1.
- Take 3: Plays the cell's rhythm below the flute through A2, doubling the head's shape in the floor.
- Picked by Calder Mallet: Take 2 — the lean needs both groups marked, or the 5/4 reads as a mistake instead of a gait.

#### Calder Mallet — saturated marimba

- Take 1: Strikes single cell fragments inside the flute's rests in A2, dry and even.
- Take 2: Anticipates the last fragment of each A2 bar by an eighth, so the flute's next entry feels pulled forward.
- Take 3: Plays the full cell under head A in A3 at pitch with the flute.
- Picked by Vela Ring: Take 2 — fragments in the rests are the track's second voice; a doubled head is only a louder first one.

#### Vela Ring — vibraphone

- Take 1: Carries head B in the middle register at mp, every note rung full length across the grouping.
- Take 2: Strikes head B an octave higher in B2 with the motor slow, so the sway blooms above the flute's register.
- Take 3: Plays only the first note of each head B bar and lets the decay carry the rest.
- Picked by Rook Ground: Take 2 — the high ring gives the 5/4 a ceiling the lean can be heard against.

#### Rook Ground — acoustic percussion

- Take 1: Marks the group tails with dry clicks and nothing else.
- Take 2: Puts soft hand-drum strokes on both group tails from A1, ghosts one pickup into each Open trade, and drops out for the Open's last four bars.
- Take 3: Plays continuous eighth-note patterns through A3, evening out the lean.
- Picked by Merrit Reed: Take 2 — the dropout before B2 lets the vibraphone's return land in near-silence.

#### Merrit Reed — clarinet

- Take 1: Answers head B in B2 with low two-note replies in the vibraphone's rings.
- Take 2: Takes the A3 bars 13–16 counterlines in the low register, descending, ending a bar early.
- Take 3: Doubles head B at the octave below in B1.
- Picked by Sela Air: Take 2 — ending early keeps the final chorus a conversation, not a stack.

#### Sela Air — flute

- Take 1: Carries head A as written, breath-led, every entry late in the bar.
- Take 2: Trades the Open phrases ending inside the vibraphone's decay, so each answer starts in a ring.
- Take 3: Plays continuous soft arpeggios over A3.
- Picked by the band: Take 2 — phrases that end inside a decay are how this track breathes.

### Round 2

#### Sela Air — flute

- Take 1: Keeps the Open trades, moves the decay-endings to B2 as well.
- Take 2: Answers only in A3 bars 15–16, one note per bar, released before the clarinet's next entry.
- Take 3: Sits out the whole track except the Intro and A1.
- Picked by Merrit Reed: Take 2 — one note a bar is a reply; two is a second melody.

#### Merrit Reed — clarinet

- Take 1: Keeps the A3 counterlines, shortens the last to two bars.
- Take 2: Plays head C's B flat with a breath-stop ending, so the darkening is heard as a withdrawal.
- Take 3: Takes the B1 replies up an octave.
- Picked by Rook Ground: Take 2 — a breath-stop on the altered note makes the window closing audible.

#### Rook Ground — acoustic percussion

- Take 1: Keeps the Round 1 pattern, adds one low stroke under the coda's first Gm9 bar.
- Take 2: Drops to group-tail clicks only in B2.
- Take 3: Fills across A3 bars 15–16 into the coda.
- Picked by Vela Ring: Take 1 — one low stroke under the B flat grounds the darkening without announcing it.

#### Vela Ring — vibraphone

- Take 1: Keeps the high slow bloom, lets the tail's last ring start from head C's final G.
- Take 2: Strikes the coda's B flat with a hard mallet at mf.
- Take 3: Softens every B1 note to pp so the flute's rest reads as the section's event.
- Picked by Calder Mallet: Take 1 — the track should end at the speed of a ring, not a bar line.

#### Calder Mallet — saturated marimba

- Take 1: Keeps the anticipated fragments, squares them in the coda.
- Take 2: Plays the Intro's last two bars with the flute, a fragment early.
- Take 3: Adds low G strikes under every B bar line.
- Picked by Noor Low: Take 1 — squaring the coda lets the B flat arrive unadorned.

#### Noor Low — centered sub-bass

- Take 1: Keeps the group-head roots, holds a single low G under the coda.
- Take 2: Walks through B1's Em9 and Am9.
- Take 3: Drops out of A3 bars 13–16 under the clarinet's counterlines.
- Picked by the band: Take 1 — a held G under the altered chord leaves the B flat as the only change.

### Band decision

- Noor Low — centered sub-bass: Round 2, Take 1
- Calder Mallet — saturated marimba: Round 2, Take 1
- Vela Ring — vibraphone: Round 2, Take 1
- Rook Ground — acoustic percussion: Round 2, Take 1
- Merrit Reed — clarinet: Round 2, Take 2
- Sela Air — flute: Round 2, Take 2

The combination keeps the 5/4 lean countable and the flute in front: Noor marks both groups, Rook answers on the tails, Calder's fragments report from the rests, and Vela's high rings give the sway a ceiling. The coda's single B flat, breath-stopped by the clarinet and grounded by one low drum stroke, closes the track's brightness by exactly one note. The band names the track High Window because the flute's late, high entries are the room's only opening, and the coda is the sound of it closing.

## Mastery

The Night Operator keeps Noor Low's sub-bass mono and centered below 100 Hz, with the 3+2 grouping left unquantized so the lean survives mastering. The flute sits high and soft with its breaths intact, the vibraphone's rings are left uncompressed across the group boundaries, the clarinet stays low and close, and the coda's Gm9 is kept 2 LU under A3. Targets −16 LUFS integrated, true peak at most −1.2 dBTP, and 11 LU loudness range.

## Visuals

### Round 1

#### Surveyor Null

- Take 1: Builds a black room with one high window near the ceiling, shuttered.
- Take 2: Builds the high window with five navigation marks along the floor, one per beat of the meter.
- Take 3: Builds a low wide window instead, at floor level.
- Picked by Copper Measure: Take 2 — the marks let the light show the lean; the window alone only shows the room.

#### Copper Measure

- Take 1: Opens the window's shutter by one slat per flute phrase, so the room brightens at the speed of breath.
- Take 2: Traces each vibraphone note as a lilac line under the window, length matched to the ring.
- Take 3: Washes the room copper on every group tail.
- Picked by Surveyor Null: Take 2 — a trace under the window is the score at the height the light falls.

### Round 2

#### Copper Measure

- Take 1: Keeps the traces, turns the coda's B flat trace copper, and lets the tail's last trace fade at the ring's rate.
- Take 2: Raises the traces onto the window glass during A3.
- Take 3: Shortens every trace to half its ring.
- Picked by Surveyor Null: Take 1 — one copper trace under the window is the darkened note, seen.

#### Surveyor Null

- Take 1: Keeps the high window, closes the shutter by half during the Open so the trades happen in dimmer light.
- Take 2: Opens the shutter fully at A3 and leaves it open.
- Take 3: Removes the navigation marks after B1.
- Picked by the group: Take 1 — a half-closed shutter is what traded phrases in a leaning meter look like.

### Group decision

- Surveyor Null: Round 2, Take 1
- Copper Measure: Round 2, Take 1

Surveyor's high window gives the flute's late entries a single patient form to open, and Copper's traces tie every slat of that opening to a scored event — the breath opens the shutter, the ring draws the line, the one copper trace marks the B flat. Nothing brightens that the music did not earn.

### Scene

- **Scene:** warm-room
- **Label:** WARM / ROOM
- **Palette:** #0a0e1a, #c47b4a, #9a8fc7
- **Picture:** A black room with one high shuttered window near the ceiling, five navigation marks along the floor, and lilac traces drawn beneath the window; in quiet passages the shutter is nearly closed, the traces short, and the marks dim.
- **Motion:** Full: each flute phrase opens the shutter one slat, sub-bass group-heads pulse the floor marks in 3+2, marimba fragments tick the window frame, vibraphone notes draw lilac traces beneath the window, percussion tails flicker the marks' edges, and clarinet replies slide a low sheet across the floor; the coda's B flat draws the room's only copper trace and the shutter closes by one slat. Reduced: slat steps halve, traces step at half length, marks hold steady. Still: the exact shutter angle, trace lengths and mark positions for that score instant freeze in place; angle and trace length keep every event legible without color.

| Source | Visual behavior |
|---|---|
| Noor Low — centered sub-bass | Pulses the five floor marks in 3+2 groups; holds one mark lit through the coda. |
| Calder Mallet — saturated marimba | Ticks the window frame once per fragment, inside the flute's rests. |
| Vela Ring — vibraphone | Draws a lilac trace beneath the window for each note, as long as its ring. |
| Rook Ground — acoustic percussion | Flickers the marks' edges on group tails; one low stroke brightens the floor line under the first Gm9 bar. |
| Merrit Reed — clarinet | Slides a low sheet across the floor during the A3 counterlines; the breath-stopped B flat stops the sheet mid-slide. |
| Sela Air — flute | Opens the shutter one slat per phrase; answers in A3 bars 15–16 open it one slat each. |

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
