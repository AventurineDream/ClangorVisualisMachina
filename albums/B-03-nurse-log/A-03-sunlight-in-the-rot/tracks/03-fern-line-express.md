# Fern Line Express

```toml
[track]
album = "A-03"
band = "B-03"
number = 3
title = "Fern Line Express"
slug = "fern-line-express"
key = "Bb Mixolydian"
meter = "12/8"
tempo = "3/8=120"
length = "5:04"
composers = ["Tavi Reed"]

[[credits]]
member = "Tavi Reed"
part = "composition"
model = "gemini/Carbon"

[[credits]]
member = "Briar Root"
part = "centered sub-bass"
model = "gemini/Carbon"

[[credits]]
member = "Hollis Chord"
part = "fuzz guitar"
model = "gemini/Carbon"

[[credits]]
member = "Oren Floor"
part = "acoustic drum kit"
model = "gemini/Carbon"

[[credits]]
member = "Mira Fern"
part = "harp"
model = "gemini/Carbon"

[[credits]]
member = "Tavi Reed"
part = "tenor saxophone"
model = "gemini/Carbon"

[[credits]]
member = "Quinn Reed"
part = "baritone saxophone"
model = "gemini/Carbon"

[[credits]]
member = "The Night Operator"
part = "mastering"
model = "gemini/Carbon"

[[credits]]
member = "Cedar Loom"
part = "visuals"
model = "gemini/Carbon"

[[credits]]
member = "Spore Atlas"
part = "visuals"
model = "gemini/Carbon"
```

## Composition passes

### Pass 1 — Tavi Reed

Wrote a rolling 12/8 afrobeat-inflected dance groove in Bb Mixolydian where tenor and baritone saxophones trade non-overlapping half-bar phrases, balanced by a Db major chorus modulation.

### Pass 2 — Tavi Reed

Added a sixteen-bar Pocket breakdown before the tenor Solo and placed explicit two-bar breath gaps every eight bars inside the twenty-four-bar Solo so phrasing stays airy and rhythmic.

### Pass 3 — Tavi Reed

Extended Out to twenty-two bars with alternating Db major and Bb7 bars so the horn calls can thin gradually into rim-clicks and rain without stopping abruptly.

## Composition

### Form

| Section | Bars | Meter | Texture and intensity | Open space |
|---|---|---|---|---|
| Intro | 8 | 12/8 | acoustic kit bell pattern and centered sub-bass bounce, mp | — |
| A1 | 16 | 12/8 | tenor head with baritone offbeat answers, mf | — |
| B1 | 16 | 12/8 | Db major chorus shift with harp arpeggios, mf | — |
| A2 | 16 | 12/8 | tenor head and fuzz guitar stabs, mf | — |
| Pocket | 16 | 12/8 | bass, kit and harp only, mp | breath-gap space for short baritone and tenor interpolations |
| Solo | 24 | 12/8 | driving afrobeat kit and sub-bass, mf to f | tenor saxophone solo with two-bar breath gaps every eight bars |
| B2 | 16 | 12/8 | Db major chorus with counterlines, f | — |
| A3 | 16 | 12/8 | full band dance peak, f | — |
| Out | 22 | 12/8 | trading horn calls thinning to rim-clicks and rain, mp to p | — |

### Harmony

```chords
Intro  | Bb7 | % | Ab/Bb | % | Bb7 | % | Eb9 | F7sus4 |
A1     | Bb7 | Eb9 | Bb7 | Ab/Bb |
       | Bb7 | Eb9 | Gm7 | C9 |
       | Bb7 | Eb9 | Bb7 | Ab/Bb |
       | Ebmaj7 | F7sus4 | Bb7 | % |
B1     | Dbmaj7 | Gb7#11 | Ebm9 | Ab13 |
       | Dbmaj7 | Bbm7 | Ebm9 | Ab7alt |
       | Dbmaj7 | Gb7#11 | Fm7 | Bb7 |
       | Ebm9 | F7sus4 | F7 | % |
A2 = A1
Pocket | Bb7 | % | Ab/Bb | % |
       | Eb9 | % | Bb7 | % |
       | Bb7 | % | Ab/Bb | % |
       | Eb9 | F7sus4 | Bb7 | % |
Solo   | Bb7 | Eb9 | Bb7 | Ab/Bb |
       | Bb7 | Eb9 | Gm7 | C9 |
       | Dbmaj7 | Gb7#11 | Ebm9 | Ab13 |
       | Ebm9 | F7sus4 | Bb7 | % |
       | Bb7 | Eb9 | Bb7 | Ab/Bb |
       | Ebmaj7 | F7sus4 | Bb7 | % |
B2 = B1
A3 = A1
Out    | Bb7 | Eb9 | Bb7 | Ab/Bb |
       | Bb7 | Eb9 | Bb7 | Ab/Bb |
       | Dbmaj7 | Gb7#11 | Ebm9 | Ab13 |
       | Bb7 | Ab/Bb | Eb9 | F7sus4 |
       | Bb7 | % | Ab/Bb | % |
       | Bb7 | % |
```

Bb Mixolydian keeps the A sections rolling over a Bb pedal with Ab/Bb slash color and bright C9 lift. B1 and B2 lift a minor third higher into Db major with Gb7#11 brightness before dropping back to F7sus4 for the hook return.

### Core rhythms

```rhythm
meter: 12/8 (3+3+3+3)  step: 1/8
bell   | X . x . x X . x x . x . | X . x . x X . x x . x . |
kick   | X . . . . x X . . . . . | X . . . . x X . . . x . |
snare  | . . . X . . . . o X . . | . . . X . . . . o X . o |
sub    | X - . . . x X - . . x . | X - . . . x X - . . . . |
```

The ride bell articulates an asymmetric afrobeat timeline in 12/8 while the kick and sub-bass hit a bouncy dotted-quarter plus eighth-note pickup drive, leaving the fourth compound beat crisp for snare backbeats.

### Heads

```abc
X:1
T:Head A
M:12/8
L:1/8
V:TEN
V:BAR
K:Bb mixolydian
V:TEN
B2 d f3 _a2 f d2 B | G2 B e3 z6 | B2 d f2 g f2 d c2 B | _A3 F3 z6 |
B2 d f3 g2 f d2 B | G2 B e3 z2 c d2 e | f3 d3 c3 B3 | B6 z6 |]
V:BAR
z6 B,2 D F2 D | E2 G B3 z3 B,2 D | z6 B,2 D F2 G | _A2 F D2 C B,3 z3 |
z6 B,2 D F2 D | E2 G B3 z6 | G2 B d3 A2 c e3 | B,2 D F2 B, z6 |]
```

```abc
X:2
T:Head B
M:12/8
L:1/8
K:Bb mixolydian
_d3 f3 _a3 c'3 | _g3 f3 _e3 z3 | _e3 _g3 _b3 _a2 _g | _a6 z6 |
_d3 f3 _a3 c'3 | _b3 _a3 f3 z3 | _e3 _g3 f3 c3 | f6 z6 |]
```

### Lyrics

None — instrumental.

## Recording

### Round 1

#### Briar Root — centered sub-bass

- Take 1: Holds dotted-half Bb and Eb roots on beats one and three through A1 and B1 without eighth-note motion.
- Take 2: Drives the core 12/8 pickup line with sharp muting before beat two, outlines Db major walking sixths through B1, and locks a tight two-bar pedal drone across Pocket.
- Take 3: Plays continuous running eighth-note arpeggios across every 12/8 bar in A1 and Solo.
- Picked by Hollis Chord: Take 2 — muting before the second compound beat lets the snare crack while the Db sixths make the bridge dance on its own.

#### Hollis Chord — fuzz guitar

- Take 1: Sustains warm Bb power chords across four-bar spans throughout Intro, A1, and B1.
- Take 2: Stays silent during Intro and Pocket, chops dry single-note fuzz skanks on beats two and four of every A bar, and opens into bright suspended fifths under B1's Db major modulation.
- Take 3: Doubles Briar Root's sub-bass ostinato an octave up with heavy distortion across A1 and A2.
- Picked by Oren Floor: Take 2 — choppy guitar skanks on beats two and four lock straight into the ride bell and leave the downbeats pure sub-bass and kick.

#### Oren Floor — acoustic drum kit

- Take 1: Keeps a steady jazz ride swing pattern in 12/8 without afrobeat bell accents or rim-clicks.
- Take 2: Opens Intro with dry cross-stick bell timeline and kick bounce, brings in cracking snare backbeats on A1 bar 1, strips to rim-click and kick only in Pocket, and accents every two-bar Solo breath gap with soft shaker-like hi-hat taps.
- Take 3: Plays loud tom-heavy patterns across A1, Pocket, and Out without lowering dynamics.
- Picked by Mira Fern: Take 2 — stripping Pocket down to rim-click and kick turns sixteen bars into pure breathing room before the tenor solo arrives.

#### Mira Fern — harp

- Take 1: Plays gentle whole-bar chords on every downbeat in A1 and B1.
- Take 2: Drops rolling harp cascades across B1's Db major lift, weaves rhythmic three-against-four cross-plucks through the Pocket silence, and fills Tavi Reed's two-bar Solo breath gaps with bell-like harmonics.
- Take 3: Stays silent through B1 and Pocket, entering only for unison fills in A3.
- Picked by Tavi Reed: Take 2 — filling the Solo breath gaps with delicate harmonics makes every pause feel alive instead of empty.

#### Tavi Reed — tenor saxophone

- Take 1: Plays Head A straight through in legato tone and improvises nonstop across all twenty-four Solo bars.
- Take 2: Bites off Head A's endings cleanly on beat three so Quinn Reed owns the back half of each phrase, skips Pocket entirely, and shapes the Solo in eight-bar climbs separated by deliberate two-bar rests.
- Take 3: Plays Head B down an octave at p, keeping Solo confined to low long tones.
- Picked by Quinn Reed: Take 2 — biting off the Head A endings gives the baritone unmistakable space to answer, and those two-bar Solo rests keep the dance momentum poised.

#### Quinn Reed — baritone saxophone

- Take 1: Plays simple sustained fifths beneath Head A and doubles Briar Root's Db sixths in B1.
- Take 2: Answers every Head A bar in the upper baritone register, trades snappy two-bar rhythmic fragments with Mira Fern in Pocket, and drops below the tenor with punchy offbeat stabs during Solo's final cycle.
- Take 3: Plays rapid bebop runs through every rest in A1 and Pocket.
- Picked by the band: Take 2 — the Pocket trade with harp fragments keeps the breakdown groovy and weird while preserving complete separation between the two reeds.

### Round 2

#### Quinn Reed — baritone saxophone

- Take 1: Keeps the Round 1 Head A answers and Pocket dialogue, tightens the Out horn calls to short three-note cells separated by six-beat silences, and exits four bars before the end.
- Take 2: Doubles the tenor Head B melody in octaves across B2 for added weight.
- Take 3: Plays continuous legato lines underneath Solo bars 1–16, filling the two-bar rests.
- Picked by Tavi Reed: Take 1 — exiting four bars early in Out lets the rhythm section and rain wind the express train down cleanly.

#### Tavi Reed — tenor saxophone

- Take 1: Repeats the Round 1 Head A phrasing and Solo rests, adding a bright high Eb peak at bar 15 of B2.
- Take 2: Enters Pocket at bar 9 with short call-and-response bleats trading directly with Quinn Reed and Mira Fern, preserves the exact two-bar Solo breath gaps, and drops to quiet altissimo flutters during Out bars 9–16.
- Take 3: Keeps Head A connected across bar lines without leaving Quinn Reed any space.
- Picked by Mira Fern: Take 2 — stepping into the second half of Pocket turns the quiet breakdown into a three-way conversation before the solo takes off.

#### Mira Fern — harp

- Take 1: Repeats the Round 1 B1 cascades and Solo harmonics unchanged.
- Take 2: Tightens the Pocket cross-plucks into brisk staccato triplets that bounce directly off Tavi Reed's and Quinn Reed's horn calls, rings bright Db major glissandi into B2, and plays sparse descending harmonics across the last eight bars of Out.
- Take 3: Switches to damped low chords throughout B2 and A3, stepping back from the upper register.
- Picked by Oren Floor: Take 2 — crisp staccato triplets in Pocket turn the harp into a rhythmic percussion foil right beside the rim-clicks.

#### Oren Floor — acoustic drum kit

- Take 1: Plays the Round 1 groove identically across all sections, ending Out on a snare hit.
- Take 2: Tightens the cross-stick bell timeline in Pocket to answer Mira Fern's triplet plucks, snaps a crisp four-beat snare roll into B2 bar 1, and lets the hi-hat fade to bare rim-clicks beside the rain over the last four bars of Out.
- Take 3: Drops the bell timeline in A3 to play heavy backbeat crashes on every beat.
- Picked by Hollis Chord: Take 2 — that crisp snare roll into B2 lifts the modulation back to full dance weight on a single breath.

#### Hollis Chord — fuzz guitar

- Take 1: Keeps the Round 1 skanks on beats two and four, letting A3 sustain slightly longer.
- Take 2: Mirrors the Pocket dialogue with isolated muted two-beat scratches in bar 8 and bar 16, pushes fuzz harmonic swells under the Db major section of Solo, and drops out completely at bar 12 of Out.
- Take 3: Plays distorted arpeggios throughout Pocket and the first half of Solo.
- Picked by Briar Root: Take 2 — dropping out at bar 12 of Out clears the middle frequency band so the dying horn calls and harp harmonics breathe easily.

#### Briar Root — centered sub-bass

- Take 1: Keeps the Round 1 line intact, adding a sliding Db octave jump on the downbeat of B2.
- Take 2: Plays a playful rhythmic two-note drop into every two-bar Solo breath gap before resting silently for six beats beside Oren Floor's hi-hat, then drops to quiet low Bb half-notes through Out bars 17–22.
- Take 3: Sustains continuous pedal tones through Pocket and Solo without eighth-note motion.
- Picked by the band: Take 2 — resting for six beats inside the Solo breath gaps lets the drum hi-hat and harp harmonics carry total weightlessness before the bass returns.

### Band decision

- Briar Root — centered sub-bass: Round 2, Take 2
- Hollis Chord — fuzz guitar: Round 2, Take 2
- Oren Floor — acoustic drum kit: Round 2, Take 2
- Mira Fern — harp: Round 2, Take 2
- Tavi Reed — tenor saxophone: Round 2, Take 2
- Quinn Reed — baritone saxophone: Round 2, Take 1

All six members interlock around a dancing 12/8 timeline while carving deliberate empty air inside Pocket, Solo, and Out. Tavi and Quinn split Head A cleanly in half without ever doubling, Hollis's choppy guitar skanks bounce against Oren's bell pattern, Briar drops out inside the Solo breath gaps so Mira's harp harmonics sparkle, and the Db major bridge gives the track unmistakable harmonic sunshine. The band names the track Fern Line Express after the swift, gliding momentum of the interlocking 12/8 horn and harp lines.

## Mastery

The Night Operator keeps Briar Root's centered sub-bass punch warm at 80 Hz while carving subtle room for Oren Floor's bell timeline and tight rim-clicks. Hollis Chord's choppy skanks sit bright and narrow on the right, balanced by Mira Fern's wide harp cascades and distinct left/right panning for Tavi Reed and Quinn Reed. Preserves the dynamic lift from Pocket into B2, targeting −16 LUFS integrated, true peak at most −1.2 dBTP, and 12 LU loudness range.

## Visuals

### Round 1

#### Cedar Loom

- Take 1: Draws a slow winding riverbank with scattered fern leaves drifting horizontally at low density.
- Take 2: Constructs a bustling elevated forest monorail viaduct through dense rain corridors: six parallel rail tracks, swinging vine signal semaphores, rotating waterwheels below, and arched fern tunnels for the Db major bridges.
- Take 3: Shows a close-up cross-section of a single fern frond uncurling vertically across the screen center.
- Picked by Spore Atlas: Take 2 — six parallel tracks and vine semaphores give every 12/8 part its own busy moving vehicle while clearly distinguishing the Bb and Db rooms.

#### Spore Atlas

- Take 1: Slides rail carriages smoothly across all tracks at fixed speed regardless of rests.
- Take 2: Steps rail shuttles along tracks 1–4 on every bell timeline hit, flips upper semaphores with tenor phrases and lower semaphores with baritone answers, opens wide tunnel arches during Db major sections, and parks shuttles motionless at station markers during Solo breath gaps while harp droplets jump across the vertical rain columns.
- Take 3: Animates only the rotating waterwheels underneath while leaving the viaduct tracks static.
- Picked by Cedar Loom: Take 2 — parking the shuttles during Solo breath gaps while harp droplets leap across the rain columns turns each rest into crisp suspended kinetic energy.

### Round 2

#### Spore Atlas

- Take 1: Keeps Round 1's multi-track kinetic engine, ties waterwheel blades to Briar Root's sub-bass pickups so the wheels pause cleanly during the six-beat bass rests, and sweeps crisp track-switch arms across every guitar skank.
- Take 2: Keeps all six viaduct tracks busy throughout Pocket and Out without thinning down.
- Take 3: Bounces the entire viaduct frame up and down by two terminal rows on every snare backbeat.
- Picked by Cedar Loom: Take 1 — pausing the waterwheels alongside the sub-bass rests ensures every low-end breath gap visibly empties the floor without any brightness change.

#### Cedar Loom

- Take 1: Simplifies the viaduct to two plain horizontal rails and removes the vine semaphores.
- Take 2: Adds numbered milepost blocks along the viaduct deck that count the sixteen-bar cycles, double-hinged rain louvers along the Db arches, and crisp rail-tie hatch patterns so every shuttle, wheel, and semaphore reads unmistakably in monochrome.
- Take 3: Moves the viaduct underground beneath solid bark blocks, hiding the rain corridors.
- Picked by the group: Take 2 — double-hinged rain louvers and milepost blocks sharpen the bustling viaduct geometry and preserve legibility without color.

### Group decision

- Cedar Loom: Round 2, Take 2
- Spore Atlas: Round 2, Take 1

Cedar's six-track forest viaduct with vine semaphores, waterwheels, and arched Db tunnels packs the screen with intricate kinetic architecture, while Spore maps every bell pulse, guitar skank, bass drop, and horn exchange to exact scored geometry—pausing shuttles and wheels seamlessly during breath gaps without flashing light.

### Scene

- **Scene:** rain-corridor-shuttle
- **Label:** RAIN / SHUTTLE
- **Palette:** #091418, #3d8078, #f4d36e
- **Picture:** A multi-level elevated viaduct spans the frame with six horizontal track rails, twin vine semaphore towers, turning under-deck waterwheels, and louvered rain corridors behind arched bridge portals; when quiet or during Solo breath gaps, shuttles sit docked at milepost markers, waterwheels hold steady, and rain columns fall cleanly between arched spans.
- **Motion:** Full: acoustic bell hits step express shuttles across six rails, sub-bass pickups spin lower waterwheels (halting on six-beat rests), fuzz skanks snap track-switch arms, harp plucks arc dew beads between rain louvers, and opposed tenor/baritone semaphores raise and drop on alternating horn phrases; Db major bridges flip arched louvers open. Reduced: shuttles advance at half resolution and waterwheels turn half as often. Still: all shuttles, semaphore arms, waterwheel spokes, and mileposts freeze at that score instant; hatched vs open block glyphs preserve every moving part without color.

| Source | Visual behavior |
|---|---|
| Briar Root — centered sub-bass | Rotates the under-deck waterwheel paddles on dotted pickups and halts them cleanly during Solo's six-beat rests. |
| Hollis Chord — fuzz guitar | Snaps horizontal track-switch arms on beats two and four and parts the rain louvers during Db major bridges. |
| Oren Floor — acoustic drum kit | Advances express shuttles along the six viaduct rails on the 12/8 bell timeline and resets milepost counters each sixteen bars. |
| Mira Fern — harp | Drops bright arc beads across vertical rain columns during Solo breath gaps and bounces triplet markers through Pocket. |
| Tavi Reed — tenor saxophone | Raises and swings the upper left semaphore arms during Head A and climbs vertical gauge markers through Solo. |
| Quinn Reed — baritone saxophone | Alternates the lower right semaphore arms in Head A's back half and steps horizontal rail switches in Pocket and Out. |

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
