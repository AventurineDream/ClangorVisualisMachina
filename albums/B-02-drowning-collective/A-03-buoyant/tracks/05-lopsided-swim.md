# Lopsided Swim

```toml
[track]
album = "A-03"
band = "B-02"
number = 5
title = "Lopsided Swim"
slug = "lopsided-swim"
key = "C phrygian dominant"
meter = "9/8"
tempo = "1/8=252"
length = "4:03"
composers = ["Mica Low"]
side = "B"

[[credits]]
member = "Mica Low"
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

### Pass 1 — Mica Low

Wrote the riff in 9/8 grouped 2+2+2+3, three short steps and one long one, in C phrygian dominant: D flat and E natural over C. Bars 1–4 sit on C and Db/C, and bar 4 falls A flat, G, F, E. Bars 5–8 descend Fm7, Ebmaj7, Dbmaj7 to C7b9, four, flat-three, flat-two, one. The riff ends on a rest. Wrote the hook for piano in the flat-six region, Abmaj7 to G7b9.

### Pass 2 — Mica Low

To keep this side from sounding like the last one, I wrote an eight-bar Bridge where major-seventh chords slide down by whole tones, Ebmaj7, Dbmaj7, Bmaj7, Amaj7, Gmaj7, Fmaj7, Ebmaj7, then G7b9 home: no other song on the record moves in parallel like this. I added a 20-second free Drift for the bass alone after the Solo.

### Pass 3 — Mica Low

The Solo reuses the A changes so Iris Current has the riff's harmony underneath it. I kept the Intro to bass and kit only, so the piano's first entrance is a choice.

## Composition

### Form

| Section | Bars | Meter | Texture and intensity | Open space |
|---|---|---|---|---|
| Intro | 8 | 9/8 | bass and kit, the riff, mf | — |
| A1 | 16 | 9/8 | full band, the riff, mf | — |
| Hook1 | 8 | 9/8 | full band, piano hook, f | — |
| A2 | 16 | 9/8 | full band, the riff, mf | — |
| Hook2 | 8 | 9/8 | full band, piano hook, f | — |
| Bridge | 8 | 9/8 | full band, mp, floating | — |
| Solo | 16 | 9/8 | piano over bass and kit, mf to f | Iris Current solos over the A changes |
| Drift | 20s | free | bass alone, rubato, p | the whole section, Mica Low alone |
| Hook3 | 8 | 9/8 | full band, f | — |
| Hook4 | 8 | 9/8 | full band, ff | — |
| Outro | 8 | 9/8 | full band on the riff, mf to p | — |

### Harmony

```chords
Intro  | C | Db/C | C | Db/C | C | Db/C | C | C7b9 |
A1     | C | Db/C | C | Db/C | Fm7 | Ebmaj7 | Dbmaj7 | C7b9 |
       | C | Db/C | C | Db/C | Fm7 | Ebmaj7 | Dbmaj7 | C7b9 |
Hook1  | Abmaj7 | Gm7 | Fm9 | Bb13 | Ebmaj7 | Abmaj7 | Dbmaj7 | G7b9 |
A2 = A1
Hook2 = Hook1
Bridge | Ebmaj7 | Dbmaj7 | Bmaj7 | Amaj7 | Gmaj7 | Fmaj7 | Ebmaj7 | G7b9 |
Solo = A1
Hook3 = Hook1
Hook4 = Hook1
Outro  | C | Db/C | C | Db/C | C | Db/C | C | % |
```

**Riff sections.** C phrygian dominant, the fifth mode of F harmonic minor: D flat and E natural together over C. Bars 5–8 of each A are a descending line, iv, flat-III, flat-II, I.

**Hook.** A turn toward E flat: IVmaj7 of E flat, iii, ii, V, I, then Dbmaj7 and G7b9, the dominant of C, to fall back into the riff.

**Bridge.** Parallel major sevenths falling by whole tones from E flat to F, then E flat again and G7b9.

### Core rhythms

```rhythm
meter: 9/8 (2+2+2+3)  step: 1/8
kick  | x . x . . . x . . |
snare | . . . . X . . . o |
hat   | . x . x . x . x x |
bass  | x - x - x - x - - |
```

### Heads

```abc
X:1
T:Riff
M:9/8
L:1/8
Q:1/8=252
K:C
C,2 G,2 _B,2 C3 | C,2 _A,2 F,2 _D,3 | C,2 E,2 G,2 _B,3 | _A,2 G,2 F,2 E,3 |
F,,2 C,2 _E,2 F,3 | _E,,2 _B,,2 D,2 G,3 | _D,,2 _A,,2 C,2 F,3 | C,2 E,2 G,2 _B,2 z |]
```

```abc
X:2
T:Hook
M:9/8
L:1/8
Q:1/8=252
K:Eb
V:RH
c2 e2 g2 e3 | d2 f2 B2 d3 | c2 A2 G2 F3 | g2 f2 d2 A3 |
g2 b2 d'2 b3 | c'2 g2 e2 c3 | _d2 f2 a2 c'3 | =B2 d2 f2 a3 |]
V:LH
A,,3 E,2 G,2 C2 | G,,3 D,2 F,2 B,2 | F,,3 C,2 E,2 G,2 | B,,3 F,2 A,2 D2 |
E,,3 B,,2 D,2 G,2 | A,,3 E,2 G,2 C2 | _D,,3 A,,2 C,2 F,2 | G,,3 =B,,2 D,2 F,2 |]
```

The hook's right hand groups 2+2+2+3 with the riff; its left hand groups 3+2+2+2, so the long step falls at opposite ends of the bar.

### Lyrics

None — instrumental.

## Recording

### Round 1

#### Iris Current — acoustic piano

- Take 1: Comps the riff sections with single high notes on each bar's long three-group. The hook is as written at mf. The Solo is right-hand runs on the scale's D flat and E natural in the low-middle register.
- Take 2: Silent through A1, so the piano first enters at Hook1. In A2 it plays the riff's bar 4 fall, A flat, G, F, E, in octaves as a call each time it comes round. In the Solo the hands move in contrary motion: the left hand descends the Fm7 to C line while the right hand climbs.
- Take 3: Plays the hook in right-hand thirds and the Solo in tremolos.
- Picked by Mica Low: Take 2 — holding the piano back until the hook makes the hook an arrival, and the octave call on my bar 4 tells the room which four notes to sing.

#### Mica Low — pitched electronic bass

- Take 1: Plays the riff as written with a clean tone, and holds roots under the hooks. The Drift plays the riff's contour freely, slowing to a stop.
- Take 2: Puts the bite on the D flat only: every Db/C bar is rough and every C bar clean, so the phrygian note has its own tone. The Drift is one long C with slowly swelling upper partials, then the riff's last bar alone.
- Take 3: Plays the riff an octave higher, staccato.
- Picked by Pax Lilt: Take 2 — the rough D flat against the clean C gives the riff a light and dark half I can accent differently, and one long C in the Drift is the stillest thing on the side.

#### Pax Lilt — drum kit

- Take 1: Plays the grid as written.
- Take 2: Moves the snare to the start of the long three-group in the hooks, a stretched backbeat. In the Bridge the kick plays each downbeat only.
- Take 3: Plays a kick on the start of every group, four kicks a bar with the last gap longer: four on the floor with a limp.
- Picked by Mica Low: Take 3 — four kicks with the last one late is a dance floor that leans, and it locks to my riff's long step without copying it.

### Round 2

#### Pax Lilt — drum kit

- Take 1: Round 1 take 3, with round 1 take 2's Bridge, a kick on each downbeat only, so the sliding chords float.
- Take 2: Round 1 take 3, but drops the fourth kick in Hook4, so the limp vanishes for the last hook.
- Take 3: Round 1 take 3, with the Solo's first eight bars on the hat alone.
- Picked by Mica Low: Take 1 — the Bridge floats because the floor goes away, and the limp coming back after it feels like getting your footing again.

#### Mica Low — pitched electronic bass

- Take 1: Round 1 take 2, but the Outro drops the bite completely, every bar clean.
- Take 2: Round 1 take 2, and in the Bridge it plays the falling roots, E flat, D flat, B, A, G, F and E flat, each a whole bar long, then G, so the slide is in the floor too.
- Take 3: Round 1 take 2, with Hook4 an octave lower as a sub line.
- Picked by Iris Current: Take 2 — roots falling a whole tone a bar make the parallel chords sound like the floor is sliding, not just my hands.

#### Iris Current — acoustic piano

- Take 1: Round 1 take 2, but in the Bridge both hands play each major seventh in the same shape, moved down a whole tone a bar: the only place in the song where the two hands move as one.
- Take 2: Round 1 take 2, with Hook4's right hand an octave up.
- Take 3: Round 1 take 2, but silent in the Bridge, leaving the slide to the bass.
- Picked by the band: Take 1 — the hands moving as one only in the Bridge makes the parallel slide a deliberate exception to two voices, and the song is stranger for it.

### Band decision

- Iris Current — acoustic piano: Round 2, Take 1
- Mica Low — pitched electronic bass: Round 2, Take 2
- Pax Lilt — drum kit: Round 2, Take 1

The riff limps on purpose and the kit dances with the limp: four kicks a bar, the last one late. The piano waits until the hook, then calls the riff's falling four notes back in octaves. In the Bridge everything slides together: the floor goes away, the bass roots fall a whole tone a bar, and both hands move as one. It is the only parallel motion on the record, so it sounds like the water tipping. We named it for the long fourth step in every bar. Lopsided Swim.

## Mastery

The Night Operator sets the balance, tone, space, dynamics and loudness for this track. It opens side B, so it starts with a full second of silence after the flip before the bass. The bass's rough D flat is kept in the centre with its upper partials slightly wider than the clean C, so the light and dark halves of the riff are also two widths. In the Bridge the piano gets a little more room while the kick is out. The Drift keeps its full decay and no compression. Loudness range is about 11 LU. The rendering reference is -16 LUFS integrated, with true peak at most -1.2 dBTP.

## Visuals

### Round 1

#### Silt Index

- Take 1: A long body swims left to right across the lower half in four strokes a bar, three short and one long, its tail dragging on the long stroke.
- Take 2: A body that tilts further right each bar and rights itself on each downbeat.
- Take 3: Four separate bodies, one per group, the last one larger.
- Picked by Nerve Current: Take 1 — a swimmer whose fourth stroke is long draws the limp honestly, and swimming across rather than in place gives the track a direction.

#### Nerve Current

- Take 1: The bass is pressure along the swimmer's path; its rough D flat bends the path down, its clean C leaves it level. The piano's hands are two currents above, and the kit cracks a fracture at each kick.
- Take 2: The riff's bar 4 fall is drawn as four steps down the right edge each time it comes round.
- Take 3: The currents are drawn as wakes behind the swimmer.
- Picked by Silt Index: Take 1 — the path dipping on every D flat and levelling on every C shows the phrygian note as a change of shape, not of light.

### Round 2

#### Nerve Current

- Take 1: Round 1 take 1, but in the Bridge the two currents become one line, and that line steps down a fixed amount each bar with the falling roots.
- Take 2: Round 1 take 1, with the piano's octave call drawn as two parallel short strokes.
- Take 3: Round 1 take 1, with the fractures gone in the Bridge.
- Picked by Silt Index: Take 1 — one line stepping down by the same distance every bar is the parallel slide made visible, and it is the only time on the record the two currents join.

#### Silt Index

- Take 1: Round 1 take 1, with the whole field tilting a few degrees right through the Bridge and righting itself at Hook3.
- Take 2: Round 1 take 1, with the swimmer stopping for the Drift and the frame going black but for its outline.
- Take 3: Round 1 take 1, with a thin amber edge on the swimmer's long stroke in Hook4 only.
- Picked by the group: Take 1 — the field tilting while everything slides is the Bridge's strangeness in the body of the picture, and it rights itself as the limp returns.

### Group decision

- Silt Index: Round 2, Take 1
- Nerve Current: Round 2, Take 1

A long swimmer crosses the frame in three short strokes and one long one per bar, its path dipping on every rough D flat. In the Bridge the field tilts, the kit's fractures stop, and the two piano currents join into one line that steps down a whole tone's distance each bar. At Hook3 the field rights itself and the swimmer limps on.

### Scene

- **Scene:** lopsided-swim
- **Label:** LOPSIDED / SWIM
- **Palette:** #0a1016, #4b5961, #3c9c8f
- **Picture:** A blue-black field with a long slate body swimming left to right across the lower half, its path a thin pressure line that dips and levels. Two fine currents, teal and grey, run above it. In quiet passages, such as the Drift, the frame holds the swimmer mid-stroke on a level path with the upper half black. Without color it reads as a grey mass with a thin line beneath it and two lines above, on black.
- **Motion:** Full: the swimmer strokes three short and one long per bar, the path dips on each D flat, and fractures crack at each kick and heal within a group. Reduced: one stroke per bar and the currents at half speed. Still: each section holds the frame of its first bar, the Bridge holding its tilt, and the same score position always draws the same frame.

| Source | Visual behavior |
|---|---|
| Mica Low — pitched electronic bass | Pressure along the swimmer's path: a rough D flat bends it down, a clean C leaves it level, the Bridge's falling roots step it down. |
| Iris Current — acoustic piano | Two currents above the swimmer, joining into one line only in the Bridge. |
| Pax Lilt — drum kit | A fracture at each of the four kicks per bar; none in the Bridge. |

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
