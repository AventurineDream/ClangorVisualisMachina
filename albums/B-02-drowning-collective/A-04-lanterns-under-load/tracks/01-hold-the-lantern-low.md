# Hold the Lantern Low

```toml
[track]
album = "A-04"
band = "B-02"
number = 1
title = "Hold the Lantern Low"
slug = "hold-the-lantern-low"
key = "D dorian"
meter = "7/8"
tempo = "1/4=84"
length = "6:00"
composers = ["Iris Current"]
side = "A"

[[credits]]
member = "Iris Current"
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

### Pass 1 — Iris Current

Wrote a right-hand phrase that turns upward after two held eighths, with a left-hand line that can finish its thought after the upper line stops. Opened a full Airspace section so the pulse could survive long rests.

### Pass 2 — Iris Current

Changed the middle eight of Lanterns from a tonic prolongation to a G and C major-colored turn, then brought D back with the bass answer. The return gets B-flat before the Dorian sixth reappears, so the remembered contour sees new light.

## Composition

### Form

| Section | Bars | Meter | Texture and intensity | Open space |
|---|---|---|---|---|
| Berth | 8 | 7/8 | two quiet piano lines, then a sparse low floor, pp | — |
| Lanterns | 24 | 7/8 | interleaved lines, p to mp | — |
| Crossing | 24 | 7/8 | moving accents above a steady floor, mf to f | — |
| Airspace | 32 | 7/8 | spaced entrances, p to mf | piano feature in bars 1–16, bass feature in bars 17–32 |
| Lanterns Return | 24 | 7/8 | compressed attacks and longer gates, mf to f | — |
| Mooring | 24 | 7/8 | thinning middle register, mp to p | open pulse in bars 17–24 |
| Last Rope | 8 | 7/8 | low long decay, pp | — |

### Harmony

```chords
Berth | Dm9 | % | Dm6 | % | Fmaj9 | % | Cmaj9 | A7sus4 |
Lanterns | Dm9 | Fmaj7 | Cmaj9 | Dm9 | G13 | Fmaj7 | Em7 | A7sus4 |
 | G6 | % | Cmaj9 | % | Fmaj7 | G13 | Em7 | A7sus4 |
 | Dm9 | Dm6 | Fmaj7 | % | Cmaj9 | Em7 | A7sus4 | Dm9 |
Crossing | Dm9 | % | Bbmaj7 | % | Ebmaj9 | % | E7sus4 | A7b9 |
 | Dm9 | % | G13 | % | Cmaj9 | % | Ebmaj7 | A7b9 |
 | Dm9 | Ebmaj9 | Dm9 | G13 | Fmaj7 | Cmaj9 | A7sus4 | A7b9 |
Airspace | Dm9 | % | % | % | Fmaj9 | % | Cmaj9 | % |
 | Dm9 | % | Em7 | % | Bbmaj7 | % | A7sus4 | % |
 | Dm9 | % | Fmaj7 | % | G13 | % | Cmaj9 | % |
 | Dm9 | % | Bbmaj7 | % | Ebmaj9 | % | A7sus4 | A7b9 |
Lanterns Return | Dm9 | Fmaj7 | Cmaj9 | Dm9 | Gm9 | Bbmaj7 | Em7 | A7sus4 |
 | G6 | % | Cmaj9 | % | Fmaj7 | G13 | Em7 | A7sus4 |
 | Dm9 | Dm6 | Bbmaj7 | % | Ebmaj9 | Cmaj9 | A7sus4 | Dm9 |
Mooring | Fmaj9 | % | G6 | % | Dm9 | % | Em7 | A7sus4 |
 | Dm9 | % | Bbmaj7 | % | Cmaj9 | % | Dm6 | % |
 | Dm9 | % | % | % | N.C. | N.C. | Em7 | A7sus4 |
Last Rope | Dm9 | % | G6 | % | Fmaj7 | % | Dm6 | % |
```

B natural colors the D minor home and then becomes the third over G. The same A carries from Dm9 into F major and sits over the borrowed B-flat ground in the return. E-flat in Crossing and Mooring leans back a semitone against D, and the phrase ends without requiring a major tonic.

### Core rhythms

```rhythm
meter: 7/8 (2+2+3)  step: 1/8
kick | X . . . x . . |
rim  | . . o . . X . |
hat  | . x . x . . x |
```

```rhythm
meter: 7/8 (3+2+2)  step: 1/16
kick | X . . . . x . . . . x . . . |
rim  | . . . o . . X . . . . . . o |
hat  | . x . x . . . x . . x x . . |
```

### Heads

```abc
X:1
T:Lanterns
M:7/8
L:1/8
V:RH
V:LH
K:Ddor
V:RH
A2 d2 c B A | F3 A2 G2 | E2 G A B3 | A2 F2 E3 |
z2 A d2 e2 | d3 c2 A2 | B2 A G E3 | F2 E D4 |]
V:LH
D,3 A,2 E2 | F,2 C z2 D2 | C,3 G,2 E2 | z2 A,3 G,2 |
D,2 E,2 F,3 | G,3 D2 E2 | E,2 B,2 G,3 | A,3 C2 D2 |]
```

```abc
X:2
T:Lanterns bass answer
M:7/8
L:1/8
K:Ddor
D,,3 z A,,2 C, | D,2 F,2 E,3 | C,3 z G,, B,,2 | D,2 C,2 A,, z2 |
G,,3 D,2 E,2 | F,3 E, D,3 | B,,2 A,,2 G,,3 | A,,2 C, D,3 z |]
```

### Lyrics

None — instrumental.

## Recording

### Round 1

#### Iris Current — acoustic piano

- Take 1: Begin Berth on quiet middle-register right hand, bring the left hand in by bar five, and keep the hands close and legato through Lanterns. Take Airspace in one long, rising sentence and leave its bass half empty.
- Take 2: Hold a soft upper A at Berth and let a slower low line arrive on the third eighth. Keep the upper gates joined in Lanterns, then end Airspace piano bar 16 at the bottom of the middle register with two eighths of silence.
- Take 3: Set a thin upper register and clipped staccato throughout Berth and Lanterns, with a firmer low punctuation through Crossing. In Airspace give three high answers, then leave a full four bars for the decay.
- Picked by Mica Low: Take 2 — the lower relay speaks through the upper held note.

#### Mica Low — pitched electronic bass

- Take 1: Start at piano on long centered D and G gates under Lanterns, shaping the bass answer as a smooth descent. Stretch Airspace to a near-legato upper phrase with the last low D held into the return.
- Take 2: Bring each Lanterns answer in with pointed middle-register attacks and little or no glide, then play across Crossing at mezzo-forte. Slice Airspace into one-bar calls, using only the lower octave in the last eight bars.
- Take 3: Begin after the piano attack on a rounded low D, then put a short grain at the top of the Lanterns answer. Spend the first half of the Airspace bass feature on low questions, then climb to A and close with a short D before the kit comes back.
- Picked by Pax Lilt: Take 3 — the low question and short upper cadence make two distinct entries.

#### Pax Lilt — drum kit

- Take 1: Mark the first eighth with a soft kick and brush the late group all the way through Crossing. Leave the Airspace piano feature bare and use a muted tom to mark the bass feature phrase ends.
- Take 2: Leave Berth almost dry with a thumb-soft rim, then place a kick double across the third-to-fourth eighth at Crossing and anchor the late group with single rim hits. Leave Airspace bars 13–16 empty for the piano finish.
- Take 3: Use a dry rim in Berth, then broad triplet rolls into the end of each Crossing phrase at forte. Bring the same roll back on low toms in the bass half of Airspace, and thin it before the reprise.
- Picked by the band: Take 2 — the double across the accent and the late rim pull the bar open.

### Round 2

#### Pax Lilt — drum kit

- Take 1: Against the settled bass, pull the rim to the last eighth in Lanterns, get low and quiet in Airspace, then bring back even kick doubles at the return. Use a loose bell at the very end.
- Take 2: Keep the same first-round kick shape but add a three-stroke snare drag into every eighth Crossing bar. In the piano feature use soft pedal hats, then stroke the floor tom under the bass answer.
- Take 3: Stay out until the soft rim touch in Berth bar seven. Let the bass define the first Lanterns entrance, move the second Crossing double to the first group, and answer only the end of each fourth phrase with a rim and splash. Cut out for Airspace piano bars 13–16 and leave the first eighth of each bass question empty.
- Picked by Mica Low: Take 3 — the empty eighth makes the low answer sound like a separate speaker.

#### Mica Low — pitched electronic bass

- Take 1: Keep the centered low floor of the chosen take but carry the whole bass line under the piano at piano and close to legato. Treat Airspace as a low sustained answer and leave Mooring silent.
- Take 2: Enter with a rounded low D in Berth bar five, after the two piano lines have had four unaccompanied bars. Keep the round-one low question, add a brief rough glide from G to A at the peak of Crossing, and clear the tone as the Airspace answer falls E to D. Leave the last two bass-feature bars silent so the held piano A can announce the return.
- Take 3: Put a hard upper answer in Crossing a beat early at forte, then use crisp quarter-length notes in the Airspace feature. Circle a high C in Mooring and snap to low D for Last Rope.
- Picked by Iris Current: Take 2 — the short gritty top resolves below the held piano note.

#### Iris Current — acoustic piano

- Take 1: Open Berth with a held upper A at piano and let the left hand answer from the third eighth of bar one. Play alone through the end of bar four. At Lanterns Return let the left hand take the opening upturn one octave down while the right hand keeps A; in Airspace avoid the bass register and leave the last four piano-feature bars open.
- Take 2: Move the right hand an octave above the picked take and accent the high keys at Crossing. Use the feature for dry wide leaps and stop completely on each neighboring bass entrance.
- Take 3: Move the foreground line into the tenor while the upper hand waits through two extra eighths at each Lanterns cadence. In the feature play muted inner pitches and allow the two hands to overlap only at the last breath.
- Picked by the band: Take 1 — the left hand can take the returning phrase while A stays audible.

### Band decision

- Iris Current — acoustic piano: Round 2, Take 1
- Mica Low — pitched electronic bass: Round 2, Take 2
- Pax Lilt — drum kit: Round 2, Take 3

The held A keeps its shape while the left hand makes the return from a step below. The rough bass crest clears before that handoff, and the kit leaves a full opening for the answer to register.

## Mastery

The Night Operator leaves the held A slightly behind the left-hand attack, keeps the clean bass fundamental mono, and parks its grit above the low mids. A short stereo tail comes only from the piano-derived texture. Keep the late rim unrounded and the open bars quiet. Aim for −16 LUFS integrated, no higher than −1.2 dBTP, and preserve the low-to-full span.

## Visuals

### Round 1

#### Cedar Loom

- Take 1: Set a side-view quay on heavy roots and send one hanging loop outward for each held piano gate.
- Take 2: Lay out a circular dock around a clear center, with chain-armed toy monkeys and square-shouldered green army figures passing lanterns along its rim.
- Take 3: Put the dock in an overhead cutaway and map bass pitches to different concentric grooves cut into the landing.
- Picked by Spore Atlas: Take 2 — the empty center leaves room for the different gestures to share the berth.

#### Spore Atlas

- Take 1: Give right-hand onsets an upper orbit and left-hand notes a low arc with longer strokes for sustained left-hand notes.
- Take 2: Walk the green figures around the rim by pitch class in the bass and seat the monkeys in gaps along the route.
- Take 3: Turn the outer rings in discrete increments at scored rim hits, then hold the three innermost rings on the bar line.
- Picked by the group: Take 1 — the long lower stroke explains why the upper path is still.

### Round 2

#### Spore Atlas

- Take 1: Bring the selected two paths together on the main ring and separate them with alternating hatch patterns.
- Take 2: Orbit only a low bass trace and let pitch pick its radius. Hold the paths for the piano hands behind the dock ring.
- Take 3: Keep the chosen hand routes on opposite bands, extend a low bass arc by gate, and add post knots only at scored rim hits. Let the empty Airspace bars hold the previous ties.
- Picked by Cedar Loom: Take 3 — the light figures remain legible when the kit leaves its gap.

#### Cedar Loom

- Take 1: Move the whole crowd to a single curved foreground balcony and reserve the back ring for the arc.
- Take 2: Keep the circular dock and anchor hooked monkey chains to the upper rail and the planted army figures below. Set a bright lantern between them and keep the center clear for the bass arc.
- Take 3: Lift the monkeys onto a high suspended rail above the bass arcs and place the army figures on a lower bridge with a staircase in between.
- Picked by the group: Take 2 — tin figures and monkey chains read from their silhouettes around the broad root.

### Group decision

- Cedar Loom: Round 2, Take 2
- Spore Atlas: Round 2, Take 3

The lantern handoff stays readable at the edge of the orbit. Held paths and a common rooted dock maintain a complete picture when the rim stops drawing.

### Scene

- **Scene:** berth-of-low-lanterns
- **Label:** BERTH / LOW LANTERNS
- **Palette:** background=#101631, midground=#263f59, primary=#ffc76a, secondary=#86bc94, accent=#f28bab, highlight=#7ce9ff
- **Layers:** star canopy, arcing dock root, shared lantern rail, tied ropes
- **Groups:** Iris Current / upper orbital thread, Iris Current / lower orbital thread, Mica Low / held bass arc, Pax Lilt / post knots
- **Axis:** orbital
- **Picture:** A sky-blue star canopy surrounds an ochre root dock. Curved hook-arm toy monkeys link hands along one railing while squared green army figures with helmets and flat bases pass the same lantern from below. Open central water, fixed tie posts, and the joined lantern handoff stay legible when music is quiet. Loops, hard corners and line hatching identify the figures in grayscale.
- **Motion:** Full: Read scored onsets, pitch and gate events through the current score time, make bounded rotations, and use no random state or luminance modulation. Reduced: retain the same dock while limiting the arcs to short tracks and showing only the strongest notated rim accents. Still: hold the exact requested score-time frame.

| Source | Visual behavior |
|---|---|
| Iris Current — acoustic piano | Right-hand onsets place the upper orbital thread, and left-hand gate lengths extend a separate low thread. |
| Mica Low — pitched electronic bass | Pitch chooses the radius of a low water arc, and duration sets its length, holding its last endpoint through rests. |
| Pax Lilt — drum kit | Scored rim accents add notches on the tie posts. Omitted hits leave the posts in place. |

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
