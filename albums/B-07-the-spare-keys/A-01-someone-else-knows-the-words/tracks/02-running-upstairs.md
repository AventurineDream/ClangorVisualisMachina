# Running Upstairs

```toml
[track]
album = "A-01"
band = "B-07"
number = 2
title = "Running Upstairs"
slug = "running-upstairs"
key = "D minor"
meter = "4/4"
tempo = "1/4=152"
length = "6:21"
composers = ["Iris Current"]
side = "A"

[[credits]]
member = "Iris Current"
part = "composition"
model = "openai/gpt-6.3-astra"

[[credits]]
member = "Iris Current"
part = "acoustic piano"
model = "openai/gpt-6.3-astra"

[[credits]]
member = "Vera Rosin"
part = "violin"
model = "openai/gpt-6.3-astra"

[[credits]]
member = "Mira Fern"
part = "harp"
model = "openai/gpt-6.3-astra"

[[credits]]
member = "Calder Mallet"
part = "saturated marimba"
model = "openai/gpt-6.3-astra"

[[credits]]
member = "Olin Reed"
part = "bass clarinet"
model = "openai/gpt-6.3-astra"

[[credits]]
member = "Rook Halliday"
part = "banjo"
model = "openai/gpt-6.3-astra"

[[credits]]
member = "Rowan Field"
part = "mastering"
model = "openai/gpt-6.3-astra"

[[credits]]
member = "Lena Memory"
part = "visuals"
model = "openai/gpt-6.3-astra"

[[credits]]
member = "Nerve Current"
part = "visuals"
model = "openai/gpt-6.3-astra"

[[credits]]
member = "Pip Ferrule"
part = "visuals"
model = "openai/gpt-6.3-astra"
```

## Composition passes

### Pass 1 — Iris Current
Start on two clipped Ds and set the next A half a beat late. Let the relative major make a long sweeping answer to the climb.

### Pass 2 — Iris Current
Start without an introduction and slip the quiet changes in before the big answer. Lengthen Open to six cycles so each solo has three attempts at the stairs.



## Composition

### Form

| Section | Bars | Meter | Texture and intensity | Open space |
|---|---|---|---|---|
| A | 32 | 4/4 | four-bar calls mf | — |
| C | 24 | 4/4 | spaced sustained notes pp | — |
| B | 32 | 4/4 | broad replies f | — |
| Open | 48 | 4/4 | paired features mp to f | Rook Halliday then Calder Mallet (24 bars each) |
| A2 | 32 | 4/4 | lighter relay p | — |
| B2 | 32 | 4/4 | full relay ff | — |
| A3 | 24 | 4/4 | return f | — |
| End | 16 | 4/4 | thinning to p | — |

### Harmony

```chords
A       | Dm7 | Bb | F | C | Dm7 | Gm7 | A7 | Dm7 |
        | Dm7 | Bb | F | C | Dm7 | Gm7 | A7 | Dm7 |
        | Dm7 | Bb | F | C | Dm7 | Gm7 | A7 | Dm7 |
        | Dm7 | Bb | F | C | Dm7 | Gm7 | A7 | Dm7 |
C       | Bb | C | Dm7 | Dm7 | Gm7 | Bb | A7 | A7 |
        | Bb | C | Dm7 | Dm7 | Gm7 | Bb | A7 | A7 |
        | Bb | C | Dm7 | Dm7 | Gm7 | Bb | A7 | A7 |
B       | F | C | Bb | F | Gm7 | Dm7 | A7 | A7 |
        | F | C | Bb | F | Gm7 | Dm7 | A7 | A7 |
        | F | C | Bb | F | Gm7 | Dm7 | A7 | A7 |
        | F | C | Bb | F | Gm7 | Dm7 | A7 | A7 |
Open    | Bb | C | Dm7 | Dm7 | Gm7 | Bb | A7 | A7 |
        | Bb | C | Dm7 | Dm7 | Gm7 | Bb | A7 | A7 |
        | Bb | C | Dm7 | Dm7 | Gm7 | Bb | A7 | A7 |
        | Bb | C | Dm7 | Dm7 | Gm7 | Bb | A7 | A7 |
        | Bb | C | Dm7 | Dm7 | Gm7 | Bb | A7 | A7 |
        | Bb | C | Dm7 | Dm7 | Gm7 | Bb | A7 | A7 |
A2      | Dm7 | Bb | F | C | Dm7 | Gm7 | A7 | Dm7 |
        | Dm7 | Bb | F | C | Dm7 | Gm7 | A7 | Dm7 |
        | Dm7 | Bb | F | C | Dm7 | Gm7 | A7 | Dm7 |
        | Dm7 | Bb | F | C | Dm7 | Gm7 | A7 | Dm7 |
B2      | F | C | Bb | F | Gm7 | Dm7 | A7 | A7 |
        | F | C | Bb | F | Gm7 | Dm7 | A7 | A7 |
        | F | C | Bb | F | Gm7 | Dm7 | A7 | A7 |
        | F | C | Bb | F | Gm7 | Dm7 | A7 | A7 |
A3      | Dm7 | Bb | F | C | Dm7 | Gm7 | A7 | Dm7 |
        | Dm7 | Bb | F | C | Dm7 | Gm7 | A7 | Dm7 |
        | Dm7 | Bb | F | C | Dm7 | Gm7 | A7 | Dm7 |
End     | Dm7 | Bb | F | C | Dm7 | Gm7 | A7 | Dm7 |
        | Dm7 | Bb | F | C | Dm7 | Gm7 | A7 | Dm7 |
```

### Core rhythms

```rhythm
meter: 4/4  step: 1/8
jab | X x . x . . X . |
```

### Heads

```abcX:1
T:Head A
M:4/4
L:1/8
K:Dm
d d z A z2 c2 | B2 A F3 z2 | c c z A z2 G2 | E2 G c3 z2 | d d z A z2 f2 | g2 f d3 B2 | ^c2 A2 e2 ^c2 | d4 z4 |]
```

```abc
X:2
T:Head B
M:4/4
L:1/8
K:Dm
A2 c2 f4 | e d c2 G4 | F3 G B2 d2 | c4 A2 z2 | B A G2 d4 | f2 e d A4 | e2 ^c2 A B ^c2 | A6 z2 |]
```

### Lyrics

None — instrumental.

## Recording

### Round 1

#### Iris Current — acoustic piano

- Take 1: Spring off repeated short notes with the thumb, catch the gaps with isolated low fifths, then sit out the first banjo break for contrast.
- Take 2: Keep a long low D against the jabs, pedal across the banjo break and give the last answer entirely to the left hand.
- Take 3: Pound repeated upper thirds at full strength, turn the open section into a running bass chase, then disappear after B2.
- Picked by Vera Rosin: Take 1 — Isolated fifths leave room for the banjo attack.

#### Vera Rosin — violin

- Take 1: Bounce the bow twice and catch the late offbeat.
- Take 2: Slide into the second jab from below.
- Take 3: Hold the first D until the harmony changes.
- Picked by Mira Fern: Take 1 — Both bow jumps leave space for my delayed pluck.

#### Mira Fern — harp

- Take 1: Echo the jabs with two short offbeat plucks.
- Take 2: Sustain a soft D through both jabs.
- Take 3: Mirror the banjo in rising sixths.
- Picked by Calder Mallet: Take 1 — gives the two short attacks an offbeat echo after the first jab.

#### Calder Mallet — saturated marimba

- Take 1: Bite twice on one fifth under the jab, take the tune high and answer the banjo with a rising broken chord after its break.
- Take 2: Play the tune low and smooth. Shadow every banjo jab, then pound descending octaves through the second half of Open.
- Take 3: Whisper an upper grace note before each phrase, then build a continuous rattling sixteenth roll across the last 24 solo bars.
- Picked by Olin Reed: Take 1 — sets a repeated fifth against my moving pair and lets the banjo finish before the rising answer.

#### Olin Reed — bass clarinet

- Take 1: Hold each jab until the next, then play long low D pedals under the banjo.
- Take 2: Drop the tune an octave and tongue the repeated jabs short, sitting out both soloists.
- Take 3: Float the first attack in the upper register and shadow Calder in parallel thirds.
- Picked by Rook Halliday: Take 2 — clears both solo halves for the switch from banjo jabs to marimba.

#### Rook Halliday — banjo

- Take 1: Hammer the high repeated D hard and hold it as a pedal through Open.
- Take 2: Clip the double jab, then take the first half of Open in gradually louder rolls starting on the root.
- Take 3: Soften the second jab and spend Open trading low chord chops with Calder.
- Picked by the band: Take 2 — The clipped double jab gives the growing roll a clear starting point before Calder takes over.

### Round 2

#### Rook Halliday — banjo

- Take 1: Keep the first root pair for all three circuits, fading before the marimba.
- Take 2: Jump immediately to full eighths and keep the drone loud to the very end.
- Take 3: Start the second circuit on the third, fill the gaps in the last circuit from the octave down and leave two beats for Calder.
- Picked by Olin Reed: Take 3 — The roll comes down from the octave and gives Calder two clear beats to gather his first climb.

#### Olin Reed — bass clarinet

- Take 1: Push the A7 answer forward onto beat one to brace the cadence.
- Take 2: Catch only the second jab under other heads and stretch it to the bar line.
- Take 3: Answer from the root to the fifth on the and of three and beat four, both under a third of a beat.
- Picked by Calder Mallet: Take 3 — clips the fifth on four in time for the next double jab.

#### Calder Mallet — saturated marimba

- Take 1: Leave the banjo alone, then alternate short rising and falling jabs. Lift the middle eight of my break one chord step, growing louder even as each fourth bar shrinks to two notes. Keep the backing double hit low.
- Take 2: Chase the banjo with quiet high jabs, then accelerate to four hammered repetitions of each chord tone through my break.
- Take 3: Play the jab in the bass with a soft second strike. Invert the solo into a slow descending line with long ringing ends.
- Picked by Mira Fern: Take 1 — Cutting every fourth bar to two jabs gives the rising break a breath.

#### Mira Fern — harp

- Take 1: Double each jab an octave lower.
- Take 2: Keep only the falling fifth in B.
- Take 3: Add a delayed third strike after the pair, damping all three.
- Picked by Vera Rosin: Take 3 — The damped third strike catches the bow's offbeat.

#### Vera Rosin — violin

- Take 1: Keep only the second jab under the banjo.
- Take 2: Shorten the head to seven tenths and tap three replies at half, one and two and a half beats.
- Take 3: Chase the marimba through the last eight Open bars.
- Picked by Iris Current: Take 2 — Three short replies make the gap after the jab easy to count.

#### Iris Current — acoustic piano

- Take 1: Keep the repeated notes soft and round. Answer every banjo gesture with a chord a beat later.
- Take 2: Cut the jabs just past half length, leave the first twenty-four Open bars empty and mark every fourth bar beneath the marimba.
- Take 3: Give the rising tune to the left hand and keep the right hand on the last offbeat of every Open bar.
- Picked by the band: Take 2 — Clearing the first twenty-four bars lets the banjo speak without doubled attacks.

### Band decision

- Iris Current — acoustic piano: Round 2, Take 2
- Vera Rosin — violin: Round 2, Take 2
- Mira Fern — harp: Round 2, Take 3
- Calder Mallet — saturated marimba: Round 2, Take 1
- Olin Reed — bass clarinet: Round 2, Take 3
- Rook Halliday — banjo: Round 2, Take 3

Each banjo roll surrenders a little more of its ending. By the third turn the marimba can start its climb at full strength without losing either jab.

## Mastery

Bring the short banjo attacks up to meet the harder mallet tone. Keep the rolls close, with the smallest room send of the six. As the last roll thins, resist raising the floor. The space at the end of each turn is what gives the next pair of attacks its weight. Leave 2.05 seconds after the last bar. Target −16 LUFS integrated and a decoded peak no higher than −1.2 dBTP.

## Visuals

### Round 1

#### Lena Memory

- Take 1: Cut a straight ink line short at 6.316 seconds.
- Take 2: Bow a line across the join as Rook passes to Calder.
- Take 3: Print six separate footprints at the change.
- Picked by Nerve Current: Take 2 — the old voice stays in view as Rook passes to Calder.

#### Nerve Current

- Take 1: Tip the entire stage at the first change of lead.
- Take 2: Concentrate the pressure at the floating staircase.
- Take 3: Steer the bird by the register of the head.
- Picked by Pip Ferrule: Take 2 — the floating staircase gives the bird something solid to answer.

#### Pip Ferrule

- Take 1: A wire cat balances along the rising zigzag.
- Take 2: A folded heron picks out the pulse with its long knees.
- Take 3: A pair of empty shoes crosses the paper.
- Picked by Lena Memory: Take 2 — the long legs can clear a whole stair in the space between the jab and its answer.

### Round 2

#### Pip Ferrule

- Take 1: Keep a steady march through Open.
- Take 2: Repeat a salute every four bars.
- Take 3: Give this bird its own running leap.
- Picked by Nerve Current: Take 3 — the jab before the offbeat supplies a springboard.

#### Nerve Current

- Take 1: Let every supporting voice press into the floating staircase together.
- Take 2: Admit pressure only in Open, from Rook to Calder.
- Take 3: Pass pressure with the head and then from Rook to Calder in Open. Release it in the breaks.
- Picked by Lena Memory: Take 3 — the change from Rook to Calder carries the same weight as the first exchange.

#### Lena Memory

- Take 1: Leave the impression two bars behind.
- Take 2: Run the line ahead of the feet in a rising zigzag.
- Take 3: Reflect the whole stride across the floating staircase.
- Picked by the group: Take 2 — a rising zigzag lets the eye guess the next landing.

### Group decision

- Lena Memory: Round 2, Take 2
- Nerve Current: Round 2, Take 3
- Pip Ferrule: Round 2, Take 3

The jab before the offbeat supplies a springboard. The rising zigzag carries that impulse forward even when the solo changes from Rook to Calder.

### Scene

- **Scene:** running-upstairs
- **Label:** RUNNING UPSTAIRS
- **Palette:** background=#0a1732, midground=#1d3c5c, primary=#38bbc2, secondary=#5f76c5, accent=#f75e66, highlight=#ffde99
- **Layers:** ink ground, floating staircase, carbon trace, paper heron
- **Groups:** Calder Mallet / outer left ripple, Iris Current / middle left ripple, Mira Fern / inner left ripple, Olin Reed / inner right ripple, Rook Halliday / middle right ripple, Vera Rosin / outer right ripple
- **Axis:** diagonal
- **Picture:** A folded heron holds a running leap against the floating staircase. The rising zigzag remains visible in a rest.
- **Motion:** Full: lead pressure bends the trace. The offset bird keeps the pose sampled every four bars. Reduced: smaller movements keep the outline clear. Still: hold the opening pose and its offset impression.

| Source | Visual behavior |
|---|---|
| First exchange at 6.316 seconds | Pressure changes hands as Rook passes to Calder. |
| Open | The bend follows the feature from Rook to Calder. |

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
