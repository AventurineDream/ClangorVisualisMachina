# Hole in the Reef

```toml
[track]
album = "A-03"
band = "B-02"
number = 6
title = "Hole in the Reef"
slug = "hole-in-the-reef"
key = "Bb minor"
meter = "4/4"
tempo = "1/4=126"
length = "4:08"
composers = ["Pax Lilt"]
side = "B"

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

Wrote the groove: 4/4 at 126 with the kick grouped 3+3+3+3+2+2 sixteenths, so three-against-four runs under a square backbeat on two and four. Wrote head A for the piano in B flat minor: the right hand phrased in dotted quarters, 3+3+2, and the left hand in plain quarters, so the hands carry the same argument as the kit. The verse goes Bbm9 to Gbmaj7#11, then Cm7b5 and B7#11, the tritone substitute for F7, back to the tonic.

### Pass 2 — Pax Lilt

Wrote the hook in D flat, the relative major: ii–V–I, then Gbmaj7, then the same Cm7b5 to B7#11 to Bbm9 fall. For the harmonic variety the review asked for, I added an eight-bar Ladder of augmented dominants climbing the whole-tone scale from B flat to B flat. Then the part I wanted most: two bars of total silence, the Hole, before a 16-bar Drop.

### Pass 3 — Pax Lilt

Gave the hook its own head so the piano has a tune to come back to after the Hole. I made the Outro 16 bars on Bbm9 and Gbmaj7#11 so the threes have room to come apart.

## Composition

### Form

| Section | Bars | Meter | Texture and intensity | Open space |
|---|---|---|---|---|
| Intro | 8 | 4/4 | kit alone, the threes, mf | Pax Lilt alone |
| A1 | 16 | 4/4 | full band, head A, mf | — |
| Hook1 | 8 | 4/4 | full band, the hook, f | — |
| A2 | 16 | 4/4 | full band, head A, mf | — |
| Hook2 | 8 | 4/4 | full band, the hook, f | — |
| Ladder | 8 | 4/4 | full band, rising, mf to ff | — |
| Hole | 2 | 4/4 | silence, everyone out | the silence itself |
| Drop | 16 | 4/4 | bass and kit, piano out, f | Pax Lilt reshapes the groove over the bass |
| A3 | 16 | 4/4 | full band, head A, mf | — |
| Hook3 | 8 | 4/4 | full band, ff | — |
| Hook4 | 8 | 4/4 | full band, ff | — |
| Outro | 16 | 4/4 | full band, mf to p | — |

### Harmony

```chords
Intro  | N.C. | % | % | % | % | % | % | % |
A1     | Bbm9 | % | Gbmaj7#11 | % | Bbm9 | % | Cm7b5 | B7#11 |
       | Bbm9 | % | Gbmaj7#11 | % | Bbm9 | % | Cm7b5 | B7#11 |
Hook1  | Ebm9 | Ab13 | Dbmaj9 | Gbmaj7 | Cm7b5 | B7#11 | Bbm9 | % |
A2 = A1
Hook2 = Hook1
Ladder | Bb7#5 | C7#5 | D7#5 | E7#5 | F#7#5 | Ab7#5 | Bb7#5 | B7#11 |
Hole   | N.C. | N.C. |
Drop   | Bbm9 | % | % | % | Gbmaj7#11 | % | % | % |
       | Bbm9 | % | % | % | Gbmaj7#11 | % | % | % |
A3 = A1
Hook3 = Hook1
Hook4 = Hook1
Outro  | Bbm9 | % | Gbmaj7#11 | % | Bbm9 | % | Gbmaj7#11 | % |
       | Bbm9 | % | Gbmaj7#11 | % | Bbm9 | % | Gbmaj7#11 | % |
```

**Verse.** B flat minor: i–flat-VI, then iiø and B7#11, the tritone substitute for the dominant F7, so the bass falls C, B, B flat by semitones.

**Hook.** ii–V–I in D flat, IV, then the same semitone fall home.

**Ladder.** Augmented dominants on every step of the whole-tone scale from B flat, ending on B7#11, the substitute dominant, which the Hole leaves unresolved.

**Drop.** It resolves the Ladder two bars late, on Bbm9.

### Core rhythms

```rhythm
meter: 4/4  step: 1/16
kick  | x . . x . . x . . x . . x . x . |
snare | . . . . X . . . . . o . X . . . |
hat   | . . x . . . x . . . x . . . x . |
```

The kick groups 3+3+3+3+2+2 sixteenths: three against the backbeat's four, squaring up in the last quarter of each bar.

### Heads

```abc
X:1
T:Head A
M:4/4
L:1/8
Q:1/4=126
K:Bbm
V:RH
f3 d3 c2 | B3 c3 d2 | B3 c3 f2 | d6 z2 |
f3 a3 c'2 | b3 a3 f2 | g3 e3 c2 | f3 ^d3 =B2 |]
V:LH
B,,2 F,2 D2 C2 | B,,2 F,2 A,2 C2 | G,,2 D,2 F,2 B,2 | G,,2 D,2 C2 F2 |
B,,2 F,2 D2 C2 | B,,2 F,2 A,2 C2 | C,2 G,2 B,2 E2 | =B,,2 ^F,2 =A,2 ^D2 |]
```

```abc
X:2
T:Hook
M:4/4
L:1/8
Q:1/4=126
K:Bbm
g2 f2 e2 B2 | f4 c4 | e2 f2 a2 c'2 | b6 z2 |
g2 e2 c2 B2 | =A2 ^d2 =f2 ^c2 | d6 c2 | B8 |]
```

### Lyrics

None — instrumental.

## Recording

### Round 1

#### Iris Current — acoustic piano

- Take 1: Plays head A as written, accenting the start of each right-hand dotted quarter against the left hand's even quarters. In the Ladder both hands run up the whole-tone scale in eighths.
- Take 2: Lands each right-hand dotted-quarter phrase a sixteenth early, so the melody pushes ahead of the kit's threes, and plays the left hand's quarters staccato. In the Ladder only the top note of each chord sounds, so the whole-tone scale becomes a melody. The hook is in octaves only in Hook4.
- Take 3: Plays short chord stabs on the start of every kick group, five a bar, and the hook in single notes.
- Picked by Mica Low: Take 2 — a right hand that pushes ahead and a left hand that stays short leave the bottom of every beat to me, and the Ladder as one line is a tune instead of a wall.

#### Mica Low — pitched electronic bass

- Take 1: Follows the kick's 3+3+3+3+2+2 note for note on the roots. The Drop is two eight-bar sentences.
- Take 2: Plays straight quarters against the kick's threes, so bass and kit disagree while the bass agrees with the piano's left hand. The Ladder plays the whole-tone roots. In the Drop it plays only on the first beat of each four-bar group and leaves the rest to the kit.
- Take 3: Slides between every root with grit, and plays F instead of B under each B7#11, undoing the substitution.
- Picked by Pax Lilt: Take 2 — straight quarters against my threes give the groove two floors at once, and one note every four bars in the Drop hands me the room I wrote it for.

#### Pax Lilt — drum kit

- Take 1: Plays the grid as written, eight bars of it alone in the Intro. In the Hole the crash rings into the silence. In the Drop the threes spread into fives.
- Take 2: The Intro is the kick alone for four bars, then snare and hat. The crash is choked on the last sixteenth before the Hole, so the silence is total. Over the Drop's 16 bars the threes regroup step by step, 3+3+2 and then 2+2, until the last four bars are a plain four on the floor, the only straight kick in the song.
- Take 3: Plays four on the floor through every hook and the threes only in the verses.
- Picked by Mica Low: Take 2 — a choked crash makes the Hole an actual hole, and a Drop that slowly squares the threes into four on the floor is the most danceable 16 bars on the record.

### Round 2

#### Pax Lilt — drum kit

- Take 1: Round 1 take 2, but A3 snaps straight back into the threes after the Drop's square bars, so the return of the head is also the return of the argument.
- Take 2: Round 1 take 2, with the Outro losing one kick group per two bars until only the backbeat remains.
- Take 3: Round 1 take 2, adding a ghost note on the third sixteenth of every kick group.
- Picked by Mica Low: Take 1 — going from four on the floor straight back to the threes at A3 makes the head's return feel changed, which is what the head is for.

#### Mica Low — pitched electronic bass

- Take 1: Round 1 take 2, but enters the Drop's first bar on the lowest B flat on the record.
- Take 2: Round 1 take 2, but in the hooks and verses it leans on the semitone fall, holding C, B and B flat each a full bar where the chart has them, so the tritone substitute is a step in the floor.
- Take 3: Round 1 take 2, with the Outro an octave up.
- Picked by Iris Current: Take 2 — the bass stepping C, B, B flat makes the substitute dominant something you hear as a line, and my left hand can answer it.

#### Iris Current — acoustic piano

- Take 1: Round 1 take 2, but in A3 the right hand enters one bar late after the Drop.
- Take 2: Round 1 take 2, but in the Ladder the right hand plays the whole-tone line upward while the left hand plays the same scale downward. The hands move in contrary motion and meet on B flat an octave apart at Ladder bar 7.
- Take 3: Round 1 take 2, with every hook in octaves.
- Picked by the band: Take 2 — two hands climbing and falling through the same strange scale, then meeting on B flat, makes the Ladder a duet, and the B7#11 after it hangs in the air for the Hole.

### Band decision

- Iris Current — acoustic piano: Round 2, Take 2
- Mica Low — pitched electronic bass: Round 2, Take 2
- Pax Lilt — drum kit: Round 2, Take 1

The groove is an argument you can dance to: the kick in threes, the bass in quarters, the piano's right hand pushing ahead of both. The Ladder is the strangest harmony we have recorded, and Iris Current's hands meet on B flat at the top of it. Then B7#11, then two bars of nothing. The Drop squares the threes into four on the floor for its last four bars, and A3 throws the argument back. We named it for those two bars. Hole in the Reef.

## Mastery

The Night Operator sets the balance, tone, space, dynamics and loudness for this track. The Hole is digital silence for its full two bars, about 3.8 seconds, with no reverb tail, noise or room tone. That is the one place on the record where silence is absolute, so it sounds like a cut, not a pause. The Drop comes back at the same loudness as Hook2, not louder. The kick's threes and the bass's quarters are kept apart in level so both floors are heard. The bass is mono below 120 Hz. Loudness range is about 10 LU. The rendering reference is -16 LUFS integrated, with true peak at most -1.2 dBTP.

## Visuals

### Round 1

#### Silt Index

- Take 1: A reef of heavy, uneven bodies along the bottom edge, with a black opening in the centre that is narrow in the verses and widens through the Ladder.
- Take 2: A single body that the Hole cuts in two.
- Take 3: Bodies that drift up from the reef in the hooks and settle back in the verses.
- Picked by Nerve Current: Take 1 — a reef with an opening that widens as the Ladder climbs prepares the eye for the Hole before the music gets there.

#### Nerve Current

- Take 1: The kick's threes are fractures in groups of three across the reef's top edge, with two shorter ones closing each bar. The piano's right hand is a teal current ahead of the beat and the left hand a grey current on it; the bass is pressure that sinks the reef on each quarter.
- Take 2: The Ladder drawn as rising horizontal lines, one per chord.
- Take 3: Everything drawn as a single oscillating line whose thickness is the bass.
- Picked by Silt Index: Take 1 — fractures in threes over a pressure that pulses in fours shows the two floors at once.

### Round 2

#### Nerve Current

- Take 1: Round 1 take 1, but through the Drop the fracture groups regroup with the kit, from threes to twos to even quarters, and snap back to threes at A3.
- Take 2: Round 1 take 1, with the Ladder's contrary hands drawn as a teal current climbing and a grey one falling, meeting at bar 7.
- Take 3: Round 1 take 1, with nothing at all drawn during the Hole, not even the reef.
- Picked by Silt Index: Take 2 — the currents crossing to meet at bar 7 draw the Ladder's duet, and the meeting point marks the top before the Hole.

#### Silt Index

- Take 1: Round 1 take 1, but in the Hole the opening fills the whole centre of the frame and holds, with the reef's edges still visible at the sides.
- Take 2: Round 1 take 1, with the reef shifting right in the Drop.
- Take 3: Round 1 take 1, with a thin amber line along the reef's top edge only in Hook4.
- Picked by the group: Take 1 — the Hole drawn as a held black centre with the reef's edges still there is silence with consequences: you can see what it cut.

### Group decision

- Silt Index: Round 2, Take 1
- Nerve Current: Round 2, Take 2

The reef carries the groove's two floors, fractures in threes over pressure in fours, and its central opening widens through the Ladder while the two currents climb and fall to meet at bar 7. In the Hole the opening fills the centre and holds still, framed by the reef's edges. The Drop's fractures straighten with the kick, and A3 throws them back into threes.

### Scene

- **Scene:** hole-in-the-reef
- **Label:** HOLE / IN THE REEF
- **Palette:** #060c12, #525c5e, #2f8f86
- **Picture:** A black field with a reef of heavy, uneven slate bodies along the bottom edge and a black opening at its centre. Fractures run along the reef's top edge in groups of three, and two fine currents move above it. In quiet passages, and through the whole Hole, the frame holds the widened opening and the reef's edges with nothing moving. Without color it reads as grey masses around a black centre, with thin bright and dim lines above.
- **Motion:** Full: fractures crack in the kit's groups and heal within a beat, the reef sinks slightly on each bass quarter, and the opening widens one step per Ladder bar. Reduced: the fractures are fixed ticks that fade, and the opening changes width only at section boundaries. Still: each section holds the frame of its first bar, the Hole holding the widest opening, and the same score position always draws the same frame.

| Source | Visual behavior |
|---|---|
| Pax Lilt — drum kit | Fractures in groups of three, then two, along the reef's edge; they regroup through the Drop. |
| Mica Low — pitched electronic bass | Pressure that sinks the reef on each quarter note. |
| Iris Current — acoustic piano | A teal right-hand current ahead of the beat and a grey left-hand current on it; contrary in the Ladder. |
| Hole | The central opening fills the frame's centre and holds. |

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
