# Cumulus, Waist-Deep

```toml
[track]
album = "A-04"
band = "B-04"
number = 1
title = "Cumulus, Waist-Deep"
slug = "cumulus-waist-deep"
key = "F dorian"
meter = "4/4"
tempo = "1/4=84"
length = "4:12"  # from the form: 88 bars of 4/4 at 1/4=84 (251.4 s)
composers = ["Calder Mallet"]
side = "A"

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

Wrote the opener as a slow neo-soul pocket at 1/4=84 in F dorian: the band's three-note cell, F, Ab and Eb with rests between them, set as head A over Fm11 and Bb13, the two chords every neo-soul vamp leans on. Head B goes to the low clarinet over Dbmaj9 and C7#9. The form is Intro, A1, B1, A2, a vibraphone Solo on the A changes, B2, A3 and an Outro.

### Pass 2 — Calder Mallet

Kept the band's dissonance inside the groove instead of on top of it: the fourth and eighth bars of head A now land on Gb, a half step over the tonic, and the chart answers it with Gbmaj7#11. The cell rubs a minor second against the floor twice in every eight bars and resolves down by step, so the pocket feels like stepping onto something that gives way.

### Pass 3 — Calder Mallet

Answered the direction's quicksand with the Outro: the vamp sinks a half step every two bars, Fm11 to Em11 to Ebm11 to Dm11, and stops on D minor, a key the album has not touched. A3 was cut to twelve bars so the head breaks off into the cell alone before the sinking starts.

## Composition

### Form

| Section | Bars | Meter | Texture and intensity | Open space |
|---|---|---|---|---|
| Intro | 4 | 4/4 | vibraphone and percussion alone, pp | — |
| A1 | 16 | 4/4 | head A twice on marimba over sub-bass, mp | — |
| B1 | 8 | 4/4 | head B on low clarinet, marimba out, mp | — |
| A2 | 16 | 4/4 | head A twice with flute answers, mf | — |
| Solo | 16 | 4/4 | sub-bass and percussion under the A changes, mf | vibraphone solo over the A changes |
| B2 | 8 | 4/4 | head B on clarinet with vibraphone, mf | — |
| A3 | 12 | 4/4 | head A once, then the cell alone, f to mp | — |
| Outro | 8 | 4/4 | the vamp sinking a half step every two bars, pp | flute and clarinet improvise over the sinking vamp |

### Harmony

```chords
Intro | Fm11 | Bb13 | Fm11 | Gbmaj7#11 |
A1    | Fm11 | Bb13 | Fm11 | Gbmaj7#11 |
      | Abmaj9 | Gm7 C7b9 | Fm11 | Gbmaj7#11 |
      | Fm11 | Bb13 | Dbmaj9 | Cm9 |
      | Bbm9 | Eb13 | Abmaj9 | Gbmaj7#11 |
B1    | Dbmaj9 | C7#9 | Bbm9 | Ebm9 Ab13 |
      | Dbmaj9 | C7#9 | Gbmaj7#11 | C7b9 |
A2 = A1
Solo = A1
B2 = B1
A3    | Fm11 | Bb13 | Fm11 | Gbmaj7#11 |
      | Abmaj9 | Gm7 C7b9 | Fm11 | Gbmaj7#11 |
      | Fm11 | % | Gbmaj7#11 | % |
Outro | Fm11 | % | Em11 | % |
      | Ebm11 | % | Dm11 | % |
```

F dorian, with the D natural of Bb13 as the mode's colour. Gbmaj7#11 is the band's signature rub: a major seventh chord a half step above the tonic, its root grinding against the F the floor has just left, and it always falls back to Fm11 or to the next phrase. The Outro is parallel motion, every chord tone sinking together.

### Core rhythms

```rhythm
meter: 4/4  step: 1/16
low drum | X . . . . . . x . . X . . . . . |
snare    | . . . . X . . o . o . . X . . o |
shaker   | x o x o x o x o x o x o x o x o |
sub      | X . . . . . . x . . X . . . . . |
cell     | . . x . . . x . . . . . . . x . |
```

Sixteenths are swung a little and everything sits behind the beat. The sub-bass shares the low drum's push into beat three, the snare's ghost notes fill the space before each backbeat, and the cell's three strikes land off the beat so they never line up with the drum.

### Heads

```abc
X:1
T:Head A
M:4/4
L:1/8
K:F dorian
z F z A z2 e2 | d c z B- B4 | z F z A z2 _g2 | f e c A- A4 |
z c z e z2 g2 | f e z d c2 B2 | z F z A z c z _G | F8 |]
```

```abc
X:2
T:Head B
M:4/4
L:1/8
K:F dorian
A,4 F,2 z2 | =E,3 _E, z2 C,2 | F,2 A,2 _D4 | _G,2 B,2 C3 z |
A,4 F,2 z2 | =E,3 _E, z2 C,2 | _G,2 B,2 C4 | =E,2 _D2 C4 |]
```

### Lyrics

None — instrumental.

## Recording

### Round 1

#### Noor Low — centered sub-bass

- Take 1: One long F under each Fm11 bar and a Bb under each Bb13, entering exactly on the downbeat.
- Take 2: Follows the written push, a short root on one and a second strike on the and of two, with the Gb bars left to the marimba alone.
- Take 3: Slides up into every root from a fourth below, a wet glide that softens the attack of each bar.
- Picked by Calder Mallet: Take 2 — the push into beat three is the pocket, and leaving the Gb bars empty lets the rub ring on its own.

#### Calder Mallet — saturated marimba

- Take 1: Head A as written, dead dry, every rest a hole.
- Take 2: Head A with a dead-stroke ghost note before each cell strike, like a clav player muting the string.
- Take 3: Rolls the long notes in bars 2 and 4 instead of letting them clip.
- Picked by Vela Ring: Take 2 — the muted ghost before each strike makes the marimba funky without adding a single pitch.

#### Vela Ring — vibraphone

- Take 1: Intro alone with the motor off, Fm11 voiced as fourths and left to ring for two bars.
- Take 2: Intro and Solo with the motor slow, the Solo built from two-note shapes that slide down by half steps.
- Take 3: Solo in fast sixteenth runs across the whole range.
- Picked by Rook Ground: Take 2 — the sliding two-note shapes answer the head's rub with the same half step, and the solo still breathes.

#### Rook Ground — acoustic percussion

- Take 1: Low drum and snare as written with shaker sixteenths, nothing else.
- Take 2: Adds a second snare voice of ghost notes in a five-over-four pattern through A2, landing back together on each bar line.
- Take 3: Plays brushes on the snare and leaves the shaker out.
- Picked by Merrit Reed: Take 2 — the five-over-four ghosts make the drums feel like they are slipping, which is the quicksand the direction asks for.

#### Merrit Reed — clarinet

- Take 1: Head B in the chalumeau register, every note held full length.
- Take 2: Head B with each long note released early and a breath left before the next.
- Take 3: Head B an octave higher, bright and close to the flute's range.
- Picked by Sela Air: Take 2 — the early releases leave room for the vibraphone to ring under the clarinet in B2.

#### Sela Air — flute

- Take 1: Answers head A in A2 with one breathy note after each Gb, a minor second above it.
- Take 2: Answers with a falling three-note figure in every other bar.
- Take 3: Plays a sustained high C through all of A2.
- Picked by Merrit Reed: Take 1 — one breathy note on top of the rub makes the dissonance a chord instead of a mistake.

### Round 2

#### Sela Air — flute

- Take 1: Keeps the A2 answers and improvises in the Outro by bending each note down a quarter tone as the vamp sinks.
- Take 2: Doubles the clarinet in the Outro at the octave.
- Take 3: Leaves the Outro to the clarinet and plays nothing after A2.
- Picked by Merrit Reed: Take 1 — the bent notes sink with the chords, so the flute is inside the quicksand rather than above it.

#### Merrit Reed — clarinet

- Take 1: Keeps the early releases and adds growled low Fs in the Outro, one per chord.
- Take 2: Plays a running line under the flute in the Outro.
- Take 3: Plays the Outro one chord ahead, so it is always a half step above the band.
- Picked by Rook Ground: Take 1 — one growl per chord gives the sinking vamp a floor to sink past.

#### Rook Ground — acoustic percussion

- Take 1: Keeps the five-over-four ghosts and drops the shaker in the Outro, so only the low drum and snare sink.
- Take 2: Doubles the low drum on every sixteenth push.
- Take 3: Plays a fill at the end of every A section.
- Picked by Vela Ring: Take 1 — dropping the shaker thins the Outro at the moment the chords start falling.

#### Vela Ring — vibraphone

- Take 1: Keeps the sliding solo and holds the pedal down through the whole Outro, so every sinking chord blurs into the last.
- Take 2: Plays the solo an octave lower.
- Take 3: Uses hard mallets for the Intro.
- Picked by Calder Mallet: Take 1 — the held pedal makes the Outro smear downwards like a cloud losing its edge.

#### Calder Mallet — saturated marimba

- Take 1: Keeps the ghosted head and in A3 bars 9–12 plays only the cell, each strike a little later than the last.
- Take 2: Plays the cell in octaves through A3.
- Take 3: Leaves A3 bars 9–12 empty.
- Picked by Noor Low: Take 1 — each strike arriving later is the head sinking before the chords do.

#### Noor Low — centered sub-bass

- Take 1: Keeps the push and follows the Outro down by half steps, holding each root for both bars.
- Take 2: Keeps the push and stays on F through the whole Outro as a pedal.
- Take 3: Drops out for the Outro.
- Picked by the band: Take 2 — an F pedal under the sinking chords keeps a minor second rubbing against the floor at every step down, the band's dissonance held in place.

### Band decision

- Noor Low — centered sub-bass: Round 2, Take 2
- Calder Mallet — saturated marimba: Round 2, Take 1
- Vela Ring — vibraphone: Round 2, Take 1
- Rook Ground — acoustic percussion: Round 1, Take 2
- Merrit Reed — clarinet: Round 2, Take 1
- Sela Air — flute: Round 2, Take 1

The groove comes from three small things: Noor's push into beat three, Calder's muted ghost before each strike and Rook's five-over-four snare ghosts, which slip against the pocket without breaking it. The band kept Rook's first-round take because the shaker drop in Round 2 made the Outro too bare once Noor's F pedal held the floor. Over that pedal the sinking chords rub a half step, then a whole step, then a minor third against F, so the dissonance grows as the ground gives. The band names the track Cumulus, Waist-Deep for that Outro: the band standing in something soft and already halfway under.

## Mastery

The Night Operator keeps Noor Low's F pedal mono and centered below 100 Hz and lets the Outro's falling chords smear in the vibraphone's held pedal without compression. The marimba's ghost notes stay audible at about 14 dB under the strikes, the five-over-four snare ghosts sit just behind the shaker, and the track targets −16 LUFS integrated, true peak at most −1.2 dBTP, 11 LU loudness range.

## Visuals

### Round 1

#### June Orbit

- Take 1: One large magenta amoeba sits on a slide grid, its body swelling on each sub-bass root and its edge orbiting slowly.
- Take 2: Three amoebae circle one yellow food glob, each step of the orbit set by a cell strike.
- Take 3: A field of small cells drifting left to right, nothing touching.
- Picked by Lena Memory: Take 2 — three hunters around one meal is the drama the direction asks for, and the orbit steps with the cell.

#### Lena Memory

- Take 1: Draws the slide's counting grid crooked, its lines bending under the sub-bass.
- Take 2: Each pseudopod leaves a teal trail as it reaches, the trail fading over the length of a clarinet note.
- Take 3: Draws a membrane outline that stays where each amoeba was.
- Picked by June Orbit: Take 2 — the trails let the eye follow every reach after it has happened.

### Round 2

#### Lena Memory

- Take 1: Keeps the reaching trails and bends the counting grid down a little more with each sinking Outro chord.
- Take 2: Doubles every trail, so each reach leaves two parallel teal lines.
- Take 3: Removes the counting grid and lets the trails float on black.
- Picked by June Orbit: Take 1 — the grid sinking with the chords shows the ground giving way.

#### June Orbit

- Take 1: Keeps the three hunters and lets one engulf the glob in A3, the glob shrinking inside its body for the rest of the track.
- Take 2: The hunters fight and split into six.
- Take 3: The hunters orbit faster each section.
- Picked by the group: Take 1 — one engulfing, held for the whole ending, is a single dramatic event the picture can keep.

### Group decision

- June Orbit: Round 2, Take 1
- Lena Memory: Round 2, Take 1

June's three hunters give the picture a stake, and the A3 engulfing lands when the head breaks off into the cell alone. Lena's trails remember every reach, and the grid sinking under the Outro makes the quicksand visible without one light changing.

### Scene

- **Scene:** amoeba-noon
- **Label:** AMOEBA / NOON
- **Palette:** background=#0d0221, midground=#3a0ca3, primary=#ff3c8e, secondary=#2ec4b6, accent=#ffd23f, highlight=#c6ff4d
- **Layers:** counting grid, amoebae, food glob, trails
- **Groups:** Noor Low / amoeba mass, Calder Mallet / food glob, Vela Ring / vacuole rings, Rook Ground / cilia ticks, Merrit Reed / pseudopod reach, Sela Air / bubble drift
- **Axis:** diagonal
- **Picture:** Three magenta amoebae circle a yellow food glob on a crooked indigo counting grid, placed on a diagonal from lower left to upper right; in quiet passages the hunters hold their orbit, the trails are short and the grid lies flat.
- **Motion:** Full: the hunters step around the glob on each cell strike and lunge along the diagonal in the Solo; one engulfs the glob in A3 and the grid sinks with each Outro chord. Reduced: steps and lunges at half distance, the grid sinks in two moves. Still: the frame for each score instant is held exactly; position and outline carry every event without color.

| Source | Visual behavior |
|---|---|
| Noor Low — centered sub-bass | Swells the amoeba bodies on each root and holds them full under the Outro's F pedal. |
| Calder Mallet — saturated marimba | Steps the hunters around the glob, one step per cell strike; ghost notes twitch their edges. |
| Vela Ring — vibraphone | Opens vacuole rings inside the hunters, each ring as wide as the note rings long. |
| Rook Ground — acoustic percussion | Ticks the cilia along each body; the five-over-four ghosts ripple them out of step. |
| Merrit Reed — clarinet | Reaches a pseudopod along the diagonal for each note of head B, leaving a teal trail. |
| Sela Air — flute | Releases a bubble from the glob on each answer, drifting up and sinking in the Outro. |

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
