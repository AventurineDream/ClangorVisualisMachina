# Lighter Than the Ground

```toml
[track]
album = "A-04"
band = "B-04"
number = 9
title = "Lighter Than the Ground"
slug = "lighter-than-the-ground"
key = "Gb major"
meter = "4/4"
tempo = "1/4=76"
length = "4:00"  # from the form: 76 bars of 4/4 at 1/4=76 (240.0 s)
composers = ["Vela Ring"]
side = "C"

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

Wrote the side's slow track after three fast ones: Gb major at 1/4=76, a neo-soul ballad that moves through the scale's minor chords, Abm11, Bbm11 and Ebm11, the way a Rhodes player walks a song down. Head A is sixteen bars for vibraphone, long notes on the chord's top voice, and the last bar of each A section is Gmaj7#11, a half step above the tonic.

### Pass 2 — Vela Ring

Wrote the B section a major third down in D major, entered through that same Gmaj7#11, which belongs to the new key, so the rub turns out to be a door. Head B is for low clarinet. Db7alt brings the band back to Gb.

### Pass 3 — Vela Ring

Gave the sixteen-bar Solo to the flute and clarinet together, improvising at the same time over the A changes, because the two winds have spent the album taking turns. The Coda is eight bars that alternate Gbmaj9 and Gmaj7#11 and end on Gbmaj9 for two bars.

## Composition

### Form

| Section | Bars | Meter | Texture and intensity | Open space |
|---|---|---|---|---|
| Intro | 4 | 4/4 | vibraphone alone, pp | — |
| A1 | 16 | 4/4 | head A on vibraphone, sub-bass and percussion enter, p | — |
| B1 | 8 | 4/4 | head B on low clarinet in D major, mp | — |
| Solo | 16 | 4/4 | mallets comp the A changes, mp to mf | flute and clarinet improvise together |
| A2 | 16 | 4/4 | head A full band, mf | — |
| B2 | 8 | 4/4 | head B on clarinet, flute above, mf | — |
| Coda | 8 | 4/4 | thinning to vibraphone, p to pp | — |

### Harmony

```chords
Intro | Gbmaj9 | Gmaj7#11 | Gbmaj9 | Gmaj7#11 |
A1    | Gbmaj9 | Abm11 | Bbm11 | Ebm11 |
      | Cbmaj7#11 | Bbm7 Eb7b9 | Abm11 | Db13 |
      | Gbmaj9 | Abm11 | Bbm11 | Ebm11 |
      | Cbmaj7#11 | Db13sus | Gbmaj9 | Gmaj7#11 |
B1    | Dmaj9 | E13 | C#m11 | F#m11 |
      | Bm11 | E13 | Gmaj7#11 | Db7alt |
Solo = A1
A2 = A1
B2 = B1
Coda  | Gbmaj9 | Gmaj7#11 | Gbmaj9 | Gmaj7#11 |
      | Cbmaj7#11 | % | Gbmaj9 | % |
```

Gb major, walking down and up through its minor seventh chords. Gmaj7#11 is the half-step rub above the tonic and also the IV chord of D major, so the B section, a major third down, is entered through the dissonance itself.

### Core rhythms

```rhythm
meter: 4/4  step: 1/16
low drum  | X . . . . . . x . . X . . . . . |
snare     | . . . . X . . . . o . . X . . . |
hand drum | . o . x . o . . x . o . . x o . |
shaker    | x . x o x . x o x . x o x . x o |
sub       | X . . . . . . x . . x . . . . . |
```

The feel is loose: the snare sits late, the shaker's sixteenths lean toward quintuplets, and the hand drum's ghosts are placed against the shaker rather than with it, so the groove sounds slightly drunk. The low drum and sub-bass share the push on the last sixteenth of beat two.

### Heads

```abc
X:1
T:Head A
M:4/4
L:1/8
K:Gb
B3 A G2 F2 | e4 d2 B2 | d3 =c B2 A2 | G6 z2 |
e3 f g2 B2 | d2 F2 =G2 _F2 | e3 d B2 c2 | B6 z2 |
B3 A G2 F2 | e4 d2 B2 | d3 =c B2 A2 | G6 z2 |
f3 e c2 B2 | G3 F E2 D2 | F4 A2 B2 | =G4 ^F2 ^c2 |]
```

```abc
X:2
T:Head B
M:4/4
L:1/8
K:D
F3 E D2 C2 | ^G3 F E2 C2 | E3 D C2 B,2 | A6 z2 |
d3 c B2 F2 | ^G3 B c2 d2 | B3 c d2 F2 | =F2 =A2 _D4 |]
```

### Lyrics

None — instrumental.

## Recording

### Round 1

#### Noor Low — centered sub-bass

- Take 1: Long roots, one per bar, entering on the downbeat.
- Take 2: The written push on the last sixteenth of beat two, roots otherwise held.
- Take 3: Roots played a sixteenth late every bar, behind the drums.
- Picked by Calder Mallet: Take 3 — sitting behind the drums gives the ballad its drunk lean.

#### Calder Mallet — saturated marimba

- Take 1: Comps the Solo with soft rolled chords.
- Take 2: Comps the Solo with the cell, Gb, Bb and Db, struck once per bar on the and of three.
- Take 3: Comps the Solo with dry chords on every beat.
- Picked by Vela Ring: Take 2 — one dry cell per bar leaves the two winds room to talk.

#### Vela Ring — vibraphone

- Take 1: Head A with the motor off and the pedal held through every bar.
- Take 2: Head A with the motor slow and the pedal lifted on every chord change.
- Take 3: Head A with hard mallets.
- Picked by Rook Ground: Take 2 — lifting the pedal on each change keeps the walking minor chords clear.

#### Rook Ground — acoustic percussion

- Take 1: The written groove, played tight.
- Take 2: The written groove with the snare a thirty-second late and the hand-drum ghosts in fives across each beat.
- Take 3: Brushes only, on the snare, with no hand drum or shaker.
- Picked by Merrit Reed: Take 2 — fives across the beat with a late snare is the neo-soul feel in this band's hands, and it is harder to play than it sounds.

#### Merrit Reed — clarinet

- Take 1: Head B low, every note full length.
- Take 2: Head B with a slow swell into each long note.
- Take 3: Head B an octave up.
- Picked by Sela Air: Take 2 — the swells make the clarinet sound like it is breathing in the new key.

#### Sela Air — flute

- Take 1: In the Solo, answers every clarinet phrase after it ends.
- Take 2: In the Solo, plays at the same time as the clarinet, a sixth above, moving when it holds.
- Take 3: In the Solo, plays only long notes.
- Picked by Merrit Reed: Take 2 — moving when the clarinet holds turns the two winds into one conversation instead of turns.

### Round 2

#### Sela Air — flute

- Take 1: Keeps the moving sixths and in B2 adds a high G natural over the Gmaj7#11 bar.
- Take 2: Plays B2 an octave lower.
- Take 3: Plays B2 with flutter-tongue on every long note, a rough edge over the clarinet.
- Picked by Merrit Reed: Take 1 — the high G names the door chord from above.

#### Merrit Reed — clarinet

- Take 1: Keeps the swells and in the Solo holds long low notes while the flute moves.
- Take 2: Plays the Solo in fast runs.
- Take 3: Plays the Solo in the altissimo register.
- Picked by Rook Ground: Take 1 — holding while the flute moves completes the idea from Round 1.

#### Rook Ground — acoustic percussion

- Take 1: Keeps the late snare and the fives, and drops to the hand drum alone for the Coda.
- Take 2: Plays the Coda with brushes.
- Take 3: Plays the Coda tight on the grid.
- Picked by Vela Ring: Take 1 — the hand drum alone lets the Coda thin out without stopping the lean.

#### Vela Ring — vibraphone

- Take 1: Keeps the lifted pedal and plays the Coda's last Gbmaj9 with the pedal held down until it fades.
- Take 2: Plays the Coda an octave higher.
- Take 3: Plays the Coda with the motor fast.
- Picked by Calder Mallet: Take 1 — after all the lifted pedals, one held chord makes the end feel weightless.

#### Calder Mallet — saturated marimba

- Take 1: Keeps the once-a-bar cell and plays it a half step up on every Gmaj7#11 bar.
- Take 2: Comps A2 as well, the cell struck on the and of three under the full band.
- Take 3: Sits out the Solo and only plays in A2.
- Picked by Noor Low: Take 1 — the cell moving up a half step makes the rub audible in the comping.

#### Noor Low — centered sub-bass

- Take 1: Keeps the late roots and plays nothing at all in the Coda's last two bars.
- Take 2: Plays the Coda on time.
- Take 3: Holds a Gb pedal through the Coda.
- Picked by the band: Take 1 — the floor leaving in the last two bars is the title, played.

### Band decision

- Noor Low — centered sub-bass: Round 2, Take 1
- Calder Mallet — saturated marimba: Round 2, Take 1
- Vela Ring — vibraphone: Round 2, Take 1
- Rook Ground — acoustic percussion: Round 2, Take 1
- Merrit Reed — clarinet: Round 2, Take 1
- Sela Air — flute: Round 2, Take 1

Noor's late roots and Rook's late snare and fives give the ballad its loose neo-soul lean, and Vela's lifted pedal keeps each chord in the walk clear. The Solo is the album's first time the two winds play together: Sela moves when Merrit holds. The rub becomes a door to D major, and Calder's cell climbs into it. At the end Noor leaves for two bars and the vibraphone's held chord floats with nothing under it. The band names the track Lighter Than the Ground for that ending.

## Mastery

The Night Operator keeps the vibraphone wide and its pedal releases audible, the winds left and right of centre in the Solo, and the sub-bass mono. The late snare is left late; nothing is quantized. The last two bars are allowed to drop in level with the bass gone. Targets −16 LUFS integrated, true peak at most −1.2 dBTP, 13 LU loudness range.

## Visuals

### Round 1

#### June Orbit

- Take 1: Two pink ciliates circle each other at the centre of the frame, one turn per four bars.
- Take 2: One ciliate orbits a fixed point.
- Take 3: The two ciliates chase each other across the frame.
- Picked by Lena Memory: Take 1 — two bodies circling each other is the love in the visual direction, and the slow orbit suits the ballad.

#### Lena Memory

- Take 1: Each ciliate leaves a blue orbit trace that fades over two bars.
- Take 2: A crooked grid behind them that wobbles with the late snare.
- Take 3: Small motes drift up through the frame.
- Picked by June Orbit: Take 1 — the two traces braid together, which shows the pair without drawing a line between them.

### Round 2

#### Lena Memory

- Take 1: Keeps the braided traces, and in the Solo the traces cross at every point where the flute moves and the clarinet holds.
- Take 2: Makes the traces thicker in the Solo.
- Take 3: Leaves the traces on screen for the whole track.
- Picked by June Orbit: Take 1 — crossings timed to the winds make the duet visible.

#### June Orbit

- Take 1: Keeps the circling pair and in the Solo they join, a bridge between them, exchanging beads of nucleus back and forth on the wind phrases.
- Take 2: The pair splits apart in the Coda.
- Take 3: The pair orbits faster in A2.
- Picked by the group: Take 1 — the pair joining during the duet is the most tender image the group has made, and it is big enough to fill the frame.

### Group decision

- June Orbit: Round 2, Take 1
- Lena Memory: Round 2, Take 1

June's pair of ciliates circles and joins during the wind duet, exchanging beads along a bridge as the flute and clarinet trade. Lena's braided traces remember the pair's path and cross where the winds do. The scene is slow, colourful and tender, and the joining is its big movement.

### Scene

- **Scene:** conjugation-light
- **Label:** CONJUGATION / LIGHT
- **Palette:** background=#10002b, midground=#5a189a, primary=#ff85a1, secondary=#48cae4, accent=#ffb703, highlight=#e0aaff
- **Layers:** violet field, orbit traces, paired ciliates, nucleus beads
- **Groups:** Noor Low / paired bodies, Calder Mallet / nucleus beads, Vela Ring / halo rings, Rook Ground / cilia fringe, Merrit Reed / exchange bridge, Sela Air / drifting motes
- **Axis:** orbital
- **Picture:** Two pink ciliates circle each other at the centre of a violet field, blue traces braiding behind them; in quiet passages they orbit slowly and the traces are short.
- **Motion:** Full: the pair orbits once per four bars, joins by a bridge in the Solo and trades amber beads along it, then separates and keeps circling. Reduced: one orbit per eight bars and the beads move only on phrase ends. Still: each score instant holds its exact orbit angle, traces and bead positions; outline and position read without color.

| Source | Visual behavior |
|---|---|
| Noor Low — centered sub-bass | Swells the paired bodies on each late root; with the bass gone at the end they rise. |
| Calder Mallet — saturated marimba | Places a nucleus bead for each cell strike, a half step of the orbit ahead on rub bars. |
| Vela Ring — vibraphone | Draws a halo ring round the pair for each head note, as wide as its ring. |
| Rook Ground — acoustic percussion | Ripples the cilia fringe; the fives make it ripple across the beat. |
| Merrit Reed — clarinet | Stretches the exchange bridge between the bodies on each swell and long note. |
| Sela Air — flute | Sends drifting motes along the bridge on each moving phrase. |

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
