# Clear Sky, Slack Line

```toml
[track]
album = "A-01"
band = "B-06"
number = 2
title = "Clear Sky, Slack Line"
slug = "clear-sky-slack-line"
key = "F major"
meter = "4/4"
tempo = "1/4=108"
length = "4:04"
composers = ["Juniper Pell"]
side = "A"

[[credits]]
member = "Juniper Pell"
part = "composition"
model = "anthropic/claude-opus-5-5"

[[credits]]
member = "Ossie Crane"
part = "snare drum"
model = "anthropic/claude-opus-5-5"

[[credits]]
member = "Dorrie Mudd"
part = "double bass"
model = "anthropic/claude-opus-5-5"

[[credits]]
member = "Marlo Fennick"
part = "acoustic guitar"
model = "anthropic/claude-opus-5-5"

[[credits]]
member = "Rook Halliday"
part = "banjo"
model = "anthropic/claude-opus-5-5"

[[credits]]
member = "Juniper Pell"
part = "piano"
model = "anthropic/claude-opus-5-5"

[[credits]]
member = "Dorrie Mudd"
part = "mastering"
model = "anthropic/claude-opus-5-5"

[[credits]]
member = "Bevel Marsh"
part = "visuals"
model = "anthropic/claude-opus-5-5"

[[credits]]
member = "Lumen Teasel"
part = "visuals"
model = "anthropic/claude-opus-5-5"

[[credits]]
member = "Pip Ferrule"
part = "visuals"
model = "anthropic/claude-opus-5-5"
```

## Composition passes

### Pass 1 — Juniper Pell

Writes a bebop piano head in F with a ii-V turn every second bar, meant to sound like waiting for a bite.

### Pass 2 — Juniper Pell

Adds the bridge through D7 and G7, then sets a 32-bar piano chorus and a 16-bar guitar solo.

## Composition

### Form

| Section | Bars | Meter | Texture and intensity | Open space |
|---|---|---|---|---|
| Intro | 4 | 4/4 | piano shells and brushes, bass from bar 3, p | — |
| A1 | 8 | 4/4 | piano head over a two-beat, mp | — |
| A2 | 8 | 4/4 | piano head, banjo chops join, mp | — |
| B1 | 8 | 4/4 | piano bridge, bass walks, mf | — |
| A3 | 8 | 4/4 | piano head, mf | — |
| Solo1 | 32 | 4/4 | rhythm section, mp | piano solo over one full chorus |
| Solo2 | 16 | 4/4 | rhythm section, mp | guitar solo over two A sections |
| B2 | 8 | 4/4 | piano bridge, mf | — |
| A4 | 8 | 4/4 | piano and guitar head in octaves, mf | — |
| Coda | 8 | 4/4 | turnaround tag, receding, mp | — |
| Release | 4s | free | final Fmaj7 rings, pp | the last chord is left to ring |

### Harmony

```chords
Intro | Gm7 C7 | Am7 D7 | Gm7 | C7 |
A1    | Fmaj7 | Bb7 | Am7 | Abdim7 |
      | Gm7 | C7 | Fmaj7 D7 | Gm7 C7 |
A2    | Fmaj7 | Bb7 | Am7 | Abdim7 |
      | Gm7 | C7 | Fmaj7 D7 | Gm7 C7 |
B1    | Cm7 | F7 | Bbmaj7 | Bbmaj7 |
      | Dm7 | G7 | Gm7 | C7 |
A3    | Fmaj7 | Bb7 | Am7 | Abdim7 |
      | Gm7 | C7 | Fmaj7 D7 | Gm7 C7 |
Solo1 | Fmaj7 | Bb7 | Am7 | Abdim7 |
      | Gm7 | C7 | Fmaj7 D7 | Gm7 C7 |
      | Fmaj7 | Bb7 | Am7 | Abdim7 |
      | Gm7 | C7 | Fmaj7 D7 | Gm7 C7 |
      | Cm7 | F7 | Bbmaj7 | Bbmaj7 |
      | Dm7 | G7 | Gm7 | C7 |
      | Fmaj7 | Bb7 | Am7 | Abdim7 |
      | Gm7 | C7 | Fmaj7 D7 | Gm7 C7 |
Solo2 | Fmaj7 | Bb7 | Am7 | Abdim7 |
      | Gm7 | C7 | Fmaj7 D7 | Gm7 C7 |
      | Fmaj7 | Bb7 | Am7 | Abdim7 |
      | Gm7 | C7 | Fmaj7 D7 | Gm7 C7 |
B2    | Cm7 | F7 | Bbmaj7 | Bbmaj7 |
      | Dm7 | G7 | Gm7 | C7 |
A4    | Fmaj7 | Bb7 | Am7 | Abdim7 |
      | Gm7 | C7 | Fmaj7 D7 | Gm7 C7 |
Coda  | Gm7 | C7 | Am7 | D7 |
      | Gm7 | C7 | Fmaj7 | Fmaj7 |
```

F major. The A section drops to Bb7 in bar 2 and slides through Abdim7 to Gm7; the bridge moves to Bb through Cm7 and F7 and returns by G7 and C7.

### Core rhythms

```rhythm
meter: 4/4  step: 1/8
brush sweep | x - - - x - - - |
brush tap   | . . X . . . X . |
guitar      | x . X . x . X . |
double bass | X . x . X . x . |
```

Swung eighths. Brushes sweep a half-bar circle and tap two and four; the guitar chops all four beats with short accents on two and four, and the double bass walks quarters once the bridge arrives.

### Heads

```abc
X:1
T:Head A
M:4/4
L:1/8
K:F
c3 A F2 E F | _A3 F D2 z2 | E2 G2 c2 e2 | d4 =B2 z2 |
B,2 D2 F2 A2 | G2 E2 B,2 z2 | A2 c2 ^F2 A2 | G2 B A G E z2 |]
```

```abc
X:2
T:Head B
M:4/4
L:1/8
K:F
g2 _e2 c2 B2 | A2 c2 _e2 c2 | d6 c2 | B4 z4 |
f2 d2 A2 c2 | =B2 d2 f2 g2 | f2 d2 B2 G2 | E2 G2 B2 z2 |]
```

### Lyrics

None — instrumental.

## Recording

### Round 1

#### Ossie Crane — snare drum

- Take 1: Sweeps and taps with an occasional ghost on the off-beat
- Take 2: One long sweep per bar
- Take 3: A brush sweep on each half bar with a light tap on two and four
- Picked by Dorrie Mudd: Take 3 — it whispers rather than ticks

#### Dorrie Mudd — double bass

- Take 1: A walking line in quarters
- Take 2: A two-beat of roots and fifths
- Take 3: A root on one of each bar
- Picked by Marlo Fennick: Take 1 — the line walks the changes clearly

#### Marlo Fennick — acoustic guitar

- Take 1: A waltz pick, a bass note on one and two light strums; states the head in A4; solos over Solo2 (16 bars)
- Take 2: A swing pompe, a ringing strum on one and three and a muted chop on two and four; states the head in A4; solos over Solo2 (16 bars)
- Take 3: Boom-chick, alternating bass notes on one and three and a strum on two and four; states the head in A4; solos over Solo2 (16 bars)
- Picked by Rook Halliday: Take 2 — it gives the time a soft floor

#### Rook Halliday — banjo

- Take 1: Forward rolls in straight eighths with the fifth-string drone on top
- Take 2: A soft roll that circles the chord and the drone
- Take 3: Short muted chord chops on every beat, harder on two and four
- Picked by Juniper Pell: Take 3 — the melody still sits on top

#### Juniper Pell — piano

- Take 1: Two-note shells with sparse right-hand stabs placed off the beat; states the head in A1, A2, B1, A3, B2, A4; solos over Solo1 (32 bars)
- Take 2: A stride left hand, a low bass note on one and three and a short shell chord on two and four; states the head in A1, A2, B1, A3, B2, A4; solos over Solo1 (32 bars)
- Take 3: A waltz left hand, a low root on one and close chords on two and three; states the head in A1, A2, B1, A3, B2, A4; solos over Solo1 (32 bars)
- Picked by the band: Take 1 — it leaves the strings their room

### Round 2

#### Juniper Pell — piano

- Take 1: Two-note shells with sparse right-hand stabs placed off the beat with the right hand doubled in octaves
- Take 2: Two-note shells with sparse right-hand stabs placed off the beat with block chords on every beat
- Take 3: Two-note shells with sparse right-hand stabs placed off the beat with the stabs moving among a few placements so the comp never settles
- Picked by Rook Halliday: Take 3 — the right hand sings without crowding

#### Rook Halliday — banjo

- Take 1: Short muted chord chops on every beat, harder on two and four without the drone string
- Take 2: Short muted chord chops on every beat, harder on two and four with the chops clipped short
- Take 3: Short muted chord chops on every beat, harder on two and four capoed two frets up, brighter and thinner
- Picked by Marlo Fennick: Take 2 — the drone keeps the picture steady

#### Marlo Fennick — acoustic guitar

- Take 1: A swing pompe, a ringing strum on one and three and a muted chop on two and four with a ghosted upstroke just before each chop
- Take 2: A swing pompe, a ringing strum on one and three and a muted chop on two and four with a flatpicked bass run between every chord
- Take 3: A swing pompe, a ringing strum on one and three and a muted chop on two and four strummed on every eighth
- Picked by Dorrie Mudd: Take 1 — the solo answers the head

#### Dorrie Mudd — double bass

- Take 1: A walking line in quarters bowed instead of plucked
- Take 2: A walking line in quarters an octave higher all the way through
- Take 3: A walking line in quarters with a chromatic approach note into every change
- Picked by Ossie Crane: Take 3 — it holds the floor still

#### Ossie Crane — snare drum

- Take 1: A brush sweep on each half bar with a light tap on two and four with a rim click on every four
- Take 2: A brush sweep on each half bar with a light tap on two and four with the taps barely there under the sweep
- Take 3: A brush sweep on each half bar with a light tap on two and four with sticks instead of brushes
- Picked by the band: Take 2 — the sweep stays a texture

### Band decision

- Ossie Crane — snare drum: Round 2, Take 2
- Dorrie Mudd — double bass: Round 2, Take 3
- Marlo Fennick — acoustic guitar: Round 2, Take 1
- Rook Halliday — banjo: Round 2, Take 2
- Juniper Pell — piano: Round 2, Take 3

Juniper Pell's shells and Marlo Fennick's pompe meet in the middle of the beat, Dorrie Mudd's two-beat turns into a walk at the bridge, and Ossie Crane's sweep keeps the whole cue soft enough to sit under dialogue.

## Mastery

Dorrie Mudd mastered for a quiet midday: the brushes stay a texture, the piano right hand sits forward of the guitar, and the Fmaj7 tail is left at a natural decay rather than lifted.

## Visuals

### Round 1

#### Bevel Marsh

- Take 1: Beveled windows travel up or down the frame, title bars without words
- Take 2: Windows hold still and only their focus moves
- Take 3: Windows travel up or down the frame twice as fast, cascading
- Picked by Lumen Teasel: Take 1 — the drift reads as the cue's direction

#### Lumen Teasel

- Take 1: A 8-fold mirrored tiling that turns slowly behind the glass
- Take 2: A 8-fold tiling with lightness pulsing to the beat
- Take 3: A plain gradient with no tiling
- Picked by Pip Ferrule: Take 1 — hue travels while lightness holds

#### Pip Ferrule

- Take 1: Clasp on the raft with a jumping fish, the sun and the trotline
- Take 2: Clasp alone on empty water
- Take 3: Clasp walking the shore with a jumping fish, the sun and the trotline
- Picked by the group: Take 1 — the story shows where Clasp is

### Round 2

#### Pip Ferrule

- Take 1: Clasp's whiskers fan with the banjo and the tail sways with the guitar
- Take 2: Clasp's whole body bounces on every note
- Take 3: Clasp holds still and only the water moves
- Picked by Lumen Teasel: Take 1 — the figure answers the strings without jitter

#### Lumen Teasel

- Take 1: The tiling turns a few degrees with piano phrases and breathes in hue
- Take 2: The tiling flips on every chord change
- Take 3: The tiling frozen at one angle
- Picked by Bevel Marsh: Take 1 — the turn is slow enough to watch

#### Bevel Marsh

- Take 1: Window focus passes to the next window every sixteen beats, eased over four
- Take 2: Every window focused at once
- Take 3: Focus jumps on every beat
- Picked by the group: Take 1 — one focused window at a time is calm

### Group decision

- Bevel Marsh: Round 2, Take 1
- Lumen Teasel: Round 2, Take 1
- Pip Ferrule: Round 2, Take 1

The group kept every round 2 first take: Clasp waits on a slack line under a clear sky, the windows travel up or down the frame, and nothing in the frame flashes or follows loudness.

### Scene

- **Scene:** clear-sky-slack-line
- **Label:** CLEAR SKY, SLACK LINE
- **Palette:** background=#1d5a6a, midground=#5d8f96, primary=#d8cfb4, secondary=#1f3a80, accent=#7a6ad6, highlight=#c8e05a
- **Layers:** Lumen Teasel's mirrored wallpaper and the lake, Bevel Marsh's windows and icons, Pip Ferrule's single-line figures
- **Groups:** Juniper Pell / window tilt, Rook Halliday / whiskers and bobbers, Marlo Fennick / tail and line, Tansy Burl / icon hops, Ossie Crane / hourglass turn, Dorrie Mudd / lake swell
- **Axis:** vertical
- **Picture:** High noon under a clear sky: windows rise from the lake like cumulus while Clasp waits, the line slack across still water and a high sun at the right.
- **Motion:** Full motion drifts the windows, tiling, ripples and figures in picture time; reduced motion slows the same drift and calms the score bends; still holds one composed frame with no score influence, and the beveled silhouettes read without color.

| Source | Visual behavior |
|---|---|
| Juniper Pell (piano) | windows tilt and lift a little and the tiling turns a few degrees |
| Rook Halliday (banjo) | Clasp's whiskers fan, bobbers ride higher and petal rings tighten |
| Marlo Fennick (acoustic guitar) | Clasp's hooked tail sways and the trotline sags |
| Tansy Burl (washboard) | desktop icons hop and toad throats and flames sway |
| Ossie Crane (cajon, snare drum) | the hourglass cursor leans as it turns |
| Dorrie Mudd (double bass) | the lake swells, ripples deepen and the raft rocks |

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
