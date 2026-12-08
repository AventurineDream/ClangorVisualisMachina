# Static in the Overcast

```toml
[track]
album = "A-04"
band = "B-04"
number = 7
title = "Static in the Overcast"
slug = "static-in-the-overcast"
key = "Db lydian"
meter = "4/4"
tempo = "1/4=138"
length = "3:01"  # from the form: 104 bars of 4/4 at 1/4=138 (180.9 s)
composers = ["Calder Mallet"]
side = "C"

[[credits]]
member = "Calder Mallet"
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

### Pass 1 — Calder Mallet

Wrote the album's fastest groove, straight sixteenths at 1/4=138 in Db lydian, because side C should open at full speed. Head A is the cell, Db, F and Ab, chopped into marimba stabs between rests over Dbmaj7#11 and Eb13, the bright lydian vamp. The form is Intro, A1, A2, B1, a clarinet Solo, a Break, A3, B2 and a Coda.

### Pass 2 — Calder Mallet

Put the band's rub at the end of every eight bars: Dmaj7#11, a half step above the tonic, with the head landing on D natural and F#. Head B goes to the flute in Eb mixolydian, a whole step up, and its fourth bar lands on Emaj7#11, the rub of that key, so the dissonance follows the music when it changes key.

### Pass 3 — Calder Mallet

Gave the Break four empty bars for percussion and sub-bass, then a four-bar turnaround. The Coda alternates the tonic and the rub and ends on two bars of Dbmaj7#11, the bright chord, so the overcast clears at the very end.

## Composition

### Form

| Section | Bars | Meter | Texture and intensity | Open space |
|---|---|---|---|---|
| Intro | 8 | 4/4 | marimba stabs and percussion, mf | — |
| A1 | 16 | 4/4 | head A twice on marimba, f | — |
| A2 | 16 | 4/4 | head A twice, vibraphone and winds answer, f | — |
| B1 | 8 | 4/4 | head B on flute in Eb mixolydian, mf | — |
| Solo | 16 | 4/4 | rhythm section on the A changes, f | clarinet solo over the A changes |
| Break | 8 | 4/4 | percussion and sub-bass, then turnaround, f | percussion plays freely in bars 1–4 |
| A3 | 16 | 4/4 | head A twice full band, ff | — |
| B2 | 8 | 4/4 | head B on flute, marimba stabs, f | — |
| Coda | 8 | 4/4 | full band to a held chord, f | — |

### Harmony

```chords
Intro | Dbmaj7#11 | Eb13 | Dbmaj7#11 | Eb13 |
      | Dbmaj7#11 | Eb13 | Dmaj7#11 | % |
A1    | Dbmaj7#11 | Eb13 | Dbmaj7#11 | Eb13 |
      | Cm7 F7#9 | Bbm11 | Gbmaj9 | Dmaj7#11 |
      | Dbmaj7#11 | Eb13 | Dbmaj7#11 | Eb13 |
      | Cm7 F7#9 | Bbm11 | Ebm11 Ab13 | Dmaj7#11 |
A2 = A1
B1    | Eb7sus | Db/Eb | Eb7sus | Emaj7#11 |
      | Abmaj9 | Gm11 | Fm11 | Ab13 |
Solo = A1
Break | N.C. | N.C. | N.C. | N.C. |
      | Dbmaj7#11 | Eb13 | Dmaj7#11 | Ab13 |
A3 = A1
B2 = B1
Coda  | Dbmaj7#11 | Eb13 | Dbmaj7#11 | Eb13 |
      | Dmaj7#11 | % | Dbmaj7#11 | % |
```

Db lydian, the G natural in Eb13 as its colour. Dmaj7#11 is the half step above the tonic; it falls back to Dbmaj7#11 at the top of each section. The B section moves up a whole step to Eb mixolydian, with Emaj7#11 as that key's rub, and Ab13 leads home.

### Core rhythms

```rhythm
meter: 4/4  step: 1/16
low drum | X . . x . . . . . . X . . . . x |
snare    | . . . . X . . o . o . . X . o . |
cabasa   | x x o x x x o x x x o x x x o x |
rim      | . . x . . x . . x . . x . . . . |
sub      | X . . x . . x . . . X . . x . . |
stabs    | . . x . . . . x . . . . . . x . |
```

Straight sixteenths, no swing: this is the one track on the album that plays on the grid. The rim plays a three-sixteenth pattern across the bar, landing differently each beat, while the cabasa keeps time and the snare ghosts lead into each backbeat.

### Heads

```abc
X:1
T:Head A
M:4/4
L:1/8
K:Db lydian
z d z f z2 a2 | g f e c- c4 | z d z f z2 g2 | f e c B- B4 |
z c z e z =a z _a | f e d B- B4 | z _G z B z2 f2 | =d2 ^f2 ^c4 |]
```

```abc
X:2
T:Head B
M:4/4
L:1/8
K:Eb mixolydian
B2 A2 G2 F2 | F3 E D2 z2 | B2 c2 d2 e2 | =e3 ^d ^G2 z2 |
c3 B A2 G2 | B3 =A G2 F2 | A3 G F2 E2 | F2 E2 C4 |]
```

### Lyrics

None — instrumental.

## Recording

### Round 1

#### Noor Low — centered sub-bass

- Take 1: Roots on one and three, nothing between.
- Take 2: The written sixteenth figure, short and dry.
- Take 3: The written figure with an octave pop on every and of four.
- Picked by Calder Mallet: Take 3 — the octave pop is the funk the direction asked for, and it stays centered.

#### Calder Mallet — saturated marimba

- Take 1: Head A with hard rubber mallets, every note dead short.
- Take 2: Head A with the stabs doubled in fourths.
- Take 3: Head A with a rake across two bars before each D natural.
- Picked by Vela Ring: Take 1 — dead-short stabs at this tempo are the static the track is made of.

#### Vela Ring — vibraphone

- Take 1: Answers head A in A2 with chords on the and of four, motor off.
- Take 2: Answers with single high notes, motor fast, so they shimmer.
- Take 3: Plays soft held pads under A2, motor on, filling the gaps between stabs.
- Picked by Rook Ground: Take 1 — a chord on the and of four pushes each bar into the next one.

#### Rook Ground — acoustic percussion

- Take 1: The written pattern, steady to the end.
- Take 2: Opens the Break with a four-bar phrase of sixteenth triplets on rim and snare against the straight cabasa.
- Take 3: Doubles the backbeat with claps.
- Picked by Merrit Reed: Take 2 — triplets against the straight cabasa in the Break are the most complicated four bars on the record.

#### Merrit Reed — clarinet

- Take 1: Solo in short bursts of sixteenths, leaving whole bars empty.
- Take 2: Solo in long low notes.
- Take 3: Solo that quotes head A's cell and bends it up a half step every four bars.
- Picked by Sela Air: Take 3 — bending the cell up a half step builds the rub into the solo.

#### Sela Air — flute

- Take 1: Head B with breath accents on the first note of every bar.
- Take 2: Head B legato over the funk.
- Take 3: Head B with each long note ending in a fall.
- Picked by Merrit Reed: Take 1 — breath accents let the flute play funk without playing short.

### Round 2

#### Sela Air — flute

- Take 1: Keeps the breath accents and in B2 adds a held high E natural over the Emaj7#11 bar.
- Take 2: Plays head B an octave lower in B2.
- Take 3: Plays head B with flutter-tongue in B2.
- Picked by Merrit Reed: Take 1 — the held E natural is the rub at the top of the band in B2.

#### Merrit Reed — clarinet

- Take 1: Keeps the bending cell and ends the Solo on a held D natural over the Dmaj7#11 bar.
- Take 2: Plays the Solo an octave higher.
- Take 3: Plays the Solo with growl.
- Picked by Rook Ground: Take 1 — ending on the D natural lands the solo on the rub chord.

#### Rook Ground — acoustic percussion

- Take 1: Keeps the triplet Break and in A3 shifts the rim pattern to start one sixteenth later.
- Take 2: Plays A3 with only the low drum and snare.
- Take 3: Adds a cymbal on every bar line in A3.
- Picked by Vela Ring: Take 1 — moving the rim one sixteenth makes A3 feel new without getting louder.

#### Vela Ring — vibraphone

- Take 1: Keeps the and-of-four chords and holds the Coda's last Dbmaj7#11 with the pedal.
- Take 2: Plays the Coda's chords as rolls.
- Take 3: Leaves the Coda out, so the track ends on marimba and bass.
- Picked by Calder Mallet: Take 1 — a held bright chord at the end clears the static.

#### Calder Mallet — saturated marimba

- Take 1: Keeps the dead-short stabs and plays B2's stabs on the rim pattern's rhythm.
- Take 2: Doubles head A at the octave in A3.
- Take 3: Plays A3 with yarn mallets.
- Picked by Noor Low: Take 1 — locking the stabs to the rim makes B2 tighter than B1.

#### Noor Low — centered sub-bass

- Take 1: Keeps the octave pops and stops on the Coda's last downbeat, leaving the vibraphone to ring.
- Take 2: Holds the last root under the vibraphone's final chord.
- Take 3: Plays the Coda in half time.
- Picked by the band: Take 1 — the bass stopping lets the bright chord ring alone.

### Band decision

- Noor Low — centered sub-bass: Round 2, Take 1
- Calder Mallet — saturated marimba: Round 2, Take 1
- Vela Ring — vibraphone: Round 2, Take 1
- Rook Ground — acoustic percussion: Round 2, Take 1
- Merrit Reed — clarinet: Round 2, Take 1
- Sela Air — flute: Round 2, Take 1

This is the band at its funkiest: Noor's octave pops, Calder's dead-short stabs and Vela's chords on the and of four, all on a straight sixteenth grid. Rook's triplet Break pulls against it, and the rim pattern moving a sixteenth in A3 keeps it from repeating. The rub is in three places — the clarinet solo ending on D natural, Sela's held E natural and the chart's Dmaj7#11 — and the track ends on a clear Dbmaj7#11. The band names the track Static in the Overcast for the crackling stabs and the bright chord at the end.

## Mastery

The Night Operator keeps the marimba stabs bright and dry, the sub-bass octave pops mono, and the cabasa slightly wide. The triplet Break is kept at full dynamic range. Because the track is fast and dense, it is mastered 1 LU quieter than track 6 so the side does not get louder as it goes. Targets −16 LUFS integrated, true peak at most −1.2 dBTP, 9 LU loudness range.

## Visuals

### Round 1

#### June Orbit

- Take 1: Golden diatoms, round discs and long needles, glide across the frame on a diagonal from lower left to upper right.
- Take 2: The diatoms orbit a single large disc.
- Take 3: Diatoms fall straight down the frame like dropped glass.
- Picked by Lena Memory: Take 1 — gliding on a diagonal suits the fast straight groove.

#### Lena Memory

- Take 1: Each diatom leaves a fine blue wake behind it.
- Take 2: Fine grit scatters across the frame on each cabasa sixteenth, drawn as static.
- Take 3: A crooked grid behind the glide.
- Picked by June Orbit: Take 2 — the grit is the static in the title, and it moves with every sixteenth.

### Round 2

#### Lena Memory

- Take 1: Keeps the static grit and in the Break swirls it into triplet clusters.
- Take 2: Thickens the grit in A3.
- Take 3: Clears the grit in B sections.
- Picked by June Orbit: Take 1 — triplet clusters make the Break's rhythm visible.

#### June Orbit

- Take 1: Keeps the diagonal glide, and the needles collide with the discs on every Dmaj7#11 bar and snap into two.
- Take 2: The discs spin on the B section.
- Take 3: The glide reverses in the Coda.
- Picked by the group: Take 1 — glass needles snapping on the rub chord is the violence in the direction, timed to the dissonance.

### Group decision

- June Orbit: Round 2, Take 1
- Lena Memory: Round 2, Take 1

June's diagonal glide of glass diatoms gives the fast groove a direction, and the snapping on each rub chord makes the band's dissonance into a collision. Lena's grit scatters on every sixteenth and clusters into triplets in the Break, so the picture is full of motion all the way through.

### Scene

- **Scene:** diatom-static
- **Label:** DIATOM / STATIC
- **Palette:** background=#000814, midground=#3c096c, primary=#ffbe0b, secondary=#3a86ff, accent=#ff006e, highlight=#8ac926
- **Layers:** violet water, static grit, diatom glide, broken shards
- **Groups:** Noor Low / centric discs, Calder Mallet / pennate needles, Vela Ring / glass halos, Rook Ground / static grit, Merrit Reed / glide wakes, Sela Air / silica sparks
- **Axis:** diagonal
- **Picture:** Golden diatom discs and needles glide on a diagonal across violet water through a scatter of fine grit; in quiet passages the glide slows, the grit settles and the broken shards lie still.
- **Motion:** Full: the diatoms glide on every bar, grit scatters on each sixteenth and clusters into triplets in the Break, and needles snap on every Dmaj7#11 bar. Reduced: the glide moves every two bars and the grit updates on beats only. Still: each score instant holds its exact positions, grit and shards; outline and position read without color.

| Source | Visual behavior |
|---|---|
| Noor Low — centered sub-bass | Pushes the centric discs along the diagonal on each root; octave pops bounce them. |
| Calder Mallet — saturated marimba | Jerks the pennate needles forward on each stab and snaps them on the rub bars. |
| Vela Ring — vibraphone | Draws a glass halo round a disc for each and-of-four chord. |
| Rook Ground — acoustic percussion | Scatters the static grit on each sixteenth; the Break's triplets cluster it. |
| Merrit Reed — clarinet | Draws glide wakes behind the needles during the Solo, bending up with each bent cell. |
| Sela Air — flute | Throws silica sparks off the shards on each breath accent. |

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
