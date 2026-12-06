# Every Step a Bell

```toml
[track]
album = "A-04"
band = "B-04"
number = 3
title = "Every Step a Bell"
slug = "every-step-a-bell"
key = "Ab lydian"
meter = "12/8"
tempo = "3/8=58"
length = "4:00"  # from the form: 58 bars of 12/8 at 3/8=58 (240.0 s)
composers = ["Vela Ring"]
side = "A"

[[credits]]
member = "Vela Ring"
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

### Pass 1 — Vela Ring

Wrote a slow 12/8 sway at 3/8=58 in Ab lydian, the shape a neo-soul ballad takes when the backbeat is on two and four of four dotted beats. Head A is eight bars for vibraphone, long values that let each note ring into the next, over Abmaj7#11, Bb9, Fm11 and Dbmaj9.

### Pass 2 — Vela Ring

Found the B section inside the tonic chord: the D natural that makes Ab lydian is the #11, so the B section moves the tonic to D, a tritone away, and gives head B to the clarinet in D lydian. A tritone is the furthest a key can go, which answers the review's call for tonal variation in a single step, and the D is already ringing when it arrives.

### Pass 3 — Vela Ring

Put the band's rub at each turnaround: every eighth bar of A lands on Amaj7#11, a half step above the tonic, before falling back. Added a sixteen-bar Solo for flute over the A changes twice and a six-bar Coda that ends on Abmaj7#11 held for two bars.

## Composition

### Form

| Section | Bars | Meter | Texture and intensity | Open space |
|---|---|---|---|---|
| Intro | 4 | 12/8 | vibraphone and brushes, pp | — |
| A1 | 8 | 12/8 | head A on vibraphone over sub-bass, mp | — |
| A2 | 8 | 12/8 | head A with marimba and clarinet answers, mp | — |
| B | 8 | 12/8 | head B on clarinet in D lydian, mf | — |
| Solo | 16 | 12/8 | vibraphone comps, percussion lifts, mf | flute solo over the A changes twice |
| A3 | 8 | 12/8 | head A full band, mf | — |
| Coda | 6 | 12/8 | vibraphone and sub-bass, p to pp | — |

### Harmony

```chords
Intro | Abmaj7#11 | Bb9 | Abmaj7#11 | Amaj7#11 |
A1    | Abmaj7#11 | Bb9 | Gm7b5 C7#9 | Fm11 |
      | Dbmaj9 | Bb9 | Eb13sus | Amaj7#11 |
A2 = A1
B     | Dmaj7#11 | E9 | Dmaj7#11 | E9 |
      | C#m11 | F#7b13 | Bm11 | Ebmaj7#11 |
Solo  | Abmaj7#11 | Bb9 | Gm7b5 C7#9 | Fm11 |
      | Dbmaj9 | Bb9 | Eb13sus | Amaj7#11 |
      | Abmaj7#11 | Bb9 | Gm7b5 C7#9 | Fm11 |
      | Dbmaj9 | Bb9 | Eb13sus | Amaj7#11 |
A3 = A1
Coda  | Abmaj7#11 | Bb9 | Abmaj7#11 | Amaj7#11 |
      | Abmaj7#11 | % |
```

Ab lydian, with Bb9 as the mode's bright II. Amaj7#11 is the rub a half step above the tonic, and it resolves down. The B section sits a tritone away in D lydian, entered through the D the tonic chord already holds; its last bar, Ebmaj7#11, is the way home, its A natural the same note as the rub chord's root.

### Core rhythms

```rhythm
meter: 12/8 (3+3+3+3)  step: 1/8
low drum | X . . . . . x . . . . . |
snare    | . . . X . . . . o X . o |
brushes  | x o o x o o x o o x o o |
sub      | X . . . . . X . . . . x |
vibes    | x . . . . . . . . x . . |
```

The backbeat is on the second and fourth dotted beats, laid back. The sub-bass pushes into each bar on the last eighth, and the vibraphone strikes on one and on the fourth beat so its ring covers the bar.

### Heads

```abc
X:1
T:Head A
M:12/8
L:1/8
K:Ab lydian
c3 d3 e6 | d3 c3 B6 | z3 _d3 =e3 _e3 | c6 B3 A3 |
f3 e3 c6 | d3 c3 A3 F3 | G3 A3 B3 c3 | =A6 ^G3 =E3 |]
```

```abc
X:2
T:Head B
M:12/8
L:1/8
K:D lydian
F3 G3 A6 | G3 F3 E3 D3 | F3 G3 c6 | B3 A3 F6 |
E3 G3 B6 | A3 =d3 c6 | d3 c3 B6 | _B3 =A3 =G6 |]
```

### Lyrics

None — instrumental.

## Recording

### Round 1

#### Noor Low — centered sub-bass

- Take 1: Whole-bar roots, each struck on one and left to decay.
- Take 2: The written push on the last eighth into each bar, with a short fifth on the third dotted beat.
- Take 3: Plays the B section's roots an octave up, so the tritone jump is heard in the bass first.
- Picked by Calder Mallet: Take 2 — the push into each bar gives the sway its lean.

#### Calder Mallet — saturated marimba

- Take 1: Rolled chord tones under A2, soft yarn mallets.
- Take 2: Three-note cell, Eb, G and D, struck once per bar on the last dotted beat in A2.
- Take 3: Doubles head A in A2.
- Picked by Vela Ring: Take 2 — one dry cell per bar against the ringing head keeps the marimba out of the vibraphone's sustain.

#### Vela Ring — vibraphone

- Take 1: Head A with the motor off and the pedal held for whole bars.
- Take 2: Head A with a slow motor and the pedal lifted on every rest.
- Take 3: Head A in octaves, the upper line ringing over the lower so the head sounds twice as wide.
- Picked by Rook Ground: Take 1 — whole-bar pedal makes each step of the melody ring like the title.

#### Rook Ground — acoustic percussion

- Take 1: Brushes and snare backbeat as written.
- Take 2: Brushes in the A sections, then in the Solo a hand-drum pattern of four against the three of each dotted beat.
- Take 3: Plays only the low drum.
- Picked by Merrit Reed: Take 2 — four against three under the flute lifts the Solo without a tempo change.

#### Merrit Reed — clarinet

- Take 1: Head B mid-register and plain.
- Take 2: Head B with the first note of every bar bent up from a half step below.
- Take 3: Answers head A in A2 with two-note calls and plays head B low.
- Picked by Sela Air: Take 3 — the calls in A2 prepare the clarinet's arrival in B, and the low register sounds the tritone as a drop.

#### Sela Air — flute

- Take 1: Solo in long breathy tones on the ninths.
- Take 2: Solo built from the head's three-note cell moved through each chord.
- Take 3: Solo in fast runs that climb over each four-bar line.
- Picked by Merrit Reed: Take 2 — building the solo from the cell keeps it in the band's language.

### Round 2

#### Sela Air — flute

- Take 1: Keeps the cell-built solo and ends it on a flutter-tongued A natural over the last Amaj7#11.
- Take 2: Plays the solo an octave lower.
- Take 3: Adds a second solo voice by singing through the flute.
- Picked by Merrit Reed: Take 1 — the flutter on the rub note sounds like the room trembling.

#### Merrit Reed — clarinet

- Take 1: Keeps the A2 calls and the low head B, adds a long low D under the B section's first bar.
- Take 2: Plays head B at pp.
- Take 3: Plays head B with heavy vibrato.
- Picked by Rook Ground: Take 1 — the long D announces the new tonic before the vibraphone confirms it.

#### Rook Ground — acoustic percussion

- Take 1: Keeps the Solo's four against three and plays a single rimshot on the A3 downbeat.
- Take 2: Plays four against three through the whole track.
- Take 3: Drops the backbeat in A3.
- Picked by Vela Ring: Take 1 — one rimshot marks the return without changing the sway.

#### Vela Ring — vibraphone

- Take 1: Keeps the held pedal and in the Coda lets the last Abmaj7#11 ring until it has gone.
- Take 2: Plays the Coda's last chord as a roll.
- Take 3: Strikes the Coda's last chord with hard mallets.
- Picked by Calder Mallet: Take 1 — the track should end at the speed of the bell.

#### Calder Mallet — saturated marimba

- Take 1: Keeps the once-a-bar cell and moves it a half step up on each Amaj7#11 bar.
- Take 2: Plays the cell twice a bar.
- Take 3: Sits out the Solo, leaving the flute over vibraphone, sub-bass and hand drums.
- Picked by Noor Low: Take 1 — the cell following the rub up a half step makes the dissonance move in two voices.

#### Noor Low — centered sub-bass

- Take 1: Keeps the push and the fifth, holds a low Ab under the Coda.
- Take 2: Plays the B section with a slide into each root.
- Take 3: Doubles the low drum on every backbeat.
- Picked by the band: Take 1 — a plain Ab under the last bell lets the ring do the ending.

### Band decision

- Noor Low — centered sub-bass: Round 2, Take 1
- Calder Mallet — saturated marimba: Round 2, Take 1
- Vela Ring — vibraphone: Round 1, Take 1
- Rook Ground — acoustic percussion: Round 2, Take 1
- Merrit Reed — clarinet: Round 2, Take 1
- Sela Air — flute: Round 2, Take 1

The band kept Vela's first-round take: the held pedal had already made every step of head A ring, and the Coda's extra decay in Round 2 was too long next to Noor's held Ab. Merrit's long D drops the clarinet into the tritone key before it plays a note of head B, Calder's cell climbs with each rub chord, and Sela's flutter on the A natural shakes the room once. The band names the track Every Step a Bell for the head itself: each note set down and left ringing.

## Mastery

The Night Operator keeps the vibraphone's sustain uncompressed and wide, the clarinet's low D centered beneath it in the B section, and the sub-bass mono. Rook's four-against-three hand drums sit behind the flute in the Solo. The Coda is allowed to decay into the room air. Targets −16 LUFS integrated, true peak at most −1.2 dBTP, 13 LU loudness range.

## Visuals

### Round 1

#### June Orbit

- Take 1: A green volvox colony rolls in a slow orbit around the centre of the frame, one turn per four bars.
- Take 2: The colony holds still while daughter colonies inside it orbit, one ring per vibraphone note.
- Take 3: Many small colonies bounce off each other.
- Picked by Lena Memory: Take 1 — a rolling colony on a slow orbit is the sway itself.

#### Lena Memory

- Take 1: The colony's path leaves a violet trace that fades over two bars.
- Take 2: Each flagellum leaves a short orange stroke for each marimba strike.
- Take 3: Draws a crooked slide grid that the colony rolls across.
- Picked by June Orbit: Take 1 — the trace makes the orbit visible as a shape you can remember.

### Round 2

#### Lena Memory

- Take 1: Keeps the violet orbit trace and on the B section draws a second orbit across the frame, a tritone of the circle away.
- Take 2: Thickens the trace in the Solo.
- Take 3: Lets the traces stay for the whole track.
- Picked by June Orbit: Take 1 — the opposite orbit draws the tritone as a place on the screen.

#### June Orbit

- Take 1: Keeps the orbit and in the Solo the colony splits open and releases daughter colonies on the flute's notes.
- Take 2: Spins the colony faster in A3.
- Take 3: Shrinks the colony in the Coda.
- Picked by the group: Take 1 — the colony giving birth on the solo is the tenderness in the visual direction's love and violence.

### Group decision

- June Orbit: Round 2, Take 1
- Lena Memory: Round 2, Take 1

June's rolling colony keeps the 12/8 sway in the picture, and the birth in the Solo gives it a climax that is gentle but large. Lena's orbit traces show where the music has been and draw the B section's tritone as the opposite side of the circle.

### Scene

- **Scene:** volvox-bells
- **Label:** VOLVOX / BELLS
- **Palette:** background=#011627, midground=#1b4965, primary=#56e39f, secondary=#c86bfa, accent=#ff9f1c, highlight=#f7f052
- **Layers:** deep water, orbit traces, colony, daughter colonies
- **Groups:** Noor Low / mother colony, Calder Mallet / flagella spokes, Vela Ring / daughter colonies, Rook Ground / roll ticks, Merrit Reed / drift current, Sela Air / spore spray
- **Axis:** orbital
- **Picture:** A green volvox colony, a sphere of dots with smaller spheres inside, rolls on a slow orbit around the centre of a deep blue field, a violet trace behind it; in quiet passages it rolls slowly and the trace is short.
- **Motion:** Full: the colony orbits once per four bars, jumps to the opposite orbit for the B section, and splits open in the Solo to release daughter colonies that roll away on their own orbits. Reduced: one orbit per eight bars, the daughters leave without spinning. Still: each score instant holds its exact orbit position and trace; outline and position read without color.

| Source | Visual behavior |
|---|---|
| Noor Low — centered sub-bass | Swells the mother colony on each push into the bar. |
| Calder Mallet — saturated marimba | Twitches the flagella spokes once per cell strike, a half step of the orbit early on each rub bar. |
| Vela Ring — vibraphone | Turns the daughter colonies inside the sphere, each turn as long as the note rings. |
| Rook Ground — acoustic percussion | Ticks the colony's roll on each backbeat; the four-against-three hand drums spin it unevenly in the Solo. |
| Merrit Reed — clarinet | Pushes a drift current across the frame during head B, bending the orbit's trace. |
| Sela Air — flute | Sprays spores from the opening colony on each solo note; the flutter makes them tremble. |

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
