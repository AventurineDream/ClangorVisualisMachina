# Updraft, Downpull

```toml
[track]
album = "A-04"
band = "B-04"
number = 5
title = "Updraft, Downpull"
slug = "updraft-downpull"
key = "E mixolydian"
meter = "9/8"
tempo = "1/8=264"
length = "3:09"  # from the form: 92 bars of 9/8 at 1/8=264 (188.2 s)
composers = ["Sela Air"]
side = "B"

[[credits]]
member = "Sela Air"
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

### Pass 1 — Sela Air

Wrote the album's first fast track, 9/8 grouped 2+2+2+3 at 1/8=264, in E mixolydian, because the review asked for higher tempos in the middle of the record. Head A is sixteen bars for flute, climbing out of the low register in its first line and reaching high E by bar 3, over E7sus and D/E, the funk vamp a neo-soul band would play in four.

### Pass 2 — Sela Air

Made the band's rub into a key change: the B section moves up a half step to F lydian, and the clarinet carries head B there. Every fourth bar of the A section already lands on Fmaj7#11, so the B section sounds like the dissonance has taken over the room, and the return to E sounds like falling back down.

### Pass 3 — Sela Air

Added a sixteen-bar flute Solo on the A changes and an eight-bar Drums section, four bars on E7sus and three with no chord, for Rook alone with the sub-bass. The Coda is four bars that stop on E7sus without the rub.

## Composition

### Form

| Section | Bars | Meter | Texture and intensity | Open space |
|---|---|---|---|---|
| Intro | 4 | 9/8 | percussion and sub-bass, mf | — |
| A1 | 16 | 9/8 | head A on flute, mallets comp, mf | — |
| A2 | 16 | 9/8 | head A on flute with vibraphone counterline, f | — |
| B | 12 | 9/8 | head B on clarinet in F lydian, mf | — |
| Solo | 16 | 9/8 | rhythm section on the A changes, f | flute solo over the A changes |
| Drums | 8 | 9/8 | percussion and sub-bass only, f | percussion solo over the sub-bass |
| A3 | 16 | 9/8 | head A full band, ff | — |
| Coda | 4 | 9/8 | sub-bass and percussion stop together, f | — |

### Harmony

```chords
Intro | E7sus | % | E7sus | Fmaj7#11 |
A1    | E7sus | D/E | E7sus | Fmaj7#11 |
      | E7sus | D/E | Bm11 | A13 |
      | E7sus | D/E | E7sus | Fmaj7#11 |
      | Cmaj9 | D13 | E7sus | Fmaj7#11 |
A2 = A1
B     | Fmaj7#11 | G13 | Fmaj7#11 | G13 |
      | Em11 | Am9 | Dm11 | G13 |
      | Bbmaj7#11 | Am11 | Gm11 | Fmaj7#11 |
Solo = A1
Drums | E7sus | % | % | % |
      | N.C. | N.C. | N.C. | Fmaj7#11 |
A3 = A1
Coda  | E7sus | Fmaj7#11 | E7sus | % |
```

E mixolydian, with D/E as the vamp's second chord. Fmaj7#11 is the half step above the tonic, and the B section turns it into a key: F lydian for twelve bars, returning to E through the same chord.

### Core rhythms

```rhythm
meter: 9/8 (2+2+2+3)  step: 1/8
low drum | X . . . x . X . . |
snare    | . . X . . . . o X |
shaker   | x o x o x o x o o |
sub      | X . . x . . X . . |
cell     | . x . . . x . . x |
```

At this tempo the bar is felt as four uneven beats, short-short-short-long. The snare lands on the second group and at the end of the long group, the sub-bass outlines the short groups, and the cell lands between them.

### Heads

```abc
X:1
T:Head A
M:9/8
L:1/8
K:E mixolydian
B2 e2 d2 B3 | A2 F2 E2 D3 | B2 e2 f2 g3 | =f2 e2 =c2 B3 |
B2 e2 d2 B3 | A2 F2 D2 E3 | d2 c2 B2 A3 | e2 c2 F3 z2 |
B2 e2 d2 B3 | A2 F2 E2 D3 | B2 e2 f2 g3 | =f2 e2 =c2 B3 |
=c2 e2 =g2 b3 | a2 f2 d2 B3 | e2 d2 B2 A3 | =f6 e3 |]
```

```abc
X:2
T:Head B
M:9/8
L:1/8
K:F lydian
F2 A2 B2 c3 | B2 A2 G2 E3 | F2 A2 c2 e3 | d2 B2 G2 F3 |
G2 B2 d2 e3 | c2 B2 A2 E3 | F2 A2 c2 G3 | F2 E2 D2 B,3 |
_B2 d2 e2 f3 | e2 d2 c2 A3 | _B2 A2 G2 F3 | E2 F2 A2 B3 |]
```

### Lyrics

None — instrumental.

## Recording

### Round 1

#### Noor Low — centered sub-bass

- Take 1: Roots on the first beat of each bar only.
- Take 2: The written figure across the three short groups, then nothing in the long group.
- Take 3: Fills the long group with a three-note walk.
- Picked by Calder Mallet: Take 2 — leaving the long group empty gives the bar its lift.

#### Calder Mallet — saturated marimba

- Take 1: Comps on the cell rhythm with two-note stabs.
- Take 2: Comps in steady eighths, accenting each group.
- Take 3: Comps with the cell rhythm, but plays the top note of each stab a half step sharp on the Fmaj7#11 bars.
- Picked by Vela Ring: Take 3 — the sharp top note on the rub bars stings like a bent string.

#### Vela Ring — vibraphone

- Take 1: A counterline in A2 of long notes, one per bar.
- Take 2: A counterline in A2 that moves only on the long group.
- Take 3: Doubles the flute an octave down.
- Picked by Rook Ground: Take 2 — moving on the long group lets the vibraphone mark the bar's lean.

#### Rook Ground — acoustic percussion

- Take 1: The written pattern, steady, with no change from Intro to Coda.
- Take 2: In the Drums section, overlays a pattern in fours on the frame drum against the 9/8, the two meeting again every four bars.
- Take 3: Plays the Drums section as rolls building to the return.
- Picked by Merrit Reed: Take 2 — fours against nine is fast and complicated and still comes home on the bar.

#### Merrit Reed — clarinet

- Take 1: Head B in the chalumeau register, legato.
- Take 2: Head B with every long note tongued twice.
- Take 3: Head B up an octave.
- Picked by Sela Air: Take 2 — the double-tonguing keeps the fast tempo inside the clarinet's long notes.

#### Sela Air — flute

- Take 1: Head A clean, then a Solo of quick three-note figures from the cell.
- Take 2: Head A with a flutter-tongue on every long note, then a Solo of long lines.
- Take 3: Head A with every phrase ending in a fall, then a Solo that climbs and falls in two-bar waves.
- Picked by Merrit Reed: Take 3 — the falls at the end of each phrase are the downpull under the updraft.

### Round 2

#### Sela Air — flute

- Take 1: Keeps the falls and the waves, and ends the Solo with a held high F over E7sus, the rub on top.
- Take 2: Plays the Solo an octave down.
- Take 3: Plays the Solo in rhythm with the cell.
- Picked by Merrit Reed: Take 1 — a held F over E at the top of the Solo is the whole track's tension in one note.

#### Merrit Reed — clarinet

- Take 1: Keeps the double-tonguing and answers the flute's falls in A3 with short rising notes.
- Take 2: Plays head B quieter, at pp, under the vibraphone's counterline.
- Take 3: Adds a low E pedal under head B.
- Picked by Rook Ground: Take 1 — the rising answers pull against the flute's falls.

#### Rook Ground — acoustic percussion

- Take 1: Keeps the fours against nine and in A3 adds cross-sticks on the off-beats of the long group.
- Take 2: Plays A3 at half time.
- Take 3: Plays only the shaker in A3.
- Picked by Vela Ring: Take 1 — the off-beat cross-sticks push A3 forward at the loudest point.

#### Vela Ring — vibraphone

- Take 1: Keeps the long-group counterline and plays the Coda's last E7sus as a single held chord.
- Take 2: Plays the counterline in A3 too.
- Take 3: Plays the counterline with hard mallets.
- Picked by Calder Mallet: Take 1 — a held chord at the end lets the hard stop ring.

#### Calder Mallet — saturated marimba

- Take 1: Keeps the stinging top notes and plays the cell alone in the Drums section's empty bars.
- Take 2: Doubles the comping in octaves.
- Take 3: Drops out of A3 so the head is carried by flute and percussion alone.
- Picked by Noor Low: Take 1 — the cell in the empty bars keeps the song in the room while the drums play.

#### Noor Low — centered sub-bass

- Take 1: Keeps the short groups and in the Drums section plays a single low E every four bars, on the bars where the frame drum lines up.
- Take 2: Walks in the Drums section.
- Take 3: Rests in the Drums section.
- Picked by the band: Take 1 — the E marks where Rook's fours and nines meet, so a listener can count the drum solo.

### Band decision

- Noor Low — centered sub-bass: Round 2, Take 1
- Calder Mallet — saturated marimba: Round 2, Take 1
- Vela Ring — vibraphone: Round 2, Take 1
- Rook Ground — acoustic percussion: Round 2, Take 1
- Merrit Reed — clarinet: Round 2, Take 1
- Sela Air — flute: Round 2, Take 1

The track is fast and still has room in it: Noor leaves every long group empty, Vela only moves there, and Calder's stinging top notes put the rub inside the comping. Rook's fours against nine make the Drums section the hardest drumming on the album so far, and Noor's low E every four bars lets a listener find the bar line. Sela's flute climbs in every phrase and falls at its end, and the held F over E at the top of the Solo is the track's peak. The band names it Updraft, Downpull for those rises and falls, and for the half-step key change that lifts the B section and drops it back.

## Mastery

The Night Operator keeps the flute forward and bright, the clarinet left, and the sub-bass mono. The fours-against-nine frame drum sits slightly right of the low drum so the two patterns can be told apart. The hard stop at the end is left unlimited. Targets −16 LUFS integrated, true peak at most −1.2 dBTP, 9 LU loudness range.

## Visuals

### Round 1

#### June Orbit

- Take 1: A swarm of green euglena swims upward toward a column of light, each body a spindle with an orange eyespot.
- Take 2: One euglena spins in circles.
- Take 3: Euglena swim down and away from the light.
- Picked by Lena Memory: Take 1 — a swarm rising toward light is the updraft, and the speed suits the tempo.

#### Lena Memory

- Take 1: Each flagellum leaves a whipping cyan trail behind its body.
- Take 2: The light column bends sideways on each sub-bass root.
- Take 3: A crooked grid falls downward behind the swarm.
- Picked by June Orbit: Take 3 — a grid falling while the swarm rises makes the picture pull both ways.

### Round 2

#### Lena Memory

- Take 1: Keeps the falling grid and speeds it up in the B section, so the swarm seems to rise faster.
- Take 2: Makes the grid rise instead.
- Take 3: Adds flagellum trails as well.
- Picked by June Orbit: Take 1 — a faster fall in F lydian makes the half-step lift feel like a jump.

#### June Orbit

- Take 1: Keeps the rising swarm and on each flute fall one euglena curls into a red cyst and sinks through the swarm.
- Take 2: The swarm reaches the light and scatters.
- Take 3: The swarm forms a ring.
- Picked by the group: Take 1 — a body curling and dropping on each fall is the downpull, and it happens many times, fast.

### Group decision

- June Orbit: Round 2, Take 1
- Lena Memory: Round 2, Take 1

June's swarm rises with the flute and Lena's grid falls behind it, so the picture moves both ways at once like the title. Each flute fall drops a cyst through the swarm, which makes the scene busy and dramatic without any light changing.

### Scene

- **Scene:** euglena-updraft
- **Label:** EUGLENA / UPDRAFT
- **Palette:** background=#001a23, midground=#31263e, primary=#9bf00b, secondary=#ff5e5b, accent=#00e5ff, highlight=#fff275
- **Layers:** falling grid, light column, euglena swarm, sinking cysts
- **Groups:** Noor Low / euglena swarm, Calder Mallet / eyespots, Vela Ring / light column, Rook Ground / flagellum whips, Merrit Reed / sinking cyst, Sela Air / updraft streams
- **Axis:** vertical
- **Picture:** A swarm of green euglena rises through a crooked plum-coloured grid toward a pale column of light at the top of the frame; in quiet passages the swarm hovers, the grid stops falling and the cysts rest at the bottom.
- **Motion:** Full: the swarm rises with each flute climb, the grid falls behind it, faster in the B section, and a cyst curls and sinks on every fall. Reduced: the swarm and grid move at half speed and cysts drop every second fall. Still: each score instant holds its exact swarm height, grid offset and cyst positions; shape and position read without color.

| Source | Visual behavior |
|---|---|
| Noor Low — centered sub-bass | Lifts the swarm one step on each short-group root; the low E in the Drums section settles it. |
| Calder Mallet — saturated marimba | Turns the eyespots toward the light for each stab; the sharp top notes twist them sideways. |
| Vela Ring — vibraphone | Widens the light column on each long-group note. |
| Rook Ground — acoustic percussion | Whips the flagella; the fours against nine whip half the swarm out of step. |
| Merrit Reed — clarinet | Moves the sinking cysts: each double-tongued note in head B shakes them, and each rising answer in A3 lifts one back a step. |
| Sela Air — flute | Draws the updraft streams the swarm rides; each fall drops a cyst through them. |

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
