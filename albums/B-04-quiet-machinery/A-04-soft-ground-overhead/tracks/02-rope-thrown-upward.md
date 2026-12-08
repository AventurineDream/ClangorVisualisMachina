# Rope Thrown Upward

```toml
[track]
album = "A-04"
band = "B-04"
number = 2
title = "Rope Thrown Upward"
slug = "rope-thrown-upward"
key = "D minor"
meter = "5/4"
tempo = "1/4=88"
length = "4:06"  # from the form: 72 bars of 5/4 at 1/4=88 (245.5 s)
composers = ["Merrit Reed"]
side = "A"

[[credits]]
member = "Merrit Reed"
part = "composition"
model = "anthropic/claude-opus-5-5"

[[credits]]
member = "Noor Low"
part = "centered sub-bass"
model = "anthropic/claude-opus-5-5"

[[credits]]
member = "Calder Mallet"
part = "saturated marimba"
model = "anthropic/claude-opus-5-5"

[[credits]]
member = "Vela Ring"
part = "vibraphone"
model = "anthropic/claude-opus-5-5"

[[credits]]
member = "Rook Ground"
part = "acoustic percussion"
model = "anthropic/claude-opus-5-5"

[[credits]]
member = "Merrit Reed"
part = "clarinet"
model = "anthropic/claude-opus-5-5"

[[credits]]
member = "Sela Air"
part = "flute"
model = "anthropic/claude-opus-5-5"

[[credits]]
member = "The Night Operator"
part = "mastering"
model = "anthropic/claude-opus-5-5"

[[credits]]
member = "June Orbit"
part = "visuals"
model = "anthropic/claude-opus-5-5"

[[credits]]
member = "Lena Memory"
part = "visuals"
model = "anthropic/claude-opus-5-5"
```

## Composition passes

### Pass 1 — Merrit Reed

Wrote a twelve-bar head for low clarinet in D minor, 5/4 grouped three and two at 1/4=88, so the backbeat falls on beat four and the bar leans like a slow funk tune with an extra step in it. The changes are Dm9, Bbmaj7#11, Gm11 and A7b13, and every other bar visits Ebmaj7#11, a half step above the tonic, for the band's rub.

### Pass 2 — Merrit Reed

Moved the B section up a major third to F# minor so the record changes key inside its second track: the review asked for more tonal variation, and a jump of a third feels like being pulled upward rather than walking there. Head B goes to the vibraphone so the clarinet can stop and listen.

### Pass 3 — Merrit Reed

Added a twelve-bar Feature for clarinet and percussion over a two-chord vamp, Dm9 and Ebmaj7#11, and a twelve-bar Coda that ends on the rub chord held for two bars before D minor returns. The coda's last D minor is written as the only bar in the track with no Eb anywhere in it.

## Composition

### Form

| Section | Bars | Meter | Texture and intensity | Open space |
|---|---|---|---|---|
| Intro | 4 | 5/4 | percussion and sub-bass, pp | — |
| A1 | 12 | 5/4 | head A on low clarinet, mallets comp, mp | — |
| A2 | 12 | 5/4 | head A again, flute above, mf | — |
| B | 8 | 5/4 | head B on vibraphone in F# minor, mf | — |
| Feature | 12 | 5/4 | sub-bass holds the vamp, mf to f | clarinet and percussion trade two-bar phrases |
| A3 | 12 | 5/4 | head A full band, f | — |
| Coda | 12 | 5/4 | thinning to clarinet and vibraphone, mp to pp | the last four bars are left to the clarinet alone |

### Harmony

```chords
Intro   | Dm9 | Ebmaj7#11 | Dm9 | Ebmaj7#11 |
A1      | Dm9 | Bbmaj7#11 | Gm11 | A7b13 |
        | Dm9 | Ebmaj7#11 | Gm11 | A7alt |
        | Fmaj9 | Ebmaj7#11 | Dm9 | % |
A2 = A1
B       | F#m9 | Dmaj7#11 | Bm11 | C#7b9 |
        | F#m9 | Gmaj7#11 | Em11 | A7alt |
Feature | Dm9 | % | Ebmaj7#11 | % |
        | Dm9 | % | Ebmaj7#11 | % |
        | Gm11 | A7b13 | Dm9 | A7alt |
A3 = A1
Coda    | Dm9 | Ebmaj7#11 | Dm9 | Ebmaj7#11 |
        | Bbmaj7#11 | A7b13 | Dm9 | % |
        | Ebmaj7#11 | % | Dm9 | % |
```

D aeolian with Ebmaj7#11 as the Neapolitan rub. The B section is a chromatic-mediant jump to F# minor; its last bar, A7alt, pivots back to D minor. The Feature is a two-chord vamp a half step apart.

### Core rhythms

```rhythm
meter: 5/4 (3+2)  step: 1/8
low drum  | X . . . . . x . . . |
snare     | . . . . . . X . . o |
hand drum | . o x o . o x o x o |
sub       | X . . x . . . . x . |
cell      | . x . . x . . . . x |
```

The low drum and sub-bass mark the three-group; the snare's backbeat lands on beat four, the start of the two-group, so each bar feels like a funk bar with a slow step added before the backbeat. The hand drum fills the eighths with ghost notes, swung slightly.

### Heads

```abc
X:1
T:Head A
M:5/4
L:1/8
K:D minor
D,3 F,2 A,2 z3 | E2 D2 A,4 z2 | C3 B,2 G,2 z3 | ^C2 E2 F4 z2 |
D,3 F,2 A,2 z3 | _E3 D2 _B,4 z | C2 D2 F2 G4 | _B2 G2 ^C4 z2 |
A4 G2 E2 z2 | G3 F2 _E4 z | D3 A,2 F,4 z | D,10 |]
```

```abc
X:2
T:Head B
M:5/4
L:1/8
K:F# minor
c3 A2 e2 z3 | g3 f2 c4 z | e3 d2 A4 z | =d2 c2 B4 z2 |
c3 A2 e2 z3 | =g3 f2 c4 z | e3 d2 B4 z | =c2 _B2 =G4 z2 |]
```

### Lyrics

None — instrumental.

## Recording

### Round 1

#### Noor Low — centered sub-bass

- Take 1: Roots only on beat one of every bar, each held through the three-group.
- Take 2: Plays the written figure, root on one, a short octave on the and of two and a pickup into the next bar.
- Take 3: Pedals D under the whole A section, ignoring the chord changes.
- Picked by Calder Mallet: Take 2 — the pickup into each bar makes the extra beat feel like a step, not a stumble.

#### Calder Mallet — saturated marimba

- Take 1: Comps A1 with two-note stabs on beat four only, the backbeat doubled.
- Take 2: Comps in the gaps of the clarinet head, stabbing the chord's top two notes in each rest.
- Take 3: Plays steady eighth-note arpeggios under the head.
- Picked by Vela Ring: Take 2 — stabs in the rests answer the clarinet without ever covering it.

#### Vela Ring — vibraphone

- Take 1: Head B in the middle register, motor off, every note rung through its rest.
- Take 2: Head B up an octave with the motor at medium speed.
- Take 3: Head B in two-note thirds, the lower voice a half step flat on the first bar.
- Picked by Rook Ground: Take 1 — the plain bell sound makes the key change clear without dressing it up.

#### Rook Ground — acoustic percussion

- Take 1: The written groove, snare on four, hand drum ghosts, nothing more.
- Take 2: In the Feature, answers each clarinet phrase with a two-bar pattern in sevens across the 5/4, three-seven groupings resolving on the next bar line.
- Take 3: Plays the Feature on frame drum alone with rolls.
- Picked by Merrit Reed: Take 2 — the sevens across the bar make the trade feel like an argument the clarinet has to win back.

#### Merrit Reed — clarinet

- Take 1: Head A low and dark, with each phrase ending a breath early.
- Take 2: Head A with a slow scoop up into each first note, the neo-soul singer's approach on a reed.
- Take 3: Head A with the last bar of each line jumping up an octave.
- Picked by Sela Air: Take 2 — the scoops give the low head a voice, and they never land on the beat.

#### Sela Air — flute

- Take 1: Above A2, long tones on the ninth of each chord, entering a beat late.
- Take 2: Doubles head A two octaves up.
- Take 3: Plays short trills on every Ebmaj7#11 bar.
- Picked by Merrit Reed: Take 1 — the ninths float above the clarinet and never touch its line.

### Round 2

#### Sela Air — flute

- Take 1: Keeps the late ninths and adds a single E natural over the Coda's last Ebmaj7#11, rubbing against the chord.
- Take 2: Plays the late ninths an octave lower, closer to the clarinet.
- Take 3: Drops out of A2 and only plays in A3.
- Picked by Merrit Reed: Take 1 — that one E natural against Eb is the rub carried to the top of the room.

#### Merrit Reed — clarinet

- Take 1: Keeps the scoops and in the Feature answers Rook's sevens with phrases that start on the and of beats.
- Take 2: Plays the Feature in the altissimo register.
- Take 3: Plays the Coda's last four bars as a single held low D.
- Picked by Rook Ground: Take 1 — starting off the beat lets the clarinet pull the trade back into five.

#### Rook Ground — acoustic percussion

- Take 1: Keeps the sevens in the Feature and adds a cross-stick on the and of three in A3.
- Take 2: Plays the whole track at half time.
- Take 3: Doubles the hand-drum part with a shaker.
- Picked by Vela Ring: Take 1 — the cross-stick on the and of three gives A3 a second backbeat without crowding four.

#### Vela Ring — vibraphone

- Take 1: Keeps head B plain and holds a two-note cluster, D and Eb, through the Coda's last rub chord.
- Take 2: Plays head B with heavy vibrato.
- Take 3: Leaves the Coda to the clarinet.
- Picked by Calder Mallet: Take 1 — the D and Eb ringing together is the whole track's dissonance in one strike.

#### Calder Mallet — saturated marimba

- Take 1: Keeps the stabs in the rests and drops out of the Coda after bar 4.
- Take 2: Doubles the stabs with octaves.
- Take 3: Plays the cell, A, C and Eb, under the Feature.
- Picked by Noor Low: Take 1 — leaving the Coda early lets the clarinet's ending be heard alone.

#### Noor Low — centered sub-bass

- Take 1: Keeps the pickups and holds a low D under the Coda's last two bars.
- Take 2: Plays the B section an octave up.
- Take 3: Walks through the B section in quarter notes.
- Picked by the band: Take 1 — the held D under the last bars lets the Eb finally leave.

### Band decision

- Noor Low — centered sub-bass: Round 2, Take 1
- Calder Mallet — saturated marimba: Round 2, Take 1
- Vela Ring — vibraphone: Round 2, Take 1
- Rook Ground — acoustic percussion: Round 2, Take 1
- Merrit Reed — clarinet: Round 2, Take 1
- Sela Air — flute: Round 2, Take 1

Every part kept its first idea and refined it once. Noor's pickups turn the fifth beat into a step, Calder's stabs live in the clarinet's rests, and the Feature becomes a real exchange: Rook's sevens across five against Merrit's off-beat entries. The ending stacks three versions of the rub, the vibraphone's D and Eb, Sela's E natural and Noor's D, before the Eb finally leaves. The band names it Rope Thrown Upward because the B section is pulled up a major third and the clarinet keeps scooping up into its notes.

## Mastery

The Night Operator keeps the clarinet's low head in front of the mallets and slightly left, the sub-bass centered and mono, and the Feature's sevens-against-five unquantized so the argument is audible. The D–Eb cluster in the Coda is left uncompressed so it beats against itself. Targets −16 LUFS integrated, true peak at most −1.2 dBTP, 12 LU loudness range.

## Visuals

### Round 1

#### June Orbit

- Take 1: A rotifer anchored at the bottom of the frame, its two crown wheels spinning with the hand-drum ghosts.
- Take 2: A long green filament hangs from the top of the frame like a rope, and a rotifer climbs it one segment per bar.
- Take 3: A colony of rotifers in a ring, all crowns turning together.
- Picked by Lena Memory: Take 2 — the climbing rotifer is the title before the title exists, and its steps follow the bar.

#### Lena Memory

- Take 1: Draws the vortex each crown pulls in the water as coloured threads that bend into the mouth.
- Take 2: Each clarinet scoop draws a short upward hook on the filament.
- Take 3: A crooked grid of the slide that tilts on the B section.
- Picked by June Orbit: Take 1 — the vortex threads show the crowns working, so the picture has a hunger in it.

### Round 2

#### Lena Memory

- Take 1: Keeps the vortex threads and in the Feature pulls prey specks into the crown along threads that tangle on Rook's sevens.
- Take 2: Recolours the threads on the key change.
- Take 3: Adds a second filament beside the first.
- Picked by June Orbit: Take 1 — tangled threads on the sevens make the Feature's argument something you can watch.

#### June Orbit

- Take 1: Keeps the climb and on the B section's key change the rotifer jumps up three segments at once.
- Take 2: Makes the rotifer fall back down in the Coda.
- Take 3: Spins the crowns twice as fast in A3.
- Picked by the group: Take 1 — a three-segment jump on the major-third leap is the most dramatic move the track earns.

### Group decision

- June Orbit: Round 2, Take 1
- Lena Memory: Round 2, Take 1

June's climb gives the picture a single vertical journey that matches the B section's leap upward, and Lena's vortex threads give the crowns something to eat and something to fight over in the Feature. Together the scene is a small creature hauling itself up a rope while it eats.

### Scene

- **Scene:** rotifer-rope
- **Label:** ROTIFER / ROPE
- **Palette:** background=#04151f, midground=#183a37, primary=#ef6f6c, secondary=#7dd3fc, accent=#f9c80e, highlight=#ff99c8
- **Layers:** water grain, filament rope, rotifer, vortex threads
- **Groups:** Noor Low / filament rope, Calder Mallet / prey specks, Vela Ring / crown wheels, Rook Ground / cilia beat, Merrit Reed / rotifer body, Sela Air / vortex threads
- **Axis:** vertical
- **Picture:** A coral rotifer clings to a green filament that hangs from the top of the frame, its two crown wheels turning and pulling sky-blue threads of water into its mouth; in quiet passages it holds its segment, the wheels turn slowly and the threads lie straight.
- **Motion:** Full: the rotifer climbs one segment per bar, jumps three on the key change, and prey specks tangle into the crown during the Feature. Reduced: the climb steps every two bars and the threads bend half as far. Still: the frame for each score instant is held exactly, with the climb height and thread shapes legible without color.

| Source | Visual behavior |
|---|---|
| Noor Low — centered sub-bass | Sways the filament rope sideways on each root and holds it still under the final D. |
| Calder Mallet — saturated marimba | Drops a prey speck into the water for each stab. |
| Vela Ring — vibraphone | Turns the crown wheels, one notch per note, the notches ringing as long as the note. |
| Rook Ground — acoustic percussion | Beats the cilia along the rotifer's foot; the sevens in the Feature twist them across the bar. |
| Merrit Reed — clarinet | Moves the rotifer's body up the rope, a scoop stretching it before each step. |
| Sela Air — flute | Draws the vortex threads above the crown; the Coda's E natural bends one thread backwards. |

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
