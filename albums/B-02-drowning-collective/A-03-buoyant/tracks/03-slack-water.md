# Slack Water

```toml
[track]
album = "A-03"
band = "B-02"
number = 3
title = "Slack Water"
slug = "slack-water"
key = "D mixolydian"
meter = "5/4"
tempo = "1/4=116"
length = "4:19"
composers = ["Pax Lilt"]
side = "A"

[[credits]]
member = "Pax Lilt"
part = "composition"
model = "anthropic/claude-opus-5-5"

[[credits]]
member = "Iris Current"
part = "acoustic piano"
model = "anthropic/claude-opus-5-5"

[[credits]]
member = "Mica Low"
part = "pitched electronic bass"
model = "anthropic/claude-opus-5-5"

[[credits]]
member = "Pax Lilt"
part = "drum kit"
model = "anthropic/claude-opus-5-5"

[[credits]]
member = "The Night Operator"
part = "mastering"
model = "anthropic/claude-opus-5-5"

[[credits]]
member = "Silt Index"
part = "visuals"
model = "anthropic/claude-opus-5-5"

[[credits]]
member = "Nerve Current"
part = "visuals"
model = "anthropic/claude-opus-5-5"
```

## Composition passes

### Pass 1 — Pax Lilt

Wrote the groove first: 5/4 counted 3+2, kick on beats one and three-and, the backbeat on the and of two and on beat five, and a second bar that drops its last hat. Then wrote head A for the piano over a D pedal in D mixolydian, the right hand in repeated-note figures a drummer would play, with the left hand holding the pedal in 3+3+2+2 eighths. Wrote the hook off the pedal, Bm7 to A7sus4, with a Cmaj7#11 for the flat-seven colour.

### Pass 2 — Pax Lilt

Danceable needs stops, and the review asked for room. So I wrote an eight-bar Stops section: the whole band hits beat one and the rest of every bar is empty. Under it the pedal holds D while the chords above it go somewhere new, Eb/D and F/D, a flat-two and a flat-three our records have never used. I put a 24-bar Solo for Iris Current after it on the same eight-bar cycle.

### Pass 3 — Pax Lilt

Cut the intro from eight bars to four, kit alone, because a dance track should start moving at once. I made the Outro return to the verse's pedal and end on a plain D, so the only cadence in the song is the pedal finally being a chord.

## Composition

### Form

| Section | Bars | Meter | Texture and intensity | Open space |
|---|---|---|---|---|
| Intro | 4 | 5/4 | kit alone, mf | Pax Lilt sets the groove alone |
| A1 | 8 | 5/4 | full band, head A, mf | — |
| A2 | 8 | 5/4 | full band, head A, mf | — |
| Hook1 | 8 | 5/4 | full band, the hook, f | — |
| A3 | 8 | 5/4 | full band, head A, mf | — |
| Hook2 | 8 | 5/4 | full band, the hook, f | — |
| Stops | 8 | 5/4 | band hits beat one only, the rest silent | the gaps after each hit are open |
| Solo | 24 | 5/4 | piano over bass and kit, mp to f | Iris Current solos over the Stops changes |
| Hook3 | 8 | 5/4 | full band, ff | — |
| Hook4 | 8 | 5/4 | full band, f | — |
| Outro | 8 | 5/4 | full band on the pedal, mf to p | — |

### Harmony

```chords
Intro | N.C. | N.C. | N.C. | N.C. |
A1    | D7sus4 | C/D | G/D | D7sus4 | D7sus4 | C/D | Am7/D | D7 |
A2 = A1
Hook1 | Bm7 | Gmaj7 | Em9 | A13sus4 | Bm7 | Gmaj7 | Cmaj7#11 | A7sus4 |
A3 = A1
Hook2 = Hook1
Stops | D7sus4 | % | Eb/D | % | C/D | % | F/D | A7sus4 |
Solo  | D7sus4 | % | Eb/D | % | C/D | % | F/D | A7sus4 |
      | D7sus4 | % | Eb/D | % | C/D | % | F/D | A7sus4 |
      | D7sus4 | % | Eb/D | % | C/D | % | F/D | A7sus4 |
Hook3 = Hook1
Hook4 = Hook1
Outro | D7sus4 | C/D | G/D | D7sus4 | D7sus4 | C/D | G/D | D |
```

**Verse.** D mixolydian over a D pedal: the C/D gives the flat-seven, and nothing moves the bass off D.

**Hook.** The pedal lets go: vi–IV–ii–V of D, with Cmaj7#11 as the flat-seven chord instead of a second V.

**Stops and Solo.** The pedal returns under Eb/D, a flat-two from D phrygian, and F/D, a flat-three that makes D briefly minor. A7sus4 leads back.

**Outro.** Its last bar is the first plain D triad in the song.

### Core rhythms

```rhythm
meter: 5/4 (3+2)  step: 1/8
kick  | x . . . x . x . . . | x . . . x . . . . . |
snare | . . . X . o . . X . | . . . X . o . . X o |
hat   | . x . x . x . x . x | . x . x . x . x . . |
```

```rhythm
meter: 5/4 (3+2)  step: 1/8
stops | X . . . . . . . . . |
```

### Heads

```abc
X:1
T:Head A
M:5/4
L:1/8
Q:1/4=116
K:D mixolydian
V:RH
z A d2 d A d2 e2 | z G c2 c G e2 g2 | z B d2 d B g2 b2 | a6 z4 |
z A d2 d A d2 e2 | z G c2 c G e2 c2 | z A c2 c A e2 g2 | f4 d2 z4 |]
V:LH
D,3 D,3 A,,2 C,2 | D,3 D,3 G,,2 C,2 | D,3 D,3 B,,2 D,2 | D,3 z3 A,,2 C,2 |
D,3 D,3 A,,2 C,2 | D,3 D,3 G,,2 C,2 | D,3 D,3 E,2 G,2 | D,3 z3 F,2 A,2 |]
```

```abc
X:2
T:Hook
M:5/4
L:1/8
Q:1/4=116
K:D mixolydian
V:RH
f3 e d2 B2 z2 | B3 A G2 F2 z2 | G3 B e2 f2 g2 | a4 z2 g2 f2 |
f3 e d2 B2 z2 | B3 A G2 F2 z2 | e3 f g2 b2 z2 | d8 z2 |]
V:LH
B,,3 F,3 D2 z2 | G,,3 D,3 B,2 z2 | E,,3 B,,3 G,2 z2 | A,,3 E,3 G,2 z2 |
B,,3 F,3 D2 z2 | G,,3 D,3 B,2 z2 | C,3 G,3 B,2 z2 | A,,3 E,3 D2 z2 |]
```

### Lyrics

None — instrumental.

## Recording

### Round 1

#### Iris Current — acoustic piano

- Take 1: Plays head A's right hand exactly on its repeated notes, short and dry, and the hook legato with pedal. In the Stops the hands answer each hit with a two-note figure. The Solo is a single right-hand line in the middle register over the pedal for all 24 bars.
- Take 2: Accents only the right hand's offbeat notes in head A, so the melody plays against the kick. The left hand lays out in A2. In the Stops the piano is silent and the gaps stay empty. In the Solo the left hand plays alone for eight bars, then the hands trade four-bar phrases.
- Take 3: Plays head A in octaves in both hands at f, and the Solo in dense chords.
- Picked by Mica Low: Take 2 — offbeat accents make the head dance against the kick instead of with it, and with the left hand gone in A2 the pedal is mine alone.

#### Mica Low — pitched electronic bass

- Take 1: Pulses the D pedal in eighths through the verses, following the 3+3+2+2 of the piano's left hand. It walks the hook's roots and hits beat one with the kit in the Stops.
- Take 2: Holds the D pedal but leaves verse bars 4 and 8 empty, where the piano's left hand rests. The hook is a melodic line moving against the piano's hook in contrary motion. In the Stops it plays the hits only.
- Take 3: Jumps the pedal between octaves with bite on the upper partials, and walks a line under the Solo.
- Picked by Pax Lilt: Take 2 — the empty bars 4 and 8 line up with my missing hats, so the band drops out together, and a bass that answers the hook in contrary motion is a second voice to dance to.

#### Pax Lilt — drum kit

- Take 1: Plays the grid as written, with the Intro as four bars of the full groove. The Stops hits are choked crashes. The Solo is on the ride.
- Take 2: The Intro is kick and hat only, and the snare arrives in A1. In the Stops it plays the hit and nothing else, so for eight bars the groove exists as one hit per bar. The Solo sits on rim and kick, low, and Hook4 ends with a two-bar tom fill.
- Take 3: The Intro is a four-bar tom solo, and every gap in the Stops gets a fill.
- Picked by Mica Low: Take 2 — one hit a bar and nothing after it is the brave version of the Stops, and the snare arriving only at A1 makes the first verse an entrance.

### Round 2

#### Pax Lilt — drum kit

- Take 1: Round 1 take 2, with the kick on all five beats in Hook3 and Hook4, while the verses keep their gaps.
- Take 2: Round 1 take 2, but the Stops hits move from beat one to beat four in bars 5–8, so the stop lands at the start of the two-group, under the F/D and A7sus4.
- Take 3: Round 1 take 2, with the kit dropping to hat alone for the Solo's first eight bars.
- Picked by Mica Low: Take 2 — moving the hit to beat four halfway through the Stops makes the same silence feel different, and it puts the push on the chord that leads back to the hook.

#### Mica Low — pitched electronic bass

- Take 1: Round 1 take 2, but in the Stops it holds each hit's root, so Eb/D and F/D sound over a sustained D.
- Take 2: Round 1 take 2, but in the Solo it plays one four-bar sentence in every eight bars and is silent in the other four.
- Take 3: Round 1 take 2, with the hook's line an octave up.
- Picked by Iris Current: Take 2 — four bars of bass and four of silence lets my solo be a duet, then a piano alone over the kit, so the 24 bars have three textures instead of one.

#### Iris Current — acoustic piano

- Take 1: Round 1 take 2, but in the Stops the right hand plays one note in each gap, so the eight bars spell a melody one note at a time: A, C, B flat, G, E, C, F, E.
- Take 2: Round 1 take 2, but the Solo stops at bar 16 and leaves bars 17–24 to bass and kit.
- Take 3: Round 1 take 2, with the hook's left hand an octave lower.
- Picked by the band: Take 1 — one note per gap is the only melody in the Stops, so the silence carries a tune, and it names the new chords' notes: B flat for Eb/D, F for F/D.

### Band decision

- Iris Current — acoustic piano: Round 2, Take 1
- Mica Low — pitched electronic bass: Round 2, Take 2
- Pax Lilt — drum kit: Round 2, Take 2

The verses dance on a pedal that never moves, so when the hook lets go of D, you feel it in your feet. In the Stops one hit a bar and one piano note in each gap make the silence carry a tune, and moving the hit to beat four halfway through gives the same space a new shape. The Solo's alternating bass makes 24 bars of one cycle into three textures. We named it for the Stops: slack water is the moment the tide stops between going out and coming in. Slack Water.

## Mastery

The Night Operator sets the balance, tone, space, dynamics and loudness for this track. The Stops are the track's centre, so the silence after each hit is left fully open: no reverb tail is extended into it, and the room tone is kept so the gaps sound like a room holding its breath, not a dropout. The pedal D is mono and steady below 120 Hz. The piano's single notes in the Stops are left 1 dB louder than in the head, so they read as the melody. Loudness range is about 11 LU. The rendering reference is -16 LUFS integrated, with true peak at most -1.2 dBTP.

## Visuals

### Round 1

#### Silt Index

- Take 1: A heavy body rocks low on the screen, leaning three beats one way and two beats back. In the Stops it freezes at each hit, mid-lean, and holds.
- Take 2: A tide line across the screen rises in the verses and falls in the hooks; in the Stops it lies flat.
- Take 3: A body split into two halves, three-fifths and two-fifths wide, one for each group of the bar.
- Picked by Nerve Current: Take 1 — a body rocking 3+2 is the groove made into weight, and freezing at each hit gives the Stops a picture of stillness that the music earned.

#### Nerve Current

- Take 1: The bass pedal is a steady horizontal pressure line; the piano's right hand is a teal current of short dashes, one per repeated note, and the left hand a grey current. The kit's hits are fractures, and in the Stops one large fracture per hit.
- Take 2: The currents are drawn only in the hook, and in the verses the picture is pressure alone.
- Take 3: The pedal line bends up toward each new chord in the Stops, by the chord's distance from D.
- Picked by Silt Index: Take 1 — a pedal drawn as a line that does not move is what the verse is, and one fracture per hit in the Stops says exactly how much the band plays.

### Round 2

#### Nerve Current

- Take 1: Round 1 take 1, but in the Stops the piano's one note per gap is drawn as a single teal point, so eight bars leave eight points in a row above the frozen body.
- Take 2: Round 1 take 1, with the hook currents leaving traces for two bars.
- Take 3: Round 1 take 1, with the Stops' fractures moving to the right of the frame in bars 5–8, where the hit moves to beat four.
- Picked by Silt Index: Take 1 — eight teal points, one per gap, draw the melody the silence carries, and they stay on screen as the Stops' record.

#### Silt Index

- Take 1: Round 1 take 1, but the body's lean is reversed in Stops bars 5–8, matching the hit's move to beat four.
- Take 2: Round 1 take 1, with the tide line from round 1 take 2 added behind the body.
- Take 3: Round 1 take 1, with the body thinning in the Solo's silent bass bars.
- Picked by the group: Take 3 — the body thins when the bass goes silent in the Solo, so the duet and the piano alone look as different as they sound.

### Group decision

- Silt Index: Round 2, Take 3
- Nerve Current: Round 2, Take 1

The heavy body rocks 3+2 through the verses and hooks, the pedal is a still line, and in the Stops the body freezes while one teal point appears per gap. The eight points stay as a record of the melody. In the Solo the body thins whenever the bass is silent, so the alternating textures read on screen.

### Scene

- **Scene:** slack-water
- **Label:** SLACK / WATER
- **Palette:** #07131b, #4f5f63, #c99a45
- **Picture:** A dark field with a heavy mineral-grey body low and left of centre, rocking 3+2, and a still pressure line along its base. Fine teal and grey currents run above it in short dashes. In the Stops the body freezes mid-lean and a row of teal points builds across the upper third, one per gap, with a thin amber outline around the last point only when the hook returns. In quiet passages the frame holds the frozen body and the row of points. Without color it reads as a grey mass, a bright dotted row and black.
- **Motion:** Full: the body rocks on each bar's two groups, currents trace at score speed, and fractures crack and heal within a beat. Reduced: the body leans once per bar and the currents move at half speed. Still: each section holds the frame of its first bar, the Stops holding the completed row of points, and the same score position always draws the same frame.

| Source | Visual behavior |
|---|---|
| Pax Lilt — drum kit | The body's 3+2 rock, and a fracture per hit; in the Stops one large fracture per bar. |
| Mica Low — pitched electronic bass | A still pressure line for the pedal; the body thins when the bass is silent. |
| Iris Current — acoustic piano | Teal and grey dash currents; in the Stops one teal point per gap note. |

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
