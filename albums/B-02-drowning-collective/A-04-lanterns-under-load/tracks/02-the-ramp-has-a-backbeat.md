# The Ramp Has a Backbeat

```toml
[track]
album = "A-04"
band = "B-02"
number = 2
title = "The Ramp Has a Backbeat"
slug = "the-ramp-has-a-backbeat"
key = "G minor"
meter = "4/4"
tempo = "1/4=96"
length = "6:10"
composers = ["Mica Low"]
side = "A"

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

Wrote a pickup to a low G, a rising answer over the one-drop, and a cadence that lands past the kit. Put four eight-bar windows into Low Feature so the sentence could go somewhere before turning back.

### Pass 2 — Mica Low

Let the second Skank phrase open to B-flat major and color Shade with D-flat before it comes back to G. Wrote sixteen five-beat Tilt bars so a single late note can lengthen the stride before the quieter return.

## Composition

### Form

| Section | Bars | Meter | Texture and intensity | Open space |
|---|---|---|---|---|
| Slip | 8 | 4/4 | staggered kit and bass pickups, p | — |
| Skank | 24 | 4/4 | open offbeats and antiphonal head, mp to mf | — |
| Shade | 24 | 4/4 | low color then an upper turn, p to mf | piano feature in bars 9–16 |
| Low Feature | 32 | 4/4 | spaced answers, p to f | bass feature across four eight-bar phrases |
| Tilt | 16 | 5/4 | widened bar and quick upper pressure, f | four open bars, 9–12 |
| Skank Return | 24 | 4/4 | compressed accents and longer release, f to mp | — |
| Moor | 16 | 4/4 | long decay above a nearly empty floor, p | open time in bars 13–16 over the written pulse |

### Harmony

```chords
Slip | Gm9 | % | Gm6 | % | Ebmaj7 | % | D7sus4 | % |
Skank | Gm9 | Ebmaj7 | Bbmaj9 | F6 | Cm9 | Ebmaj9 | D7sus4 | D7b9 |
 | Bbmaj9 | % | Fm7 | Bb7 | Ebmaj9 | % | Cm9 | F13 |
 | Gm9 | % | Gm6 | % | Ebmaj7 | Cm9 | D7sus4 | D7b9 |
Shade | Cm9 | % | Gbmaj7 | % | Dbmaj9 | % | Ebm7 | Ab13 |
 | Dbmaj9 | % | Fm7 | % | Ebm7 | % | Ebmaj7 | % |
 | Gm9 | Gm6 | Cm9 | % | Ebmaj7 | % | D7sus4 | D7b9 |
Low Feature | Gm9 | % | % | % | Bbmaj9 | % | F6 | % |
 | Gm9 | % | Cm9 | % | Ebmaj7 | % | D7sus4 | % |
 | Gm9 | % | Bbmaj9 | % | Gbmaj7 | % | N.C. | N.C. |
 | Ebmaj9 | % | Cm9 | % | A7sus4 | A7b9 | D7sus4 | D7b9 |
Tilt | Gm9 | % | Ebmaj9 | % | Abmaj7 | % | D7sus4 | D7b9 |
 | Gm9 | % | F6 | % | Cm9 | Ebmaj9 | D7sus4 | D7b9 |
Skank Return | Gm9 | Ebmaj7 | Bbmaj9 | F6 | Cm9 | Ebmaj9 | D7sus4 | D7b9 |
 | Gmaj9 | % | D6 | % | Cmaj9 | % | Am7 | D13 |
 | Gm9 | % | Ebmaj9 | % | Cm9 | % | D7sus4 | Gm6 |
Moor | Gm6 | % | Ebmaj7 | % | Bbmaj9 | % | F6 | % |
 | Gm9 | % | Cm9 | % | Gm6 | % | % | % |
```

B-flat is first heard against G, then as a root for the second Skank phrase. Shade brings in D-flat and returns to the G minor sixth color by way of the common E-flat. The Skank Return borrows B natural for eight bars and goes back to B-flat just before Moor.

### Core rhythms

```rhythm
meter: 4/4  step: 1/16
kick | . . . . . . . . X . . . . . x . |
rim  | . . . . . . . o X . . . . . . . |
hat  | . . x . . . x . . . x . . . x . |
up   | . . x . . . x . . . . . . . X . |
```

```rhythm
meter: 5/4 (3+2)  step: 1/16
kick | . . . . . . . . X . . . . . x . X . . . |
rim  | . . . . . . . o X . . . . . . . . . . o |
hat  | . . x . . x x . . . x . . . x . . x x . |
```

### Heads

```abc
X:1
T:Skank
M:4/4
L:1/8
V:RH
V:LH
K:Gmin
V:RH
z A B2 d2 z2 | c2 B A G2 z2 | d2 e2 f3 d | c2 z B A4 |
B3 d z2 c2 | f2 d2 c z3 | A2 c2 d2 B2 | ^F2 d2 G4 |]
V:LH
G,3 D2 z3 | E,2 B,2 C2 z2 | z2 F,3 B,2 A, | C2 A,3 z3 |
C2 G,2 E,2 z2 | E,3 B,2 C3 | z D,2 A,2 C2 z | D,2 A,2 G,4 |]
```

```abc
X:2
T:Skank bass answer
M:4/4
L:1/8
K:Gmin
G,,3 z2 D,2 F, | G,2 B,2 A,3 z | B,,3 F,2 D, z2 | F,,2 C,3 A,,2 z |
C,2 G,2 B, z3 | E,2 B,,2 G,3 z | D,3 A,, C,2 z2 | D,2 ^F,2 G,3 z |]
```

### Lyrics

None — instrumental.

## Recording

### Round 1

#### Iris Current — acoustic piano

- Take 1: Open Slip with low piano notes just after the bass breath, then use a connected right-hand line over a slow left-hand counterline. Take the Shade feature quietly, climb a fifth, and abstain through the first bass phrase.
- Take 2: Leave Slip to the rim and bass. Bring the right hand in on the first Skank offbeat at mezzo-piano and clip each note close to the attack. Let the left hand hold through the gaps in a different register, and shape the Shade feature upward with a late D-flat before leaving room to the bass.
- Take 3: Set both hands high in Slip, spread their accents apart by one eighth, and pick out only the brightest notes at the first return. Leave the first two bars of Shade open and take its feature in middle-register detached answers.
- Picked by Mica Low: Take 2 — the sharp upper attacks leave the complete low sentence intelligible.

#### Mica Low — pitched electronic bass

- Take 1: Let a quiet rounded G ring through each Slip bar and drag the next departure into the offbeat. Play a slow connected descent in Low Feature, then hold back the high register until Skank Return.
- Take 2: Give Slip a single firm pickup to low G and finish the Skank answer an octave higher before releasing just ahead of the next drop. In Low Feature, expand the two halves of the sentence into separate eight-bar questions and answers.
- Take 3: Start from the same low G but anticipate the offbeat with bright clipped upper notes at mezzo-forte. Tie Low Feature phrases together with upper octave leaps and put the only sustained low note at the end.
- Picked by Pax Lilt: Take 2 — a rise after the third beat gives the rim a place to land.

#### Pax Lilt — drum kit

- Take 1: Play the one-drop with a feathered kick and dry rim on three and an offbeat closed hat. Quietly punctuate the bass feature after the phrase ends, then let Tilt add only a displaced kick.
- Take 2: Make the cross-stick speak on three and drop it from every fourth Skank bar. In Low Feature answer the second phrase with a floor-tom pickup, and in Tilt play one kick double across the fifth beat without filling every gap.
- Take 3: Play mostly low toms under Slip and use open hats to lift Skank into forte, with long tom-to-snare runs in Tilt. Leave half of the bass feature and the last two Moor bars completely empty.
- Picked by the band: Take 2 — the beat-three cross-stick makes the long rise sound deliberate.

### Round 2

#### Pax Lilt — drum kit

- Take 1: Keep the chosen drop and floor-tom reply but go from closed hats to one long high hat note over the extra Tilt pulse. Keep only the soft kick beneath the first half of Low Feature.
- Take 2: Begin Slip with a lone, dry cross-stick click on beat three, then let the bass pickup through. Use the chosen cross-stick in Skank, then hit a fast floor-tom and kick pair on Tilt beat five at forte. Cut both parts for Tilt bars 9–10, let one rim ghost return in bar 11, and bring the original drop back at mezzo-piano.
- Take 3: Retain the chosen rim but add uneven foot and hat triplets to the first and last beats in Tilt. In Low Feature play a low floor-tom line under the rising phrase and leave the rest of the feature at piano.
- Picked by Mica Low: Take 2 — the fifth-beat double pushes without stepping over the bass cadence.

#### Mica Low — pitched electronic bass

- Take 1: Keep the first round’s low pickups but roughen every ascent to the top. In Low Feature push the answer into the tenor register early, and stay there until the last two bars.
- Take 2: Retain the first round’s pause after the drop and close the Skank sentences downward, clean and nearly legato. Start Low Feature at the top of the register and walk to a whisper on the fundamental.
- Take 3: Keep the chosen rounded Gs and dry cadence, entering in Slip after the first solo cross-stick with an upward pickup to low G. Thin the first eight solo bars, add a short bright upper slide through F-sharp to G in phrase two, and leave the two unharmonized bars open after a short note. Use B natural once in the bright return and answer with B-flat.
- Picked by Iris Current: Take 3 — there is a clean gap after the raised B before the lower hand moves.

#### Iris Current — acoustic piano

- Take 1: Keep the chosen offbeat contour but lift it up an octave and play it softly enough to sound distant. Use Shade for short upper trills and leave Low Feature completely uncolored.
- Take 2: Shorten the chosen right-hand accents further and put a longer, lower answering line in the fifth-beat Tilt bars. Take two open bars with a quiet right-hand G and use the third and fourth to trace B natural before the return.
- Take 3: Stretch the chosen short attacks into connected flourishes around the upper mids, use firmer left-hand notes through Tilt, and play continuous long tones through the Shade feature before releasing both hands.
- Picked by the band: Take 2 — the two short upper tags point to the major turn without thinning the lower tune.

### Band decision

- Iris Current — acoustic piano: Round 1, Take 2
- Mica Low — pitched electronic bass: Round 2, Take 3
- Pax Lilt — drum kit: Round 2, Take 2

The dry top and slower left hand leave a space that the low G question can cross. The little kick and tom pair make the extra step unmistakable, and the brief B natural gives the descent a new color before the rim comes back.

## Mastery

The Night Operator lets the beat-three cross-stick sit one step forward of the kit room and keeps the low fundamental centered. A short, filtered return off the piano-derived texture leaves air behind the dry upbeats. Manage only the hard Tilt peaks, preserve the contrast into Moor, and aim for −16 LUFS integrated at or under −1.2 dBTP.

## Visuals

### Round 1

#### Cedar Loom

- Take 1: Place a pale root ramp side-on with toy monkeys hanging from the upper railing and green helmeted army figures gathering underneath.
- Take 2: Put three sturdy viewing platforms behind sparkling trails, and let a bass onset adjust how far the middle platform extends.
- Take 3: Lay a diagonal approach over a thick bent root. On one side curved chain monkeys carry colored lanterns, and on the other square helmeted toy army figures carry little streamer spools. They converge at the landing.
- Picked by Spore Atlas: Take 3 — the two paths meet and leave enough space for the spike in the fifth beat.

#### Spore Atlas

- Take 1: Give each held piano pitch a slanting colored line across the approach, shorten it on cutoff, and break the lines by hand register.
- Take 2: Keep the two routes on upper and lower rails, pace a single extra ramp step by the Tilt downbeat, and carve a small diagonal joint only on scored rim accents.
- Take 3: Draw evenly shaped lanterns along the root according to bass pitch and lengthen the gaps after longer gates. Give left-hand pitch traces short upward strokes.
- Picked by the group: Take 2 — the pitches travel on two rails and the step change at Tilt stays readable.

### Round 2

#### Spore Atlas

- Take 1: Preserve the selected frame and split the rail tracks by hand. Let bass gate length extend a strand of hanging beads and let the scored fifth beat add one step to the upper rail.
- Take 2: Send the highest notated hat cluster up a staggered line beside the route and crop the longer piano paths to just their tips.
- Take 3: Keep one diagonal rail for both piano hands and distinguish them by dashed and continuous traced lengths.
- Picked by Cedar Loom: Take 1 — pitch heights now differ while the landing stays readable.

#### Cedar Loom

- Take 1: Keep the two meeting slopes, place a fixed festival landing and rest platform at each end, and hatch the planted army figurines differently from the curved monkey chains.
- Take 2: Set broad canopies on poles behind the arrival ramp and lead both ranks toward the foreground when the bass moves.
- Take 3: Open the middle into a wide square landing, array the toy figures along a static rail and narrow the score traces to the bottom corner.
- Picked by the group: Take 1 — the squared and hooked outlines survive when the score gives us no new traces.

### Group decision

- Cedar Loom: Round 2, Take 1
- Spore Atlas: Round 1, Take 2

Fixed rest platforms let both silhouettes remain readable from opposite rails. The two chosen rail paths keep their separate pitch heights, and the extra step turns the meter change into a change of route.

### Scene

- **Scene:** fifth-step-approach
- **Label:** APPROACH / FIFTH STEP
- **Palette:** background=#15132d, midground=#403055, primary=#f9be61, secondary=#7cc69c, accent=#45cdec, highlight=#f592d4
- **Layers:** galaxy canopy, rooted approach rails, landing platforms, streamer spools
- **Groups:** Iris Current / upper rails, Iris Current / lower rails, Mica Low / slope step, Pax Lilt / ramp joints
- **Axis:** diagonal
- **Picture:** An ochre root ramp cuts up through violet stars and meets a jade landing. Looped monkey chains pass hanging globes across to green toy soldiers with helmet arches, stiff elbows and square footplates, who tie the globes onto spool ribbons. Hatches and corners distinguish their shapes in monochrome. At rest, two platforms and a shared garland hold the composition.
- **Motion:** Full: Plot the fixed ramps and all score events at the current position, with a bounded fifth step only in Tilt and color held constant. Reduced: Hold the fifth step within its phrase, shorten rails and keep only accented joint notches. Still: hold the exact requested score-time frame.

| Source | Visual behavior |
|---|---|
| Iris Current — acoustic piano | Right-hand pitch sets the tip of the upper rail trace, and left-hand gate sets the reach of the lower trace. |
| Mica Low — pitched electronic bass | Onsets move the bead strand along the slope. The scored Tilt grouping adds a short fifth-step branch without changing its light. |
| Pax Lilt — drum kit | The scored cross-stick cuts short hatches in the ramp joints. Skipped hits leave the hatches where they are. |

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
