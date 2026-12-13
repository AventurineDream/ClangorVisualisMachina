# Nimbus Pocket

```toml
[track]
album = "A-04"
band = "B-04"
number = 4
title = "Nimbus Pocket"
slug = "nimbus-pocket"
key = "B dorian"
meter = "4/4"
tempo = "1/4=102"
length = "3:56"  # from the form: 100 bars of 4/4 at 1/4=102 (235.3 s)
composers = ["Noor Low"]
side = "B"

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

Wrote a two-bar sub-bass ostinato in B dorian at 1/4=102, the funkiest thing this band has put under itself: a long root on one, a second root on the and of two, then a climb D, E, F# in eighths, and in the second bar a C natural, the half step above the root, struck once and left. Everything else on the track sits on top of it.

### Pass 2 — Noor Low

Wrote head A for marimba, the three-note cell B, D and F# placed in the ostinato's gaps, and a B section in D dorian, a minor third up, with head B on vibraphone. Added an eight-bar Break where the ostinato and the percussion play alone, two bars of it with no chord at all, because the review asked for more complicated drumming and the drums need a room to be heard in.

### Pass 3 — Noor Low

Moved the C natural into the harmony: every A section's last bar is Cmaj7#11, the rub a half step above the tonic, and the ostinato's single C natural now lines up with it every eighth bar. Added a sixteen-bar marimba Solo on the A changes and a twelve-bar Coda that ends on four bars of Bm11.

## Composition

### Form

| Section | Bars | Meter | Texture and intensity | Open space |
|---|---|---|---|---|
| Intro | 8 | 4/4 | sub-bass ostinato alone, then percussion, p | — |
| A1 | 16 | 4/4 | head A twice on marimba, mp | — |
| A2 | 16 | 4/4 | head A twice, clarinet and flute answers, mf | — |
| Break | 8 | 4/4 | ostinato and percussion only, mf | percussion plays freely over the ostinato |
| B | 8 | 4/4 | head B on vibraphone in D dorian, mf | — |
| Solo | 16 | 4/4 | ostinato and percussion under the A changes, f | marimba solo over the A changes |
| A3 | 16 | 4/4 | head A twice full band, f | — |
| Coda | 12 | 4/4 | thinning to ostinato alone, mp to pp | — |

### Harmony

```chords
Intro | Bm11 | % | E13 | % |
      | Bm11 | % | Cmaj7#11 | F#7#9 |
A1    | Bm11 | % | E13 | % |
      | Bm11 | % | Cmaj7#11 | F#7#9 |
      | Bm11 | % | E13 | % |
      | Gmaj9 | F#m11 | Em11 | Cmaj7#11 |
A2 = A1
Break | Bm11 | % | % | % |
      | N.C. | N.C. | Cmaj7#11 | F#7#9 |
B     | Dm9 | G13 | Dm9 | G13 |
      | Bbmaj7#11 | A7#9 | Cmaj7#11 | F#7alt |
Solo = A1
A3 = A1
Coda  | Bm11 | % | E13 | % |
      | Bm11 | % | Cmaj7#11 | % |
      | Bm11 | % | % | % |
```

B dorian, its G# heard in E13. Cmaj7#11 is the half-step rub over the tonic, matched by the ostinato's C natural. The B section moves up a minor third to D dorian and returns through F#7alt.

### Core rhythms

```rhythm
meter: 4/4  step: 1/16
low drum | X . . x . . x . . . X . . x . . |
snare    | . . . . X . . o . o . . X . . o |
rim      | . x . . . . x . . x . . . x . . |
sub      | X . . . . . x . . . x . x . x . |
```

```abc
X:1
T:Ostinato
M:4/4
L:1/16
K:B dorian
B,,4 z2 B,,2 z2 D,2 E,2 F,2 | z2 A,,2 B,,4 z2 =C,2 B,,2 z2 |]
```

The low drum and rim play a linear pattern, never on the same sixteenth, so the groove has no doubled attack anywhere. Sixteenths are swung lightly and the snare's ghosts sit just behind the grid.

### Heads

```abc
X:2
T:Head A
M:4/4
L:1/8
K:B dorian
z B z d z2 f2 | e d B A- A4 | z B z d z2 c2 | B A F E- E4 |
z B z d z2 f2 | e d B A- A4 | z =c z e z2 =g2 | =a2 ^A2 F4 |]
```

```abc
X:3
T:Head B
M:4/4
L:1/8
K:D dorian
f3 e d2 A2 | B3 A G2 E2 | f3 e d2 c2 | B6 z2 |
_B3 A E2 D2 | ^c3 =c G2 E2 | e3 ^f g2 B2 | ^A2 =G2 ^F4 |]
```

### Lyrics

None — instrumental.

## Recording

### Round 1

#### Noor Low — centered sub-bass

- Take 1: The ostinato as written, every note the same length and weight.
- Take 2: The ostinato with the long root accented and the climb played softer each time, so the C natural stands out.
- Take 3: The ostinato with the climb replaced by a slide from D to F#.
- Picked by Calder Mallet: Take 2 — when the climb gets quieter the C natural sounds like a crack in the floor.

#### Calder Mallet — saturated marimba

- Take 1: Head A dry, with the long notes cut short.
- Take 2: Head A with each long note played as a fast tremolo for its full length.
- Take 3: Head A with a ghosted dead-stroke before each cell strike.
- Picked by Vela Ring: Take 3 — the dead-strokes lock the marimba to the ostinato's gaps like a clav.

#### Vela Ring — vibraphone

- Take 1: Head B with the motor off, notes cut by the pedal on every rest.
- Take 2: Head B with the pedal held and every note left ringing.
- Take 3: Head B in two voices a sixth apart.
- Picked by Rook Ground: Take 1 — cut notes keep the B section funky after the A section's dry marimba.

#### Rook Ground — acoustic percussion

- Take 1: The linear pattern as written through the whole track.
- Take 2: In the Break, displaces the backbeat by a sixteenth each bar until it lands back on beat two in the seventh bar.
- Take 3: Plays the Break as a hand-drum solo over silence, the ostinato stopped.
- Picked by Merrit Reed: Take 2 — the backbeat walking around the bar and coming home is the kind of drumming the review asked for.

#### Merrit Reed — clarinet

- Take 1: Answers head A in A2 with two staccato low notes at the end of every second bar.
- Take 2: Plays a long falling line under head A.
- Take 3: Answers with growled single notes on the C natural.
- Picked by Sela Air: Take 1 — staccato answers sit in the pocket instead of floating over it.

#### Sela Air — flute

- Take 1: Answers the clarinet's staccato pairs with one high breathy note each time.
- Take 2: Plays a riff of sixteenths over A2.
- Take 3: Plays only in the Coda.
- Picked by Merrit Reed: Take 1 — the flute's one note after the clarinet's two makes a call-and-response the size of the cell.

### Round 2

#### Sela Air — flute

- Take 1: Keeps the single answers and adds a falling glissando over the Break's two empty bars.
- Take 2: Answers with two notes instead of one.
- Take 3: Doubles the clarinet's staccato pairs an octave up instead of answering them.
- Picked by Merrit Reed: Take 1 — the glissando falls through the gap in the harmony like a cloud giving way.

#### Merrit Reed — clarinet

- Take 1: Keeps the staccato pairs, holds a low C natural over the A3 rub bars.
- Take 2: Plays the pairs an octave up.
- Take 3: Replaces the pairs with single notes.
- Picked by Rook Ground: Take 1 — the held C under the rub chord thickens the dissonance in the low register.

#### Rook Ground — acoustic percussion

- Take 1: Keeps the walking backbeat in the Break and adds snare ghost notes in fives under the Solo.
- Take 2: Plays the Solo with only the low drum.
- Take 3: Doubles the walking backbeat in the Coda.
- Picked by Vela Ring: Take 1 — fives under the marimba solo make the floor feel like it is moving at a different speed.

#### Vela Ring — vibraphone

- Take 1: Keeps the cut notes and plays the last bar of head B, F#7alt, with the pedal held.
- Take 2: Plays head B an octave higher.
- Take 3: Plays head B at pp.
- Picked by Calder Mallet: Take 1 — the one sustained bar marks the turn back into B dorian.

#### Calder Mallet — saturated marimba

- Take 1: Keeps the dead-strokes; the Solo is built from the cell moved through every chord, getting denser to the end.
- Take 2: The Solo in octaves, the cell's notes doubled and every rest kept.
- Take 3: The Solo as single long tremolo notes.
- Picked by Noor Low: Take 1 — building the solo from the cell keeps it in the ostinato's pocket.

#### Noor Low — centered sub-bass

- Take 1: Keeps the fading climb and in the Coda drops the climb, leaving the long root and the C natural alone.
- Take 2: Plays the Coda an octave higher.
- Take 3: Plays the climb louder in the Coda.
- Picked by the band: Take 1 — ending on the root and the crack alone leaves the track's two important notes.

### Band decision

- Noor Low — centered sub-bass: Round 2, Take 1
- Calder Mallet — saturated marimba: Round 2, Take 1
- Vela Ring — vibraphone: Round 2, Take 1
- Rook Ground — acoustic percussion: Round 2, Take 1
- Merrit Reed — clarinet: Round 2, Take 1
- Sela Air — flute: Round 2, Take 1

Noor's ostinato carries the track, with the climb fading so the C natural cracks the floor every second bar. Calder's dead-strokes and Vela's cut notes make the mallets a funk section, and the winds trade a two-and-one call-and-response in the pocket. Rook's walking backbeat in the Break and the fives under the Solo answer the review's request for harder drumming without crowding the ostinato. The band names the track Nimbus Pocket because the groove is a pocket and the C natural keeps opening a hole in it.

## Mastery

The Night Operator keeps the ostinato mono and centered, with the long root slightly louder than the climb. The linear drum pattern stays dry so no two attacks blur, and the marimba's dead-strokes stay 12 dB under the strikes. The Break keeps its full dynamic range. Targets −16 LUFS integrated, true peak at most −1.2 dBTP, 10 LU loudness range.

## Visuals

### Round 1

#### June Orbit

- Take 1: A file of orange paramecia swims left to right across the frame, each body rocking on the ostinato's root.
- Take 2: One paramecium spins in place at the centre of the frame.
- Take 3: Paramecia circle the edge of the frame.
- Picked by Lena Memory: Take 1 — a horizontal file is a groove you can see, one body per two-bar loop.

#### Lena Memory

- Take 1: Each paramecium's cilia leave a short cyan ripple behind it, row by row.
- Take 2: A crooked grid behind the file, its lines shifting on each snare ghost.
- Take 3: A trail of food vacuoles left where each body was.
- Picked by June Orbit: Take 1 — the cilia ripples follow the drum pattern exactly, one row per linear hit.

### Round 2

#### Lena Memory

- Take 1: Keeps the ripples and in the Break draws them walking along the file, one body later each bar, like Rook's backbeat.
- Take 2: Doubles the ripples in A3.
- Take 3: Makes the ripples stay for four bars.
- Picked by June Orbit: Take 1 — ripples walking with the backbeat make the Break's drumming visible.

#### June Orbit

- Take 1: Keeps the file and in the Solo a pink didinium hunter darts in from the right and swallows the last paramecium whole, its body swelling with it.
- Take 2: The file splits into two on the B section.
- Take 3: The file swims faster in A3.
- Picked by the group: Take 1 — a hunter swallowing its prey whole on the marimba solo is the violence the direction asks for, at the track's peak.

### Group decision

- June Orbit: Round 2, Take 1
- Lena Memory: Round 2, Take 1

June's file of paramecia makes the ostinato a line of bodies crossing the frame, and the didinium's attack in the Solo gives the track one shocking event. Lena's cilia ripples carry every drum hit, and the walking ripples in the Break make Rook's displaced backbeat something the eye can follow.

### Scene

- **Scene:** paramecia-pocket
- **Label:** PARAMECIA / POCKET
- **Palette:** background=#14001f, midground=#2d0a4e, primary=#ff6b35, secondary=#00c2d1, accent=#f6f930, highlight=#ff4fa3
- **Layers:** purple water, cilia ripples, paramecia file, hunter
- **Groups:** Noor Low / paramecium file, Calder Mallet / food vacuoles, Vela Ring / contractile stars, Rook Ground / cilia rows, Merrit Reed / didinium hunter, Sela Air / trichocyst darts
- **Axis:** horizontal
- **Picture:** A file of orange slipper-shaped paramecia swims left to right across a purple field, cyan ripples trailing from their cilia; in quiet passages the file drifts, the ripples are short and the contractile stars hold still.
- **Motion:** Full: the file rocks and advances on the ostinato, ripples walk along it in the Break, and in the Solo a pink didinium darts from the right and swallows the last body whole. Reduced: the file advances once per two bars and the hunter glides in without a lunge. Still: each score instant holds its exact file position and ripple shapes; bodies and ripples read by outline without color.

| Source | Visual behavior |
|---|---|
| Noor Low — centered sub-bass | Rocks the paramecium file on each long root; the C natural jolts the whole file up a step. |
| Calder Mallet — saturated marimba | Fills a food vacuole inside a body for each cell strike; dead-strokes shake them. |
| Vela Ring — vibraphone | Opens the contractile stars inside each body in the B section, each star as long as its note. |
| Rook Ground — acoustic percussion | Ripples one row of cilia per hit of the linear pattern; the walking backbeat walks the ripples. |
| Merrit Reed — clarinet | Moves the didinium hunter, nearer with each staccato pair until it strikes in the Solo. |
| Sela Air — flute | Fires a trichocyst dart from a paramecium on each answer; the glissando sends one falling. |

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
