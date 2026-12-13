# Hailstone Engine

```toml
[track]
album = "A-04"
band = "B-04"
number = 6
title = "Hailstone Engine"
slug = "hailstone-engine"
key = "G minor"
meter = "7/8"
tempo = "1/8=252"
length = "3:07"  # from the form: 112 bars of 7/8 at 1/8=252 (186.7 s)
composers = ["Rook Ground"]
side = "B"

[[credits]]
member = "Rook Ground"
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

### Pass 1 — Rook Ground

Wrote the drums first, as the review asked: a sixteenth-note pattern in 7/8 grouped 2+2+3 at 1/8=252, low drum and rim never on the same sixteenth, and a snare backbeat on the second group and at the end of the long one. The track opens with four bars of percussion and no chord.

### Pass 2 — Rook Ground

Wrote head A for marimba over it: sixteen bars in G minor, the cell G, Bb and D in its first bar, with the band's rub on Abmaj7#11, a half step above the tonic, for two bars in every eight. Head B goes to the flute in E dorian, a minor third below, over Em11 and A13, eight bars played twice, the second time with its last two bars held over the turnaround back to G.

### Pass 3 — Rook Ground

Gave the percussion its own sixteen-bar Feature: twelve bars on two chords and three with no chord at all, then D7alt to bring the band back. Made the Coda eight bars that alternate Gm11 and Abmaj7#11, ending on G minor.

## Composition

### Form

| Section | Bars | Meter | Texture and intensity | Open space |
|---|---|---|---|---|
| Intro | 8 | 7/8 | percussion alone, then sub-bass, mf | — |
| A1 | 16 | 7/8 | head A on marimba, f | — |
| B1 | 16 | 7/8 | head B twice on flute in E dorian, mf | — |
| A2 | 16 | 7/8 | head A, clarinet stabs, f | — |
| Feature | 16 | 7/8 | percussion over sub-bass, mallets out, ff | percussion solo; bars 13–15 have no chord |
| B2 | 16 | 7/8 | head B twice on flute, vibraphone above, mf | — |
| A3 | 16 | 7/8 | head A full band, ff | — |
| Coda | 8 | 7/8 | full band, stopping on G minor, f | — |

### Harmony

```chords
Intro   | N.C. | N.C. | N.C. | N.C. |
        | Gm11 | % | Abmaj7#11 | D7alt |
A1      | Gm11 | % | Abmaj7#11 | % |
        | Gm11 | % | Ebmaj9 | D7#9 |
        | Gm11 | % | Abmaj7#11 | % |
        | Cm11 | F13 | Abmaj7#11 | D7alt |
B1      | Em11 | A13 | Em11 | A13 |
        | Cmaj7#11 | B7#9 | Em11 | A13 |
        | Em11 | A13 | Em11 | A13 |
        | Cmaj7#11 | B7#9 | Ebmaj7#11 | D7alt |
A2 = A1
Feature | Gm11 | % | % | % |
        | Abmaj7#11 | % | % | % |
        | Gm11 | % | % | % |
        | N.C. | N.C. | N.C. | D7alt |
B2 = B1
A3 = A1
Coda    | Gm11 | % | Abmaj7#11 | % |
        | Gm11 | % | Abmaj7#11 | Gm11 |
```

G aeolian, with Abmaj7#11 as the half-step rub above the tonic. The B section drops a minor third to E dorian and returns through Ebmaj7#11 and D7alt, the rub chord of the home key used as the way back.

### Core rhythms

```rhythm
meter: 7/8 (2+2+3)  step: 1/16
low drum | X . . . . . x . X . . . . . |
snare    | . . . . X . . o . . . . X . |
rim      | . x . x . . . . . x . x . o |
shaker   | x o x o x o x o x o x o x o |
sub      | X . . . . . x . X . . . x . |
```

The low drum, rim and snare are a linear pattern: no two of them ever strike together. The shaker keeps every sixteenth, the sub-bass shares the low drum's attacks, and the snare's ghost note before the long group pulls the bar forward.

### Heads

```abc
X:1
T:Head A
M:7/8
L:1/8
K:G minor
G2 B2 d3 | c2 B2 G3 | _A2 c2 =d3 | e2 c2 _A3 |
G2 B2 d3 | f2 d2 c3 | B2 G2 F3 | ^F2 =F2 D3 |
G2 B2 d3 | c2 B2 G3 | _A2 c2 =d3 | e2 c2 _A3 |
e2 g2 f3 | d2 c2 A3 | _A2 G2 D3 | ^F2 _E2 D3 |]
```

```abc
X:2
T:Head B
M:7/8
L:1/8
K:E dorian
B2 d2 e3 | f2 e2 c3 | B2 d2 g3 | f6 z |
=c2 e2 f3 | ^d2 =d2 B3 | e2 d2 B3 | A6 z |]
```

### Lyrics

None — instrumental.

## Recording

### Round 1

#### Noor Low — centered sub-bass

- Take 1: Roots on the downbeat, held through the bar.
- Take 2: The written figure, sharing every low-drum attack.
- Take 3: A walking line of eighths through every bar.
- Picked by Calder Mallet: Take 2 — locking with the low drum makes the bass and drum one engine.

#### Calder Mallet — saturated marimba

- Take 1: Head A hard and dry with rubber mallets, full length.
- Take 2: Head A with each three-eighth note played as a fast double stroke.
- Take 3: Head A in octaves, single strokes, heavier and less rattling.
- Picked by Vela Ring: Take 2 — the double strokes rattle like hail on a roof.

#### Vela Ring — vibraphone

- Take 1: A counterline over B2 in long notes, a third above the flute.
- Take 2: A counterline over B2 that only plays on the long group, two-note chords.
- Take 3: Doubles the marimba in A3.
- Picked by Rook Ground: Take 2 — chords on the long group give the B section a lift without crowding the flute.

#### Rook Ground — acoustic percussion

- Take 1: The linear pattern as written all the way through.
- Take 2: The Feature builds from a two-bar phrase to a seven-bar phrase played over four bars of 7/8 in sixteenths, so the accent moves across the bar line.
- Take 3: The Feature as a rudimental snare solo.
- Picked by Merrit Reed: Take 2 — the seven-bar phrase squeezed across four bars sounds like the engine slipping a gear and catching.

#### Merrit Reed — clarinet

- Take 1: Short low stabs on the downbeat of each A2 bar.
- Take 2: Stabs on the last eighth of each long group, pushing into the next bar.
- Take 3: A held low line under A2.
- Picked by Sela Air: Take 2 — the push into the bar line gives A2 more drive than A1.

#### Sela Air — flute

- Take 1: Head B soft and breathy.
- Take 2: Head B with the long notes held through the rests, then a fall at the end.
- Take 3: Head B with flutter-tongue on the long notes.
- Picked by Merrit Reed: Take 2 — a fall at the end of each line makes the B section sink back toward G.

### Round 2

#### Sela Air — flute

- Take 1: Keeps the falls and in B2 plays the second pass an octave higher.
- Take 2: Plays head B staccato, every long note cut to an eighth.
- Take 3: Lets the vibraphone take the second pass.
- Picked by Merrit Reed: Take 1 — the octave jump in B2 keeps the return from sounding like a repeat.

#### Merrit Reed — clarinet

- Take 1: Keeps the push stabs and in the Feature's chordless bars plays one long low Ab.
- Take 2: Stabs on every eighth in A3.
- Take 3: Drops out of A2, leaving the marimba head without stabs.
- Picked by Rook Ground: Take 1 — a single Ab in the empty bars puts the rub under the drum solo.

#### Rook Ground — acoustic percussion

- Take 1: Keeps the slipping seven-bar phrase and adds a frame-drum part in A3 playing threes against the 7/8.
- Take 2: Plays A3 on hand drums only.
- Take 3: Drops the shaker and leaves the rim alone.
- Picked by Vela Ring: Take 1 — threes against the 7/8 make A3 the loudest and busiest the track gets.

#### Vela Ring — vibraphone

- Take 1: Keeps the long-group chords and plays the Coda's last Gm11 with the pedal down.
- Take 2: Plays the chords with hard mallets.
- Take 3: Plays the chords one beat early.
- Picked by Calder Mallet: Take 1 — the held last chord lets the engine stop and ring.

#### Calder Mallet — saturated marimba

- Take 1: Keeps the double strokes and plays the Coda's Abmaj7#11 bars as single dry chords.
- Take 2: Doubles the double strokes in A3.
- Take 3: Plays the head in single strokes in A3.
- Picked by Noor Low: Take 1 — dry single chords on the rub make the ending clear.

#### Noor Low — centered sub-bass

- Take 1: Keeps the locked figure, holds the last G for the vibraphone's ring.
- Take 2: Plays the Feature with no notes at all.
- Take 3: Walks in the Feature in quarter notes under the drum solo.
- Picked by the band: Take 1 — holding the last G lets the band end together.

### Band decision

- Noor Low — centered sub-bass: Round 2, Take 1
- Calder Mallet — saturated marimba: Round 2, Take 1
- Vela Ring — vibraphone: Round 2, Take 1
- Rook Ground — acoustic percussion: Round 2, Take 1
- Merrit Reed — clarinet: Round 2, Take 1
- Sela Air — flute: Round 2, Take 1

This is the album's drum track: Rook's linear 7/8, the seven-bar phrase slipping across four bars in the Feature, and threes against seven in A3. Noor locks to the low drum so they sound like one machine, Calder's double strokes rattle on top, and Merrit's single Ab under the empty bars keeps the band's rub in the room while the drums play alone. The band names the track Hailstone Engine for the rattling mallets and the drums running like a motor.

## Mastery

The Night Operator keeps the linear pattern dry and close, the frame drum's threes panned slightly right, and the sub-bass mono and tight with the low drum. The marimba's double strokes stay bright, and the Feature is not compressed so its accents land at full size. Targets −16 LUFS integrated, true peak at most −1.2 dBTP, 9 LU loudness range.

## Visuals

### Round 1

#### June Orbit

- Take 1: A ring of bacteriophages, small geometric landers, surrounds a round bacterium at the centre of the frame, each phage stepping inward on a low-drum hit.
- Take 2: One giant phage fills the frame.
- Take 3: Phages fall from the top like hail.
- Picked by Lena Memory: Take 1 — a ring closing in on a cell is the engine and the attack at once.

#### Lena Memory

- Take 1: Each phage leaves a straight trace from where it started to where it lands, like the spokes of a wheel.
- Take 2: The bacterium's wall is drawn as a crooked grid that dents where each phage lands.
- Take 3: The phages' tail fibers leave fine scratches.
- Picked by June Orbit: Take 2 — the dents keep a record of every hit on the cell wall.

### Round 2

#### Lena Memory

- Take 1: Keeps the denting wall and in the Feature lets the dents spread until the wall cracks along the slipping phrase.
- Take 2: Repairs the dents in the B sections.
- Take 3: Draws the wall twice as thick.
- Picked by June Orbit: Take 1 — the crack following the drum phrase makes the Feature the scene's climax.

#### June Orbit

- Take 1: Keeps the closing ring, and in A3 the bacterium bursts and a new ring of phages flies outward from the centre.
- Take 2: The phages retreat in the B sections.
- Take 3: The ring spins on every bar.
- Picked by the group: Take 1 — the burst outward is the most dramatic move on the album so far, and it happens on the loudest section.

### Group decision

- June Orbit: Round 2, Take 1
- Lena Memory: Round 2, Take 1

June's ring of phages closing on the bacterium makes the drums an attack you can watch, and the burst in A3 turns it inside out. Lena's dented, cracking wall remembers every hit until it breaks. The scene is violent and mechanical, with every move set by a drum or bass attack.

### Scene

- **Scene:** phage-engine
- **Label:** PHAGE / ENGINE
- **Palette:** background=#0b0033, midground=#370031, primary=#00f5d4, secondary=#f15bb5, accent=#fee440, highlight=#9b5de5
- **Layers:** dark field, bacterium wall, phage ring, burst rings
- **Groups:** Noor Low / bacterium hull, Calder Mallet / phage heads, Vela Ring / burst rings, Rook Ground / tail fibers, Merrit Reed / injected strands, Sela Air / released phages
- **Axis:** radial
- **Picture:** A round pink bacterium sits at the centre of a dark indigo field, ringed by small turquoise phages whose tail fibers point inward; in quiet passages the ring holds its distance and the wall is smooth.
- **Motion:** Full: the ring steps inward on each low-drum hit, dents the wall, cracks it along the Feature's slipping phrase, and in A3 the cell bursts and a new ring flies outward. Reduced: the ring steps in every second hit and the burst expands slowly. Still: each score instant holds its exact ring radius, dents and crack; outline and position read without color.

| Source | Visual behavior |
|---|---|
| Noor Low — centered sub-bass | Pulses the bacterium hull with each locked root; the held last G leaves it swollen. |
| Calder Mallet — saturated marimba | Rattles the phage heads with each double stroke. |
| Vela Ring — vibraphone | Draws burst rings outward from the centre on each long-group chord. |
| Rook Ground — acoustic percussion | Steps the tail fibers inward on each hit; the slipping phrase walks the crack around the wall. |
| Merrit Reed — clarinet | Injects a strand into the cell on each push stab; the long Ab lays one strand around it. |
| Sela Air — flute | Releases new phages outward from the cell on each falling phrase. |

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
