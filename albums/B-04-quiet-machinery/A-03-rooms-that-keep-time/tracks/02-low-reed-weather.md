# Low Reed Weather

```toml
[track]
album = "A-03"
band = "B-04"
number = 2
title = "Low Reed Weather"
slug = "low-reed-weather"
key = "F lydian"
meter = "7/8"
tempo = "1/8=160"
length = "4:41"  # from the form: 104 bars of 7/8 at 1/8=160 (273 s) plus the 8 s tail
composers = ["Merrit Reed"]

[[credits]]
member = "Merrit Reed"
part = "composition"
model = "meta/muse-spark-1.3"

[[credits]]
member = "Noor Low"
part = "centered sub-bass"
model = "meta/muse-spark-1.3"

[[credits]]
member = "Calder Mallet"
part = "saturated marimba"
model = "meta/muse-spark-1.3"

[[credits]]
member = "Vela Ring"
part = "vibraphone"
model = "meta/muse-spark-1.3"

[[credits]]
member = "Rook Ground"
part = "acoustic percussion"
model = "meta/muse-spark-1.3"

[[credits]]
member = "Merrit Reed"
part = "clarinet"
model = "meta/muse-spark-1.3"

[[credits]]
member = "Sela Air"
part = "flute"
model = "meta/muse-spark-1.3"

[[credits]]
member = "The Night Operator"
part = "mastering"
model = "meta/muse-spark-1.3"

[[credits]]
member = "Surveyor Null"
part = "visuals"
model = "meta/muse-spark-1.3"

[[credits]]
member = "Copper Measure"
part = "visuals"
model = "meta/muse-spark-1.3"
```

## Composition passes

### Pass 1 — Merrit Reed

Wrote the cell for the low clarinet: F, C and E as single eighths with rests between them, grouped 2+2+3 in 7/8 at 1/8=160. Head A is eight bars of that cell fitted to Fmaj7, G13, Cmaj7 and Dm7, descending where the marimba's version climbs. The form is an eight-bar clarinet intro, then A1, B1, A2, a twenty-four-bar Feature, B2, A3 and an eight-bar coda.

### Pass 2 — Merrit Reed

Head B went to the marimba as fragments — single strikes in the clarinet's rests, never the whole cell — so the low head stays the track's weather and the mallets only report it. The Feature keeps the A changes and trades two-bar measurements between clarinet and marimba, each ending a bar early.

### Pass 3 — Merrit Reed

Changed one interval: the coda's last four bars move from Fmaj7 to F7. The E natural falls to E flat, so the track's brightness is withdrawn by one note, in the last bars, and the clarinet holds it because a reed can darken a note without striking it again. Added an eight-second free tail for the vibraphone's last ring.

## Composition

### Form

| Section | Bars | Meter | Texture and intensity | Open space |
|---|---|---|---|---|
| Intro | 8 | 7/8 | clarinet cell alone, pp | — |
| A1 | 16 | 7/8 | head A on clarinet over sub-bass roots, mp | — |
| B1 | 8 | 7/8 | head B fragments on marimba, clarinet rests, mp | — |
| A2 | 16 | 7/8 | head A with vibraphone answers in the rests, mf | — |
| Feature | 24 | 7/8 | clarinet and marimba over bass and percussion, mp to mf | clarinet and marimba trade two-bar measurements over the A changes |
| B2 | 8 | 7/8 | head B again, flute above, mf | — |
| A3 | 16 | 7/8 | head A full weight, f | flute free counterlines in bars 13–16 |
| Coda | 8 | 7/8 | head C on clarinet, the band thinning, mp to pp | — |
| Tail | 8s | free | vibraphone decay and room air, ppp | the whole tail, the last ring left open |

### Harmony

```chords
Intro | Fmaj7 | % | G13 | % |
      | Fmaj7 | % | Cmaj7 | Dm7 |
A1    | Fmaj7 | % | G13 | % |
      | Fmaj7 | % | Cmaj7 | Dm7 |
      | Fmaj7 | G13 | Cmaj7 | Dm7 |
      | Fmaj7 | % | G13 | Dm7 |
B1    | Dm7 | % | Em7 | % |
      | Cmaj7 | % | G13 | % |
A2 = A1
Feature | Fmaj7 | % | G13 | % |
        | Fmaj7 | % | Cmaj7 | Dm7 |
        | Fmaj7 | G13 | Cmaj7 | Dm7 |
        | Fmaj7 | % | G13 | Dm7 |
        | Fmaj7 | % | G13 | % |
        | Dm7 | % | Em7 | G13 |
B2 = B1
A3 = A1
Coda  | Fmaj7 | % | Dm7 | % |
      | G13 | Dm7 | F7 | % |
```

F lydian throughout; the B natural in G13 is the mode's colour. The A changes return unaltered in A2 and A3, and the Feature's last eight bars borrow the B section's Dm7 and Em7. The only harmonic change on the track is in the last four bars of the coda, where Fmaj7 becomes F7 and the E natural falls a half step to E flat.

### Core rhythms

```rhythm
meter: 7/8 (2+2+3)  step: 1/8
sub   | X . . x . . . | X . . . . x . |
cell  | . . x . x . . | . . x . . . . |
vibes | . . . . x . . | . . . . . . x |
perc  | X . o . x . o | X . o . x . . |
```

The sub-bass marks the first group and lets the 3-group hang, the marimba fragments land only in the clarinet's rests, the vibraphone strikes once a bar, and the percussion makes the 2+2+3 grouping countable without filling it.

### Heads

```abc
X:1
T:Head A
M:7/8
L:1/8
K:F lydian
F2 C2 E3 | A2 G2 F3 | z2 A2 B3 | c2 B2 A3 |
F2 C2 E3 | A2 G2 E3 | D2 C2 B3 | F7 |]
```

```abc
X:2
T:Head B
M:7/8
L:1/8
K:F lydian
C2 z2 E3 | D2 z2 C3 | B2 z2 A3 | G2 z2 F3 |
C2 z2 E3 | D2 E2 F3 | E2 D2 C3 | F7 |]
```

```abc
X:3
T:Head C
M:7/8
L:1/8
K:F lydian
F2 C2 _E3 | D2 C2 B3 | A2 G2 F3 | C2 B2 A3 |
F2 C2 _E3 | D2 C2 B3 | A3 G2 F2 | F7 |]
```

### Lyrics

None — instrumental.

## Recording

### Round 1

#### Noor Low — centered sub-bass

- Take 1: Holds F and G pedals across whole A sections, entering only on the first group of each bar.
- Take 2: Marks the first group of every bar with a short root, adds a fifth under the 3-group every fourth bar, and rests through B1.
- Take 3: Plays the cell's rhythm an octave below the clarinet through A2, doubling the head's shape in the floor.
- Picked by Calder Mallet: Take 2 — the floor should report the grouping, not repeat the melody.

#### Calder Mallet — saturated marimba

- Take 1: Strikes the head B fragments exactly in the clarinet's rests, dry and even.
- Take 2: Anticipates the last fragment of each B bar by an eighth, so the clarinet's next entry feels pulled forward.
- Take 3: Plays the full cell under head A in A3, doubling the clarinet at pitch.
- Picked by Vela Ring: Take 2 — one anticipated fragment per bar is enough weather; doubling is a second forecast.

#### Vela Ring — vibraphone

- Take 1: Answers head A's last note in A2 with a single ring per bar, middle register, mp.
- Take 2: Strikes the B natural in B1's Em7 bars and lets it ring across the bar line, the lydian colour held open.
- Take 3: Plays soft broken chords under the whole Feature, filling the trades' silences.
- Picked by Rook Ground: Take 2 — holding the B natural across the bar line is the track's clearest statement of its mode.

#### Rook Ground — acoustic percussion

- Take 1: Marks the 2+2+3 grouping with dry clicks on each group head and nothing else.
- Take 2: Adds a low hand-drum stroke on the 3-group from A2, ghosted pickups into each Feature trade, and drops out for the Feature's last eight bars.
- Take 3: Plays continuous eighth-note patterns through A3, evening out the asymmetry.
- Picked by Merrit Reed: Take 2 — dropping out for the last trades lets the clarinet finish the Feature alone, as written.

#### Merrit Reed — clarinet

- Take 1: Plays head A as written, low and breath-led, every rest left empty.
- Take 2: Ends each Feature measurement a bar early, so the marimba's answer starts in silence.
- Take 3: Takes head A up an octave in A3, bright against the vibraphone.
- Picked by Sela Air: Take 2 — ending early is the difference between trading and interrupting.

#### Sela Air — flute

- Take 1: Enters in B2 with a high soft line above head B, gone by the bar line.
- Take 2: Answers head A's final F in A3 bars 13–16 with two descending notes per bar.
- Take 3: Doubles head C's E flat in the coda at pp.
- Picked by the band: Take 2 — the coda's darkened note belongs to the clarinet alone; the flute's work is the weather above A3.

### Round 2

#### Sela Air — flute

- Take 1: Keeps the A3 answers, moves them to A2 as well.
- Take 2: Answers only in A3 bars 15–16, one note per bar, released before the clarinet's next entry.
- Take 3: Sits out the whole track except the tail's last ring, doubling the vibraphone at pp.
- Picked by Merrit Reed: Take 2 — one note a bar is a reply; two is a second melody.

#### Merrit Reed — clarinet

- Take 1: Keeps the early endings, shortens the last Feature measurement to one bar.
- Take 2: Plays head C's E flat with a breath-stop ending, so the darkening is heard as a withdrawal.
- Take 3: Takes the Intro cell an octave higher, saving the low register for A1.
- Picked by Rook Ground: Take 2 — a breath-stop on the altered note makes the whole track's light change audible.

#### Rook Ground — acoustic percussion

- Take 1: Keeps the Round 1 pattern, adds one low stroke under the coda's first F7 bar.
- Take 2: Drops to group-head clicks only in B2.
- Take 3: Fills across A3 bars 15–16 into the coda.
- Picked by Vela Ring: Take 1 — one low stroke under the E flat grounds the darkening without announcing it.

#### Vela Ring — vibraphone

- Take 1: Keeps the held B natural, lets the tail's last ring start from head C's final F.
- Take 2: Strikes the coda's E flat with a hard mallet at mf.
- Take 3: Softens every A2 answer to pp so the clarinet stays in front.
- Picked by Calder Mallet: Take 1 — the tail should be the room after the weather passes.

#### Calder Mallet — saturated marimba

- Take 1: Keeps the anticipated fragments, squares them in the coda.
- Take 2: Plays the Intro's last two bars with the clarinet, a fragment early.
- Take 3: Adds low F strikes under every B bar line.
- Picked by Noor Low: Take 1 — squaring the coda lets the E flat arrive unadorned.

#### Noor Low — centered sub-bass

- Take 1: Keeps the group-head roots, holds a single low F under the coda.
- Take 2: Walks through B1's Dm7 and Em7.
- Take 3: Drops out of A3 bars 13–16 under the flute's answers.
- Picked by the band: Take 1 — a held F under the altered chord leaves the E flat as the only change.

### Band decision

- Noor Low — centered sub-bass: Round 2, Take 1
- Calder Mallet — saturated marimba: Round 2, Take 1
- Vela Ring — vibraphone: Round 2, Take 1
- Rook Ground — acoustic percussion: Round 2, Take 1
- Merrit Reed — clarinet: Round 2, Take 2
- Sela Air — flute: Round 2, Take 2

The combination keeps the 7/8 grouping countable and the low clarinet in front: Noor marks the groups, Rook ghosts the pickups, Calder's fragments report the weather from the rests, and Vela holds the B natural open so the mode is never in doubt. The coda's single E flat, breath-stopped and grounded by one low drum stroke, withdraws the track's brightness by exactly one note. The band names the track Low Reed Weather because the clarinet's low line is the pressure system everything else moves under.

## Mastery

The Night Operator keeps Noor Low's sub-bass mono and centered below 100 Hz and the clarinet close and dry, so its breath-stops read as events. The marimba fragments sit slightly wide of center, the vibraphone's held B natural is left uncompressed across its bar lines, and the coda's F7 is kept 2 LU under A3. Targets −16 LUFS integrated, true peak at most −1.2 dBTP, and 11 LU loudness range.

## Visuals

### Round 1

#### Surveyor Null

- Take 1: Builds two translucent sheets crossing at the room's center, edge-lit, on a black floor.
- Take 2: Builds the crossing sheets with seven navigation marks along the floor, one per 7/8 group cycle.
- Take 3: Builds a single vertical sheet with a horizontal slit at clarinet height.
- Picked by Copper Measure: Take 2 — the marks let the light show the grouping; the sheets alone only show the room.

#### Copper Measure

- Take 1: Tilts the nearer sheet by one degree per clarinet phrase, so the crossing line travels slowly across the floor.
- Take 2: Traces each clarinet note as a low oxidized-blue line along the floor, length matched to the note.
- Take 3: Washes both sheets lilac on every group head.
- Picked by Surveyor Null: Take 2 — a floor trace under a low reed line is the score at ankle height, where this track lives.

### Round 2

#### Copper Measure

- Take 1: Keeps the floor traces, turns the coda's E flat trace copper, and lets the tail's last trace fade at the ring's rate.
- Take 2: Raises the traces onto the sheets during A3.
- Take 3: Shortens every trace to half its note.
- Picked by Surveyor Null: Take 1 — one copper trace on the floor is the darkened note, seen from above.

#### Surveyor Null

- Take 1: Keeps the crossing sheets, narrows the angle between them during the Feature so the trades happen in a closing wedge.
- Take 2: Opens the sheets flat at A3.
- Take 3: Removes the navigation marks after B1.
- Picked by the group: Take 1 — a closing wedge is what two voices trading measurements look like.

### Group decision

- Surveyor Null: Round 2, Take 1
- Copper Measure: Round 2, Take 1

Surveyor's crossing sheets give the low clarinet a room whose geometry answers its phrases, and Copper's floor traces keep every event at the height the music occupies. The wedge narrows for the trades and the single copper trace marks the E flat, so the track's one darkening is visible as well as audible.

### Scene

- **Scene:** crossing-sheets
- **Label:** CROSSING / SHEETS
- **Palette:** #0a0e1a, #2e4a6b, #c47b4a
- **Picture:** Two translucent sheets cross at the center of a black room above seven floor navigation marks; in quiet passages the sheets stand nearly parallel, the floor traces short, and the marks dim.
- **Motion:** Full: each clarinet phrase tilts the nearer sheet one degree, sub-bass group-heads pulse the floor marks, marimba fragments tick the crossing line, vibraphone rings draw oxidized-blue traces along the floor, percussion ghosts flicker the marks' edges, and flute answers slide a thin high sheet across the top; the coda's E flat draws the room's only copper trace. Reduced: tilts halve, traces step at half length, marks hold steady. Still: the exact sheet angle, trace lengths and mark positions for that score instant freeze in place; angle and trace length keep every event legible without color.

| Source | Visual behavior |
|---|---|
| Noor Low — centered sub-bass | Pulses the seven floor marks on each group head; holds one mark lit through the coda. |
| Calder Mallet — saturated marimba | Ticks the crossing line where the sheets meet, once per fragment, a half-step early in A2/A3. |
| Vela Ring — vibraphone | Draws an oxidized-blue floor trace for each note, as long as its ring; the held B natural draws across a full bar. |
| Rook Ground — acoustic percussion | Flickers the marks' edges on ghosted pickups; one low stroke brightens the floor line under the first F7 bar. |
| Merrit Reed — clarinet | Tilts the nearer sheet one degree per phrase; the breath-stopped E flat stops the tilt mid-degree. |
| Sela Air — flute | Slides a thin high sheet across the top in A3 bars 15–16, one note per bar. |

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
