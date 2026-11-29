# Shoal in Sevens

```toml
[track]
album = "A-03"
band = "B-02"
number = 2
title = "Shoal in Sevens"
slug = "shoal-in-sevens"
key = "G dorian"
meter = "7/8"
tempo = "1/8=240"
length = "4:13"
composers = ["Mica Low"]
side = "A"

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

Wrote the riff first: an eight-bar bass sentence in 7/8, grouped 2+2+3, over a G dorian vamp of Gm9 and C9 that turns on Ebmaj7#11 and D7alt in bars 7–8. Bars 1–4 ask, bars 5–6 continue, bars 7–8 cadence. Then wrote the hook for piano in B flat, the relative major, over Bbmaj7, F/A, Ebmaj7 and Bbmaj7/D, ending on D7sus4 so it falls back into G. The form was intro, two verses and hooks, a Drop for kit and bass, a third verse, two hooks and an outro.

### Pass 2 — Mica Low

Our last records stayed in one modal colour for a whole track, and the review heard it. So I added a 16-bar Bridge that leaves the vamp for secondary dominants, G7 to Cm9 and D7#9 to Ebmaj7, with a diminished passing chord. I also put a 15-second free Air section for piano alone between the Drop and the third verse. I lengthened the Drop to 24 bars, all on Gm9 and C9, so the kit and bass have room.

## Composition

### Form

| Section | Bars | Meter | Texture and intensity | Open space |
|---|---|---|---|---|
| Intro | 8 | 7/8 | bass alone, the riff, mf | — |
| A1 | 16 | 7/8 | bass and kit, piano from bar 9, mf | — |
| Hook1 | 8 | 7/8 | full band, piano hook, f | — |
| A2 | 16 | 7/8 | bass and kit, piano answers, mf | — |
| Hook2 | 8 | 7/8 | full band, piano hook, f | — |
| Bridge | 16 | 7/8 | full band, mp rising | — |
| Drop | 24 | 7/8 | bass and kit, piano out, f | Pax Lilt and Mica Low trade over the vamp |
| Air | 15s | free | piano alone, pp, rubato | the whole section, Iris Current alone |
| A3 | 16 | 7/8 | bass and kit, piano answers, mf | — |
| Hook3 | 8 | 7/8 | full band, f | — |
| Hook4 | 8 | 7/8 | full band, ff | — |
| Outro | 8 | 7/8 | bass alone, mp to p | the bass takes the riff apart |

### Harmony

```chords
Intro  | Gm9 | C9 | Gm9 | C9 | Gm9 | C9 | Ebmaj7#11 | D7alt |
A1     | Gm9 | C9 | Gm9 | C9 | Gm9 | C9 | Ebmaj7#11 | D7alt |
       | Gm9 | C9 | Gm9 | C9 | Gm9 | C9 | Ebmaj7#11 | D7alt |
Hook1  | Bbmaj7 | F/A | Ebmaj7 | Bbmaj7/D | Cm9 | F13 | Bbmaj7 | D7sus4 |
A2 = A1
Hook2 = Hook1
Bridge | Bbmaj7 | G7 | Cm9 | F7 | Bbmaj7 | G7/B | Cm9 | D7#9 |
       | Ebmaj7 | Edim7 | Bbmaj7/F | G7b13 | Cm9 | F7 | Bbmaj7 | D7sus4 |
Drop   | Gm9 | % | % | % | C9 | % | % | % |
       | Gm9 | % | % | % | C9 | % | % | % |
       | Gm9 | % | % | % | C9 | % | % | % |
A3 = A1
Hook3 = Hook1
Hook4 = Hook1
Outro  | Gm9 | C9 | Gm9 | C9 | Gm9 | C9 | Gm9 | % |
```

**Verse.** G dorian: the C9's E natural is the dorian colour, and the Ebmaj7#11 in bar 7 borrows E flat from G aeolian just before the altered dominant.

**Hook.** The relative major, B flat, moving I–V6–IV–I6–ii–V, then D7sus4 to fall back into G.

**Bridge.** Secondary dominants: G7 to Cm9, D7#9 to Ebmaj7. Edim7 is a chromatic passing chord between Ebmaj7 and Bbmaj7/F, so the bass rises E flat, E, F.

**Drop.** No dominant at all, i to IV for 24 bars.

### Core rhythms

```rhythm
meter: 7/8 (2+2+3)  step: 1/8
kick  | x . . . x . . | x . . . x . . |
snare | . . X . . . o | . . X . . o . |
hat   | . x . x . x x | . x . x . x . |
bass  | x - x - x x x | x - . x x - x |
```

### Heads

```abc
X:1
T:Riff
M:7/8
L:1/8
Q:1/8=240
K:G dorian
G,,2 G,2 F, D, B,, | C,2 z E, G,2 B, | G,,2 G,2 A, B, D | C2 B, A, G,3 |
G,,2 D,2 F, G, A, | B,2 A, G, E,3 | _E,,2 B,,2 D, A, G, | D,,2 ^F,,2 C, _B,, z |]
```

```abc
X:2
T:Hook
M:7/8
L:1/8
Q:1/8=240
K:G dorian
V:RH
z d f2 a3 | z c a2 f3 | z g _e2 d3 | f2 d2 B3 |
z _e g2 d'3 | c'2 a2 d'3 | a2 f2 d3 | g4 z3 |]
V:LH
B,,3 F,2 A,2 | A,,3 C,2 F,2 | _E,,3 B,,2 G,2 | D,3 F,2 B,2 |
C,3 G,2 _E2 | F,,3 _E,2 A,2 | B,,3 F,2 D2 | D,3 A,2 C2 |]
```

The riff is the bass's head, grouped 2+2+3. The hook's left hand is grouped 3+2+2 against it.

### Lyrics

None — instrumental.

## Recording

### Round 1

#### Iris Current — acoustic piano

- Take 1: Stays out of the verses until A1 bar 9, then answers the riff with single left-hand notes on the three-group of each bar while the right hand waits for the hook. The hook is as written at mf. In the Air the right hand plays the riff's contour two octaves up at half speed.
- Take 2: Plays right-hand chord stabs on the three-group of every even verse bar and takes the hook in octaves. The Air is rubato chords, Bbmaj7 to D7sus4.
- Take 3: Doubles the riff two octaves up through A1, so bass and piano state the riff in unison, then drops out of A2 entirely. In the Air the left hand plays alone.
- Picked by Mica Low: Take 1 — the piano answering only in the three-group leaves the riff's first four eighths to me, and hearing my riff's contour slowed down in the Air tells me the band is listening to the bass.

#### Mica Low — pitched electronic bass

- Take 1: Plays the riff as written through every verse with a clean tone. The Drop is three eight-bar sentences, with the bite coming in from Drop bar 17.
- Take 2: Leaves out the riff's last note every fourth bar, a rest the band can feel. Under the hooks it holds long roots. It walks the Bridge's secondary dominants as roots and thirds. The Drop starts low and finishes two octaves up.
- Take 3: Plays the riff an octave higher with portamento between every note and a gritty tone. In the Outro it repeats bars 1–2 alone, fading.
- Picked by Pax Lilt: Take 2 — the missing last note every fourth bar leaves a hole I can fill or leave alone, and the long roots under the hook give the kit the whole floor to dance on.

#### Pax Lilt — drum kit

- Take 1: Plays the grid as written in every section. In the Drop the kit plays only in the bass's rests.
- Take 2: Keeps the verse grid but moves the snare from cell 3 to cell 4 in the hooks, so the hooks lean into a 3+4 feel against the bass's 2+2+3. It leaves every fourth bar's hole empty in the verses. In the Drop the toms answer the bass.
- Take 3: Plays the whole track in half time, snare once every two bars, kick on each downbeat only.
- Picked by Mica Low: Take 2 — the hooks' 3+4 snare pulls against my 2+2+3 just enough to feel like a lift, and the empty fourth-bar hole turns my rest into the whole band's rest.

### Round 2

#### Pax Lilt — drum kit

- Take 1: Round 1 take 2, but after the Air the kick re-enters alone for the first four bars of A3.
- Take 2: Round 1 take 2, with the hat on every eighth only in Hook3 and Hook4, so the last hooks are brighter.
- Take 3: Round 1 take 2, but the Drop is a call and response: two bars of kit alone, then two bars of bass alone, swapping six times.
- Picked by Mica Low: Take 3 — two bars each is long enough for a whole sentence, and a Drop where the kit and the bass never speak at once is the space the review asked for.

#### Mica Low — pitched electronic bass

- Take 1: Round 1 take 2, but the Outro takes the riff apart: each bar loses one more note from its end until only the downbeat G is left.
- Take 2: Round 1 take 2, and in Hook4 the bass sings the piano's hook a tenth below.
- Take 3: Round 1 take 2, with the Bridge an octave higher, above the piano's left hand.
- Picked by Iris Current: Take 1 — a riff that loses one note a bar ends the track in steps you can count along to, and the last downbeat G alone is a cadence with no chord at all.

#### Iris Current — acoustic piano

- Take 1: Round 1 take 1, but in Hook3 the right hand is an octave up, and the Air holds a low G in the left hand under the riff's contour.
- Take 2: Round 1 take 1, but in the Bridge the left hand plays only the guide tones, the thirds and sevenths, one note per bar, while the right hand stays silent. The Air is four short phrases of the riff's contour in the right hand alone.
- Take 3: Round 1 take 3's unison riff in A1, with the hook in octaves.
- Picked by the band: Take 2 — one guide tone per bar makes the Bridge's new chords audible without filling the texture, and four short phrases in the Air give the dance floor fifteen seconds to stand still.

### Band decision

- Iris Current — acoustic piano: Round 2, Take 2
- Mica Low — pitched electronic bass: Round 2, Take 1
- Pax Lilt — drum kit: Round 2, Take 3

The bass is the lead singer here, and every other choice gives it room. The piano answers only in the three-groups, the hook's snare pulls a 3+4 against the riff's 2+2+3, and in the Drop kit and bass never sound together. The Bridge's guide tones bring in harmony the band has not used before without crowding the riff. The Outro counts the riff down to one note. We named it for the way the riff moves: a shoal that turns together in groups of two, two and three. Shoal in Sevens.

## Mastery

The Night Operator sets the balance, tone, space, dynamics and loudness for this track. The bass leads, so its fundamental sits centred and slightly above the kick, with the kick's body cut at 60 Hz to leave the riff's low G clear. The piano is placed left of centre and stays dry. In the Drop the kit and bass alternate, and neither is compressed against the other, so each two-bar turn has the same weight. The Air keeps its full decay. Loudness range is about 10 LU. The rendering reference is -16 LUFS integrated, with true peak at most -1.2 dBTP.

## Visuals

### Round 1

#### Silt Index

- Take 1: A shoal of seven small dark bodies crosses the screen left to right, bunched two, two and three, each group moving on its own beat of the riff. The bodies thin out in the Air until one is left.
- Take 2: One long body that bulges where the bass's notes are and pinches at its rests, so the riff reads as a shape along the bottom edge.
- Take 3: The shoal circles a black void in the centre that widens in the Drop.
- Picked by Nerve Current: Take 1 — seven bodies in groups of two, two and three draw the meter itself, and the shoal thinning to one in the Air gives the silence something to count.

#### Nerve Current

- Take 1: The bass is pressure that turns the shoal: each riff note shifts its heading, and a rest leaves it gliding. The piano's two hands are two fine currents above, drawn only when they play, and the kit cracks fractures in the black between the bodies.
- Take 2: The riff is drawn as a dotted line along the bottom, one dot per note, and the shoal follows it.
- Take 3: The piano's hook is a bright braided line across the centre; the bass is drawn only as the shoal's speed.
- Picked by Silt Index: Take 1 — the shoal turning on bass notes makes the bass the one who leads, and drawing the piano only when it plays keeps the upper half black through the verses.

### Round 2

#### Nerve Current

- Take 1: Round 1 take 1, but in the Drop the shoal turns only in the bass's two-bar turns and holds still while the kit speaks, the fractures alone moving.
- Take 2: Round 1 take 1, with the hooks' 3+4 snare drawn as a fracture that lands a cell late each bar.
- Take 3: Round 1 take 1, with the Bridge's guide tones drawn as single short marks above the shoal, one per bar.
- Picked by Silt Index: Take 1 — kit and bass taking turns on screen is the call and response made visible, and a shoal that holds still while the drums talk is a body waiting.

#### Silt Index

- Take 1: Round 1 take 1, but the shoal loses one body per Outro bar, as the riff loses its notes, until one body remains low and right.
- Take 2: Round 1 take 1, with the shoal's bodies larger in the hooks and smaller in the verses.
- Take 3: Round 1 take 1, with a restrained amber body joining the shoal for Hook4 only.
- Picked by the group: Take 1 — the shoal shrinking one body a bar is the Outro's countdown drawn exactly, and the last body sitting off-centre keeps the frame unbalanced.

### Group decision

- Silt Index: Round 2, Take 1
- Nerve Current: Round 2, Take 1

The shoal is the riff: seven bodies in groups of two, two and three, turned by the bass and gliding through its rests. In the Drop it holds still while the kit's fractures speak and turns again on the bass's two bars. In the Outro it loses one body per bar, as the riff loses its notes, until one is left.

### Scene

- **Scene:** shoal-in-sevens
- **Label:** SHOAL / SEVENS
- **Palette:** #06121a, #3d5a5c, #2fa39a
- **Picture:** A deep blue-black field with a shoal of seven small slate bodies low on the screen, bunched two, two and three. Above them, two fine teal and grey currents appear only when the piano plays. In quiet passages the frame holds the shoal mid-turn with the upper two thirds black; in the Air, one body and a slow teal line. Without color the shoal reads as mid-grey shapes on black, and the currents as thin bright and dim lines.
- **Motion:** Full: the shoal turns on each bass note and glides through rests, and fractures crack between the bodies on kit hits and heal within a bar. Reduced: the shoal turns only on each bar's first bass note, and fractures are fixed ticks that fade. Still: each section holds the frame of its first bar, and the same score position always draws the same frame.

| Source | Visual behavior |
|---|---|
| Mica Low — pitched electronic bass | Turns the shoal's heading on each riff note; a rest lets it glide. Each Outro bar removes one body. |
| Iris Current — acoustic piano | Two fine currents above the shoal, drawn only while each hand plays. |
| Pax Lilt — drum kit | Fractures in the black between the bodies, one per scored hit, none on a rest. |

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
