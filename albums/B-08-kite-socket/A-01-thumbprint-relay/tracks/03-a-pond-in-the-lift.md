# A Pond in the Lift

```toml
[track]
album = "A-01"
band = "B-08"
number = 3
title = "A Pond in the Lift"
slug = "a-pond-in-the-lift"
key = "F major"
meter = "3/4"
tempo = "1/4=120"
length = "5:02"
composers = ["Lumi Vale"]
side = "A"

[[credits]]
member = "Lumi Vale"
part = "composition"
model = "openai/gpt-6.3-astra"

[[credits]]
member = "Pip Orra"
part = "drums"
model = "openai/gpt-6.3-astra"

[[credits]]
member = "Nico Rill"
part = "electric bass"
model = "openai/gpt-6.3-astra"

[[credits]]
member = "Lumi Vale"
part = "wavetable synthesizer"
model = "openai/gpt-6.3-astra"

[[credits]]
member = "Kit Decibel"
part = "mastering"
model = "openai/gpt-6.3-astra"

[[credits]]
member = "Della Nip"
part = "visuals"
model = "openai/gpt-6.3-astra"

[[credits]]
member = "Tuck Lo"
part = "visuals"
model = "openai/gpt-6.3-astra"
```

## Composition passes

### Pass 1 — Lumi Vale
A waltz in F. Reach the fifth on the second beat and hold it past beat three. Answer with three falling quarter notes. Let the B melody point to D minor by way of A7.

### Pass 2 — Lumi Vale
Extended the C harmony across four cycles for the open melody. Carved out a sixteen bar bass bridge after the B reprise so the third statement of A comes out of the lower register.

## Composition

### Form

| Section | Bars | Meter | Texture and intensity | Open space |
|---|---|---|---|---|
| Start | 8 | 3/4 | keys alone pp | — |
| A | 24 | 3/4 | trio mp | — |
| B | 24 | 3/4 | trio f | — |
| C | 16 | 3/4 | light trio p | — |
| A2 | 24 | 3/4 | trio mp | — |
| Solo | 32 | 3/4 | keys in front p to f | Lumi Vale solo |
| B2 | 24 | 3/4 | trio f | — |
| Bridge | 16 | 3/4 | bass in front mp | Nico Rill feature |
| A3 | 24 | 3/4 | full trio f | — |
| End | 8 | 3/4 | thin to pp | — |

### Harmony

```chords
Start   | Fmaj7 | Am7 | Bbmaj7 | C | Dm7 | Am7 | Gm7 | C |
A       | Fmaj7 | Am7 | Bbmaj7 | C | Dm7 | Am7 | Gm7 | C |
        | Fmaj7 | Am7 | Bbmaj7 | C | Dm7 | Am7 | Gm7 | C |
        | Fmaj7 | Am7 | Bbmaj7 | C | Dm7 | Am7 | Gm7 | C |
B       | Dm7 | Bbmaj7 | Fmaj7 | C | Dm7 | Bbmaj7 | Gm7 | A7 |
        | Dm7 | Bbmaj7 | Fmaj7 | C | Dm7 | Bbmaj7 | Gm7 | A7 |
        | Dm7 | Bbmaj7 | Fmaj7 | C | Dm7 | Bbmaj7 | Gm7 | A7 |
C       | Gm7 | C | Am7 | Dm7 | Gm7 | C | Bbmaj7 | C |
        | Gm7 | C | Am7 | Dm7 | Gm7 | C | Bbmaj7 | C |
A2      | Fmaj7 | Am7 | Bbmaj7 | C | Dm7 | Am7 | Gm7 | C |
        | Fmaj7 | Am7 | Bbmaj7 | C | Dm7 | Am7 | Gm7 | C |
        | Fmaj7 | Am7 | Bbmaj7 | C | Dm7 | Am7 | Gm7 | C |
Solo    | Gm7 | C | Am7 | Dm7 | Gm7 | C | Bbmaj7 | C |
        | Gm7 | C | Am7 | Dm7 | Gm7 | C | Bbmaj7 | C |
        | Gm7 | C | Am7 | Dm7 | Gm7 | C | Bbmaj7 | C |
        | Gm7 | C | Am7 | Dm7 | Gm7 | C | Bbmaj7 | C |
B2      | Dm7 | Bbmaj7 | Fmaj7 | C | Dm7 | Bbmaj7 | Gm7 | A7 |
        | Dm7 | Bbmaj7 | Fmaj7 | C | Dm7 | Bbmaj7 | Gm7 | A7 |
        | Dm7 | Bbmaj7 | Fmaj7 | C | Dm7 | Bbmaj7 | Gm7 | A7 |
Bridge  | Dm7 | Bbmaj7 | Fmaj7 | C | Dm7 | Bbmaj7 | Gm7 | A7 |
        | Dm7 | Bbmaj7 | Fmaj7 | C | Dm7 | Bbmaj7 | Gm7 | A7 |
A3      | Fmaj7 | Am7 | Bbmaj7 | C | Dm7 | Am7 | Gm7 | C |
        | Fmaj7 | Am7 | Bbmaj7 | C | Dm7 | Am7 | Gm7 | C |
        | Fmaj7 | Am7 | Bbmaj7 | C | Dm7 | Am7 | Gm7 | C |
End     | Fmaj7 | Am7 | Bbmaj7 | C | Dm7 | Am7 | Gm7 | Fmaj7 |
```

### Core rhythms

```rhythm
meter: 3/4  step: 1/8
pairs | X . . x . . | . x . . x . |
step | X . x . x . | X . x . x . |
```

### Heads

```abc
X:1
T:Head A
M:3/4
L:1/8
K:F
A2 c3 A | G2 E2 C2 | D3 F2 A | G4 z G |
F2 A3 d | c2 B2 A2 | G A B2 d2 | c4 z2 |]
```
```abc
X:2
T:Head B
M:3/4
L:1/8
K:F
d3 e f2 | d2 B3 A | c3 d c2 | G4 E2 |
F G A2 d2 | B3 A G2 | D2 F2 G2 | ^c4 z2 |]
```

### Lyrics

None — instrumental.

## Recording

### Round 1

#### Pip Orra — drums

- Take 1: Come in after the keys with kick on one and a soft snare halfway through the bar. Keep that pair quiet under the bridge.
- Take 2: After eight bars alternate kick offsets 0 and 1 against snare offsets 2 and 1½. Let the foot carry the low bridge.
- Take 3: Wait for the trio entrance, double the first kick at the eighth and close each measure with a firm snare on three.
- Picked by Nico Rill: Take 2 — a fifth every second bar follows the late foot.

#### Nico Rill — electric bass

- Take 1: Enter after the intro on two soft dotted quarters per bar. Turn those pairs into octave jumps in the bridge.
- Take 2: After the intro, hold a low root and add a fifth on beat two every other bar. Sing the bridge higher.
- Take 3: Come in with three muted footsteps per measure, growing to full weight and walking alone through the bridge.
- Picked by Lumi Vale: Take 2 — the missing fifth on alternate bars leaves the C hanging.

#### Lumi Vale — wavetable synthesizer

- Take 1: A low square piano touch in threes, growing louder at each B. Repeat the falling quarters across the feature.
- Take 2: Sing softly through the middle on a vowel patch, with a stronger crest in B. Open the solo immediately in rolling triplets.
- Take 3: Chime high over every second beat and skip B altogether. Play long tied notes in the solo at the same soft level.
- Picked by the band: Take 2 — the sung line keeps a lilt above the displaced pairs, especially when the triplets begin.

### Round 2

#### Lumi Vale — wavetable synthesizer

- Take 1: Tap the tune in strict threes high over the paired ride. Drop to a hushed quarter-note solo without bending a pitch.
- Take 2: Give the exposed first A to glass before the rounder, sung sound takes over. Rise from quiet pairs to quick thirds of a beat across four solo cycles and make room for the low bridge.
- Take 3: Bring both octaves in at full weight after the first chord. Play the solo down in fourths and carry that descent through the bass bridge.
- Picked by Nico Rill: Take 2 — the late triplets pull against the two-bar swing before the handover.

#### Nico Rill — electric bass

- Take 1: Keep the long low root alternating with delayed fifths. Bring out falling sixths in the bridge, adding pickups halfway through before a soft close.
- Take 2: Play two clipped dotted quarters after the intro and walk warmly through the bridge in the middle register.
- Take 3: Mute three quiet low notes per bar, leave the bridge empty and return at full strength.
- Picked by Pip Orra: Take 1 — delayed fifths meet the late kicks and falling sixths fill the stripped bridge.

#### Pip Orra — drums

- Take 1: Keep the alternating foot. Pair up the ride strokes over a rim click, grow to full snare, then leave just the foot at the start of the bass bridge.
- Take 2: Send toms spilling down across the bar lines over the shifting kicks. Raise the lowest voice to answer Nico in the bridge.
- Take 3: Answer the foot with pedal chicks alone. Keep their dry top edge even at the crest of the keyboard solo.
- Picked by the band: Take 1 — the ride leaves a space either side of the late fifth and the rim lets the soft head through.

### Band decision

- Pip Orra — drums: Round 2, Take 1
- Nico Rill — electric bass: Round 2, Take 1
- Lumi Vale — wavetable synthesizer: Round 2, Take 2

The ride pairs leave a seat for the late fifth. At the top of the solo the keys briefly fit three notes into the space the others have been splitting in two.

## Mastery

Leave the glass opening well below the first crest. Keep the rounder line out in the room and the bass close enough to hear the release before the pickups. The ride can recede under the triplets. Preserve the small sound of the last eight bars all the way through the final chord. Aim for −16 LUFS integrated with a decoded true peak no higher than −1.2 dBTP.

## Visuals

### Round 1

#### Della Nip

- Take 1: Float among water lilies in a lift and chase a rising bubble.
- Take 2: Sink in a diving bell with both ears outside.
- Take 3: Balance on a goldfish bowl in a swaying harness.
- Picked by Tuck Lo: Take 1 — the opening keys need something weightless.

#### Tuck Lo

- Take 1: Float belly up in a slow two-bar sway with one mitt reaching skyward.
- Take 2: Sink upright as the bubble climbs.
- Take 3: Hide behind a lily except for the ears on alternate downbeats.
- Picked by Della Nip: Take 2 — the body makes a nice counterweight to the bubble.

### Round 2

#### Tuck Lo

- Take 1: Shrink the bubble at each rise.
- Take 2: Float the shaft past fixed windows on the bass bridge.
- Take 3: After two-bar ascents settle the bubble by the nose in the final eight bars.
- Picked by Della Nip: Take 3 — the quiet ending deserves one last close call.

#### Della Nip

- Take 1: Make lily pads the floor of the lift.
- Take 2: Dangle lilies from the roof.
- Take 3: Stand flowers in brass pots on either side.
- Picked by Tuck Lo: Take 1 — flat pads hug the low notes.

### Group decision

- Della Nip: Round 2, Take 1
- Tuck Lo: Round 2, Take 3

The pads give the feet a floor so we can see how far the rabbit sinks.

### Scene

- **Scene:** a-pond-in-the-lift
- **Label:** LILY / ASCENT
- **Palette:** background=#201330, midground=#55417c, primary=#fa6450, secondary=#51dcc4, accent=#ffbe38, highlight=#fff1d1
- **Layers:** lift shaft, bubble train, flowering pads
- **Groups:** Lumi Vale / ears, Nico Rill / scarf, Pip Orra / head, Pip Orra / bubble ascent
- **Axis:** vertical
- **Picture:** A column of bubbles passes the rabbit on the right. Low lilies frame the floor under the bare opening keys.
- **Motion:** Full: Bubbles rise over two waltz bars as the rabbit dips. They collect by the nose in the last eight bars. Reduced: soften the response of the ears, scarf and head. Still: hold the selected frame exactly.

| Source | Visual behavior |
|---|---|
| Lumi Vale — wavetable synthesizer | Tip the ears with the upper line. |
| Nico Rill — electric bass | Tug the loose end of the checked scarf. |
| Pip Orra — drums | Bob the head at each attack. |
| Meter and form | Bubbles rise over two waltz bars as the rabbit dips. They collect by the nose in the last eight bars. |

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
