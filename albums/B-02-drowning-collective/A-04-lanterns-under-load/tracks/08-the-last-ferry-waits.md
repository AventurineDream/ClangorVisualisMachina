# The Last Ferry Waits

```toml
[track]
album = "A-04"
band = "B-02"
number = 8
title = "The Last Ferry Waits"
slug = "the-last-ferry-waits"
key = "B major"
meter = "5/4"
tempo = "1/4=100"
length = "6:00"
composers = ["Mica Low"]
side = "D"

[[credits]]
member = "Mica Low"
part = "composition"
model = "openai-codex/gpt-6.1-sol"

[[credits]]
member = "Iris Current"
part = "acoustic piano"
model = "openai-codex/gpt-6.1-sol"

[[credits]]
member = "Mica Low"
part = "pitched electronic bass"
model = "openai-codex/gpt-6.1-sol"

[[credits]]
member = "Pax Lilt"
part = "drum kit"
model = "openai-codex/gpt-6.1-sol"

[[credits]]
member = "The Night Operator"
part = "mastering"
model = "openai-codex/gpt-6.1-sol"

[[credits]]
member = "Cedar Loom"
part = "visuals"
model = "openai-codex/gpt-6.1-sol"

[[credits]]
member = "Spore Atlas"
part = "visuals"
model = "openai-codex/gpt-6.1-sol"
```

## Composition passes

### Pass 1 — Mica Low

Mica Low writes the eight-bar bass sentence and two staggered piano lines in five, with a sixteen-bar turn in seven for compression and a free coda for the last cadence.

### Pass 2 — Mica Low

Mica Low changes the middle of Long Wake to E minor and holds an A natural within Homeward, letting the major head admit a darker upper neighbor before the tonic settles.

### Pass 3 — Mica Low

Mica Low extends the final lift through a G-sharp minor region and opens it into B major after the second cadence, so the strongest pulse can arrive before the final drop to stillness.

## Composition

### Form

| Section | Bars | Meter | Texture and intensity | Open space |
| --- | --- | --- | --- | --- |
| Salt Line | 8 | 5/4 | Long and clear, pp | — |
| Long Wake | 16 | 5/4 | Head at speaking level, p to mp | — |
| Gather | 24 | 5/4 | Increasing pulse, mp to mf | — |
| Open Ferry | 24 | 5/4 | Breathing room, p to mf | Piano improvisation over changing chords |
| Tight Turn | 16 | 7/8 @ 1/4=105 | Narrow pulses, mf to f | — |
| Homeward | 24 | 5/4 | Full height then release, f to p | — |
| Bank | 8 | 5/4 | Fading gates, pp | — |
| Last Water | 16s | free | One final phrase, ppp | The whole coda |

### Harmony

```chords
Salt Line | Bmaj9 | % | G#m9 | % | Emaj7 | Em6 | F#7sus4 | Bmaj9 |
Long Wake | Bmaj9 | G#m9 | Emaj7 | F#7sus4 | Bmaj9 | C#m9 | F#7 | Bmaj9 |
          | Emaj7 | Em6 | B/D# | G#m7 | C#m9 | Em6 | F#7sus4 | F#7 |
Gather | Bmaj9 | Emaj7 | B/D# | G#m9 | C#m9 | Emaj7 | F#7 | Bmaj9 |
       | G#m9 | Emaj7 | C#m9 | F#7sus4 | G#m9 | B/F# | Em6 | F#7 |
       | Emaj7 | B/D# | C#m9 | Em6 | B/F# | G#m7 | F#7sus4 | F#7 |
Open Ferry | Bmaj9 | G#m9 | Emaj7 | F#7sus4 | Bmaj9 | C#m9 | F#7 | Bmaj9 |
           | Emaj7 | E6 | Em6 | B/D# | G#m9 | C#m9 | F#7 | Bmaj9 |
           | B7sus4 | Amaj7 | Em6 | Bmaj9 | C#m9 | G#m7 | F#7sus4 | F#7 |
Tight Turn | G#m9 | % | Emaj7 | % | C#m9 | Em6 | F#7sus4 | F#7 |
           | Bmaj9 | Amaj7 | Emaj7 | Em6 | B/D# | C#m9 | F#7 | F#7sus4 |
Homeward | B7sus4 | Amaj7 | Emaj7 | F#7sus4 | Bmaj9 | C#m9 | F#7 | Bmaj9 |
         | G#m9 | Emaj7 | C#m9 | F#7sus4 | G#m9 | B/F# | Em6 | F#7 |
         | Bmaj9 | G#m9 | Emaj7 | F#7sus4 | Bmaj9 | C#m9 | F#7 | Bmaj9 |
Bank | Bmaj9 | % | G#m9 | Emaj7 | Em6 | B/F# | F#7sus4 | Bmaj9 |
```

E minor borrows G natural from the parallel minor while B and F-sharp stay common. The A natural in the first Homeward cell tilts B toward Mixolydian before A-sharp returns at the F-sharp cadence. The G-sharp minor pocket in the second cell carries the push inside the final phase.

### Core rhythms

```rhythm
meter: 5/4 (3+2)  step: 1/8
kick | x . . . . . . x . . |
snare | . . . . . . X . . o |
offbeat | . x . x . . . x . x |
```

```rhythm
meter: 7/8 (2+2+3)  step: 1/16
kick | X . . . . . . . . x . . . . |
snare | . . . . . . . . X . . . . o |
hat | . . x . . . x . . . x x x . |
```

### Heads

```abc
X:1
T:Long Wake piano head
M:5/4
L:1/8
K:B
V:RH
f3 d2 c3 B2 | z2 B2 d2 e4 | g3 f2 e5 | c4 z2 B4 |
f3 d2 c3 B2 | z2 e3 g2 f3 | c2 e3 d2 c3 | B8 z2 |]
V:LH
D5 z2 F3 | G,3 B,2 F4 z | z2 E3 G2 B3 | F,4 E3 C3 |
D3 F5 z2 | C3 E2 B,5 | F,3 C3 A,4 | D3 C2 B,5 |]
```

```abc
X:2
T:Salt Line bass head
M:5/4
L:1/8
K:B
B,,4 F,2 z2 C2 | G,,3 B,,2 F,3 z2 | E,4 G,2 B,4 | F,3 C3 B,4 |
B,,4 F,2 z2 D2 | C,3 E,2 G,3 z2 | F,4 E,2 A,4 | B,,8 z2 |]
```

### Lyrics

None — instrumental.

## Recording

### Round 1

#### Iris Current — acoustic piano

- Take 1: Wait until Salt Line bar five, then enter pp with a soft-pedal upper answer. Keep the left hand in long low tones through Long Wake. Improvise only in the upper register in Open Ferry and hold the upper head through Tight Turn.
- Take 2: Let the bass have Salt Line bars one through four alone. Give the left-hand first answer in the tenor and use mid-to-high legato for the other voice. Use a two-note fragment at a time in Open Ferry and leave every fourth bar empty. Let the right gate coast over Homeward's faster attacks.
- Take 3: Wait until bar five and play a short middle-register echo at mp. Give the left hand the head rhythm while the right makes an offbeat answer, devote Open Ferry to long left-hand turns, and play the final cadence two octaves apart.
- Picked by Mica Low: Take 2 — the tenor answer comes after the exposed bass opening and the piano leaves a real gap every four bars.

#### Mica Low — pitched electronic bass

- Take 1: Begin alone and bend to a centered low B as the first gate settles. Keep Long Wake's second half reserved, slide slowly between the Open Ferry harmonies, and play the Homeward return in a clear low register. Release a last B after the others reach stillness.
- Take 2: Begin the Salt Line head with four unaccompanied low bars and give the two rests between tones their full length. Keep the low line clear when the piano answers in bar five. In Open Ferry answer only after Iris Current's four-bar gaps. Add upper partials in Tight Turn, bring the same question back in Homeward around F-sharp2, and end the coda with F-sharp descending to low B.
- Take 3: State the Salt Line head an octave higher at mp with clipped attacks, then drop below Iris Current in Long Wake. Play short pickups around Open Ferry and let only the top edge rasp on Homeward's G-sharp minor phrase. Leave Last Water to the piano.
- Picked by Pax Lilt: Take 2 — the bare opening exposes the shape and the higher return changes the shape's weight while leaving the floor clear.

#### Pax Lilt — drum kit

- Take 1: Use brushes at p from Salt Line bar seven, sliding the sweep away at the head's rests. Let the Open Ferry turn pass under a small swish per phrase and answer Homeward's A natural section with one hard cross-stick before dropping back to brushes.
- Take 2: Enter after the opening bass sentence with a dry cross-stick on eighth seven and a soft foot hat off the quarter. Keep Open Ferry at p with two cross-sticks for every four bars. Use quick doubles at the end of Tight Turn and let Homeward come up to f on a broad snare and a single floor-tom answer.
- Take 3: Answer late in Salt Line with dry closed-hat eighths and use a short 3+2 kick cell at mp. Pull both feet away during the piano turns and start sixteenth-note hat cells late in each Homeward phrase before tapering to nothing.
- Picked by the band: Take 2 — the cross-stick lets the bare first line register and the compact doubles mark the final lift.

### Round 2

#### Pax Lilt — drum kit

- Take 1: Leave the bass entrance exposed. Use heel hat and cross-stick in Long Wake, wait through every fourth Open Ferry bar, and land the Tight Turn return with snare to low tom across the Homeward pickup. Continue at mf for eight bars and then flatten the beat into isolated rim contacts.
- Take 2: Retain the dry Round 1 offbeats until the final four Tight Turn bars, then fit one closed-hat double and one snare-to-rim answer into every other bar. Start Homeward with the downbeat empty, enter f on eighth seven, and use one compact floor-tom double before the next cadence. Remove the kit after Bank bar three.
- Take 3: Enter with a lightly tapped bell after the bass gate, leave Open Ferry to the piano, and play the three-group Tight Turn with kick and rim. Keep Homeward below mf until the second tonal turn, then switch to a dry backbeat on the floor tom.
- Picked by Mica Low: Take 2 — the upbeat doubles mark the shortened meter and the missing first downbeat lets the returned bass question arrive by itself.

#### Mica Low — pitched electronic bass

- Take 1: Over the Round 1 cross-stick keep every Salt Line attack square and let the B and F-sharp sustain. Play Open Ferry replies with thin upper harmonics at mp. In Homeward soften the high contour, then place a dry low F-sharp to B cadence across the last two coda gestures.
- Take 2: Delay Salt Line's B until the last eighth and lengthen a low note against the first round's offbeats. Keep Open Ferry cadences brief and let the upper harmonics break into grain during Tight Turn. Return low in Homeward and stop the bass at Bank bar eight.
- Take 3: Keep the Salt Line head around B2 with a gentle onset and play legato replies after the Open Ferry phrases. In Homeward climb a sixth above the starting register and leave the final cadence to a decaying single B.
- Picked by Iris Current: Take 1 — the straight opening attacks make the first piano entrance feel late in the right way and the thinner return leaves the held treble clear.

#### Iris Current — acoustic piano

- Take 1: Wait out the bass alone in Salt Line and play the first upper notes pp in the middle register. Take the right hand an octave up inside Open Ferry and use four-bar gaps. Keep the left line low at the Homeward return and let the final B decay on its own.
- Take 2: Preserve the first four Salt Line bars with only bass. Answer in tenor, keep a held right note against an advancing left line when Long Wake borrows E minor, and in Open Ferry send two-note questions into every second gap. Start Homeward with the left-hand version of the contour while the treble holds, then release the treble before the last two bass notes.
- Take 3: Join Salt Line in the fifth bar with a high offbeat note and gradually lower the left-hand reply into the preceding bass octave. Put the Open Ferry space into repeated rising pairs at mf and leave the final part of Homeward to bass and kit.
- Picked by the band: Take 2 — the tenor line returns into the gap left by the snare and the held treble lets the bass complete the last two notes.

### Band decision

- Iris Current — acoustic piano: Round 2, Take 2
- Mica Low — pitched electronic bass: Round 1, Take 2
- Pax Lilt — drum kit: Round 2, Take 2

The exposed bass question and its raised return give Iris Current two different places to answer. Pax Lilt clears the return downbeat and drops out before the exposed low cadence.

## Mastery

The Night Operator centers the opening bass and leaves its rests near room level. Keep the piano-derived tail under the held upper gate, bias the cross-stick toward the center, and preserve the step up in energy at Homeward without squeezing the dynamics. Lower the texture before the final F-sharp to B. Guide the render toward −16 LUFS integrated, at most −1.2 dBTP, and around 12 LU of range.

## Visuals

### Round 1

#### Cedar Loom

- Take 1: Set a moss-rooted quay to either side of a deep blue river. Stage the curved monkeys with long bent arms and the green helmeted army toys on square stands at the center of one shared half-moon ferry, holding the same mooring loops.
- Take 2: Put a narrow raft between a pair of hollow trunks. Let the monkeys hang by their curved arms from the forward rail while the block-helmeted toys coil ropes on the same deck.
- Take 3: Look down on a comb of roots pinned to one bank and a pale ferry rectangle beside it. Group the rounded monkeys and squared green figures around the same small game of tiled counters on deck.
- Picked by Spore Atlas: Take 1 — the two quiet banks frame the arrival and both kinds of toy occupy the same readable shape.

#### Spore Atlas

- Take 1: Drive river depth from bass pitch and let falling kit onsets add two ridges to the roof. Set the ferry's position only on the last note of the bass sentence and hold the whole scene after the coda cadence.
- Take 2: Move the ferry across the gap only during notated bass gates. Let the upper piano draw a suspended line and the left answer add a shore rung. Send two narrow wake trails downstream on kick and rim onsets.
- Take 3: Leave the ferry at center and move water ribbons from the note lengths. Let the kit decide their density and use the piano part to pull rope diagonals toward either bank.
- Picked by the group: Take 2 — the gates give the ferry a reason to wait, and the two piano gestures each have a separate mark.

### Round 2

#### Spore Atlas

- Take 1: Use written gates and fixed section windows to move the ferry sideways across the river. Index each piano register into a separate set of rungs. Tie kick and rim onsets to geometric wakes and limit the remaining trails after Bank.
- Take 2: Keep the travel in the lower third, draw the pianist's two lines as bilateral waterbands, and advance the ferry on attack only. Let the last bass B freeze the wake at the near quay.
- Take 3: Use bass gate length to slide the ferry one column on either side of a fixed mooring. Place piano pitches in separate kinds of rope decoration while the kit opens geometric gaps to the river floor.
- Picked by Cedar Loom: Take 1 — the fixed windows make the full crossing readable even at half travel and leave the final mooring stable.

#### Cedar Loom

- Take 1: Flatten the ferry arc and bring the two root quays close enough to frame the rails in quiet passages. Give all curved monkeys long reach and all helmeted army toys short square legs. Keep their shared ropes on the forward deck.
- Take 2: Open a wide blue star channel between two dark comb roots. Draw the half-moon ferry with a pale double edge. Place arched tail-hooks beside solid helmet and pedestal shapes along a warm strip on the shared deck.
- Take 3: Put a short divided root roof over the far quay and arrange both toy families around an outlined lantern box in the ferry center. Keep the boat's upper outline visible when the river's wake lines settle.
- Picked by the group: Take 2 — the pale double edge and contrasting silhouettes survive the dim colors and shape the last moored picture.

### Group decision

- Cedar Loom: Round 2, Take 2
- Spore Atlas: Round 2, Take 1

The fixed dark banks give the wide ferry one clear line of travel, and its common deck remains a finished picture once the held bass ends.

### Scene

- **Scene:** two-banks-one-ferry
- **Label:** TWO BANKS / ONE FERRY
- **Palette:** background=#091b30, midground=#2c4273, primary=#9fe58c, secondary=#ff80ad, accent=#4fcbd3, highlight=#ffe3a1
- **Layers:** dark comb roots, star channel, ferry and passengers, mooring rungs, short wakes
- **Groups:** Iris Current / overhead mooring line, Iris Current / comb-root rungs, Mica Low / ferry and passengers, Pax Lilt / short wakes
- **Axis:** horizontal
- **Picture:** Two fixed comb-root quays face each other across a star-blue channel. A pale double-edged ferry carries coral barrel-link monkeys and green helmeted toy army figures passing the same ropes and waving. The monkeys' open crescents and long hooked arms remain distinct from solid stepped helmets, rectangular bases and short legs without color. The quiet opening shows the ferry tied at one end, and the still coda holds it at the other.
- **Motion:** Full: route the ferry along the transverse channel in fixed score windows, integrating capped travel over the bass gates and retaining intermediate positions across rests. The kit creates wakes of fixed size that spread and expire after four eighths. Reduced: halve within-window travel and mute every other wake geometrically, keeping both endpoints. Still: hold the exact scene at the selected score tick, including the tied ferry during Last Water. Use score time directly for every position and maintain the listed palette at constant brightness.

| Source | Visual behavior |
|---|---|
| Iris Current — acoustic piano | Right-hand gates extend a thin overhead mooring line and left-hand pitch steps place the bank's rungs independently. |
| Mica Low — pitched electronic bass | Allowed note gates advance the boat along the channel, pitch selects one of two deck heights, and the last low B ties the ferry to the far quay. |
| Pax Lilt — drum kit | Kick and cross-stick onsets place short paired wakes with different orientations. Empty attacks leave open water and the final two bass tones cross the settled surface. |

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
