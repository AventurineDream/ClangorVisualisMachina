# Three Moons, One Tide

```toml
[track]
album = "A-03"
band = "B-02"
number = 7
title = "Three Moons, One Tide"
slug = "three-moons-one-tide"
key = "F lydian"
meter = "7/4"
tempo = "1/4=132"
length = "4:28"
composers = ["Iris Current"]
side = "B"

[[credits]]
member = "Iris Current"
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

### Pass 1 — Iris Current

Wrote a left-hand ostinato in 7/4, counted 4+3, over F lydian: the B natural sits in every bar of the figure. The right hand's head starts after a rest in bars 1 and 3 and holds long notes against the ostinato's even eighths. The verse alternates Fmaj7#11 and G/F, the lydian II over the tonic, then walks Em7, Am7 and Dm9 to G13sus4. The hook goes to Bbmaj9 and borrows Abmaj7#11 from F minor before a ii–V home.

### Pass 2 — Iris Current

For the harmonic variety the review asked for, I added an eight-bar Cycle. Three key centres a major third apart, F, D flat and A, each reached through its own dominant: Fmaj7, Ab7, Dbmaj7, E7, Amaj7, C7, back to Fmaj7. It divides the octave into three equal parts, the strangest thing in the song. I opened a 16-bar Solo for Pax Lilt over the ostinato.

### Pass 3 — Iris Current

Rewrote the Outro so it passes through the cycle's keys once more, Dbmaj7 and Amaj7 between the lydian bars, and ends on Fmaj7#11. The Cycle now leaves a trace at the end of the song.

## Composition

### Form

| Section | Bars | Meter | Texture and intensity | Open space |
|---|---|---|---|---|
| Intro | 4 | 7/4 | piano ostinato alone, mp | — |
| A1 | 8 | 7/4 | full band, head A, mf | — |
| A2 | 8 | 7/4 | full band, head A, mf | — |
| Hook1 | 8 | 7/4 | full band, the hook, f | — |
| Cycle | 8 | 7/4 | full band, mf | — |
| A3 | 8 | 7/4 | full band, head A, mf | — |
| Hook2 | 8 | 7/4 | full band, the hook, f | — |
| Solo | 16 | 7/4 | kit over the ostinato, mf to f | Pax Lilt solos over the lydian vamp |
| Hook3 | 8 | 7/4 | full band, ff | — |
| Outro | 8 | 7/4 | full band, mf to p | — |

### Harmony

```chords
Intro | Fmaj7#11 | % | % | % |
A1    | Fmaj7#11 | G/F | Fmaj7#11 | G/F | Em7 | Am7 | Dm9 | G13sus4 |
A2 = A1
Hook1 | Bbmaj9 | Am7 | Gm9 | C13sus4 | Bbmaj9 | Am7 | Abmaj7#11 | Gm7 C7 |
Cycle | Fmaj7 | Ab7 | Dbmaj7 | E7 | Amaj7 | C7 | Fmaj7 | C7sus4 |
A3 = A1
Hook2 = Hook1
Solo  | Fmaj7#11 | G/F | Fmaj7#11 | G/F | Fmaj7#11 | G/F | Fmaj7#11 | G/F |
      | Fmaj7#11 | G/F | Fmaj7#11 | G/F | Fmaj7#11 | G/F | Fmaj7#11 | G/F |
Hook3 = Hook1
Outro | Fmaj7#11 | G/F | Dbmaj7 | Amaj7 | Fmaj7#11 | G/F | Dbmaj7 | Fmaj7#11 |
```

**Verse.** F lydian: G/F puts the B natural, the raised fourth, in the bass's upper partials, and the walk down iii, vi, ii to a suspended V stays in the mode.

**Hook.** IV, iii, ii, V of F, with Abmaj7#11, the flat-three borrowed from F minor, before the final ii–V.

**Cycle.** Three major-key centres a major third apart, F, D flat and A, each approached through its own dominant (Ab7, E7, C7).

**Outro.** Dbmaj7 and Amaj7 return as chords without their dominants, so the cycle sounds as colour.

### Core rhythms

```rhythm
meter: 7/4 (4+3)  step: 1/8
kick     | x . . . x . . . x . . . x . |
snare    | . . X . . . X . . . X . . o |
hat      | . x . x . x . x . x . x . x |
piano LH | x . x . x . x . x . x . x . |
```

The kick falls every half note, so the bar's last group, three beats long, ends with a short gap before the next downbeat.

### Heads

```abc
X:1
T:Head A
M:7/4
L:1/8
Q:1/4=132
K:F lydian
V:RH
z2 c2 e2 a4 g4 | b4 a2 g6 z2 | z2 c2 e2 a4 b4 | d'6 b2 g4 z2 |
e4 g2 b4 d2 z2 | c'4 b2 a4 e2 z2 | f4 e2 d4 a2 z2 | c8 z6 |]
V:LH
F,2 C2 E2 C2 B,2 E2 A2 | F,2 D2 G2 D2 B,2 D2 G2 | F,2 C2 E2 C2 B,2 E2 A2 | F,2 D2 G2 D2 B,2 D2 G2 |
E,2 B,2 D2 B,2 G,2 B,2 E2 | A,,2 E,2 G,2 E,2 C2 E,2 A,2 | D,2 A,2 C2 A,2 F,2 A,2 E2 | G,,2 D,2 F,2 C2 z6 |]
```

```abc
X:2
T:Hook
M:7/4
L:1/8
Q:1/4=132
K:F lydian
d4 c2 _B2 f6 | e4 c2 A2 g6 | _B4 A2 G2 d6 | f4 a2 g8 |
d4 c2 _B2 a6 | g4 e2 c2 e6 | _e4 d2 c2 g6 | _B4 A2 G2 E6 |]
```

### Lyrics

None — instrumental.

## Recording

### Round 1

#### Iris Current — acoustic piano

- Take 1: Plays the ostinato staccato and steady with a legato right hand above it. In the Cycle each new chord is a held two-handed chord with no melody. Under the Solo the ostinato runs alone.
- Take 2: Plays the ostinato legato with pedal, and the right hand comes in on beat two of each verse bar. In the Cycle the right hand plays the head's first-bar shape on each new root, F, D flat and A, so one tune passes through three keys. Under the Solo the ostinato leaves out its three-group in every other bar.
- Take 3: Plays the head an octave higher with the hands two octaves apart, and the Cycle as arpeggios.
- Picked by Mica Low: Take 2 — one tune carried through three keys makes the Cycle something you can follow, and the ostinato's missing three-groups give the Solo a floor with holes in it.

#### Mica Low — pitched electronic bass

- Take 1: Plays a root on the first beat of each group, two notes a bar.
- Take 2: Plays only in the bar's three-group and is silent in the four-group, leaving the four to the piano's ostinato. The Cycle's roots fall by major thirds, F, D flat, A, with a slide into each. Silent through the Solo.
- Take 3: Walks quarter notes through every bar, seven a bar.
- Picked by Pax Lilt: Take 2 — with the bass gone in the Solo, the kit gets the low register, and a bass that only speaks in the three-group makes the 4+3 split something you dance to.

#### Pax Lilt — drum kit

- Take 1: Plays the grid as written. The Solo is 16 bars built on the split, toms in the four-group and snare in the three-group.
- Take 2: Plays only kick and hat in the verses and adds the snare in the hooks. The Solo opens with the kick alone on beat one for four bars and adds one voice every four bars: hat, snare, then toms.
- Take 3: Plays seven straight quarter-note kicks a bar, four on the floor stretched to seven, and a busy Solo.
- Picked by Mica Low: Take 2 — a solo that starts with one kick and adds a voice every four bars is a drum solo that leaves room, and saving the snare for the hooks lifts them.

### Round 2

#### Pax Lilt — drum kit

- Take 1: Round 1 take 2, but in the Cycle the kick plays only on each bar's first beat, marking each change of key and nothing else.
- Take 2: Round 1 take 2, but the Solo's last four bars are seven straight kicks a bar, a run-up into Hook3.
- Take 3: Round 1 take 2, playing four on the floor in the four-group of the hooks and leaving their three-group empty.
- Picked by Mica Low: Take 2 — the solo builds for twelve bars and then runs straight into the last hook, the most pop four bars in the song.

#### Mica Low — pitched electronic bass

- Take 1: Round 1 take 2, but in the Outro it plays the cycle's roots, F, D flat and A, under Dbmaj7 and Amaj7, and lands on F with the bite.
- Take 2: Round 1 take 2, holding B flat for two bars under each hook's Bbmaj9.
- Take 3: Round 1 take 2, but in A3 it answers the head's last bar with the same notes an octave lower.
- Picked by Iris Current: Take 1 — the cycle's roots coming back in the Outro let the song end by remembering its strangest moment, and the bite on the last F is a full stop.

#### Iris Current — acoustic piano

- Take 1: Round 1 take 2, with Hook3's right hand an octave up.
- Take 2: Round 1 take 2, but in the Outro the right hand keeps the head in F while the left hand moves its ostinato down to D flat and then A with the Outro chords. For one bar at a time the hands are in two keys a major third apart.
- Take 3: Round 1 take 2, silent under the Solo.
- Picked by the band: Take 2 — the hands sitting in two keys for a bar is the Cycle's idea done by one player, and it leaves the last bar's return to F sounding like the tide coming in.

### Band decision

- Iris Current — acoustic piano: Round 2, Take 2
- Mica Low — pitched electronic bass: Round 2, Take 1
- Pax Lilt — drum kit: Round 2, Take 2

The verses float on the lydian ostinato, with the bass speaking only in each bar's three-group, so the 4+3 split is what moves you. In the Cycle one tune passes through three keys a major third apart. The Solo starts from a single kick and builds to a run of straight kicks into the last hook. In the Outro the left hand visits D flat and A while the right hand stays in F, the bass walks the cycle's roots, and everyone lands on F. We named it for the three key centres, three moons pulling one tide. Three Moons, One Tide.

## Mastery

The Night Operator sets the balance, tone, space, dynamics and loudness for this track. The ostinato is the floor, so the piano's left hand is kept slightly louder than usual and centred, with the right hand to its right. The bass, which speaks only in each three-group, is kept clear of the kick's half-note pulse by a small cut at 80 Hz in the kick. In the Outro's two-key bars the hands are panned a little apart so both keys are heard. The Solo's build is left uncompressed. Loudness range is about 11 LU. The rendering reference is -16 LUFS integrated, with true peak at most -1.2 dBTP.

## Visuals

### Round 1

#### Silt Index

- Take 1: Three pale bodies sit at the points of a wide, lopsided triangle, low left, high centre and low right. In the Cycle the weight shifts from one body to the next with each key change.
- Take 2: One body that changes shape at each key change.
- Take 3: Three bodies in a row along the bottom.
- Picked by Nerve Current: Take 1 — three bodies, one per key centre, make the Cycle readable as a change of weight, and the lopsided triangle keeps the picture off balance.

#### Nerve Current

- Take 1: The ostinato is a grey current that loops around the body of the current key; the right hand is a teal current drawn above it. The bass is pressure in the three-group only, and the kit's fractures crack in the half-note pulse.
- Take 2: The ostinato drawn as a ring of fourteen ticks, one per eighth.
- Take 3: The currents drawn only in the hooks.
- Picked by Silt Index: Take 1 — a current that loops around whichever body holds the key shows where the music is standing, and the bass's three-group pressure gives the bar its tilt.

### Round 2

#### Nerve Current

- Take 1: Round 1 take 1, but in the Outro the grey current loops around the D flat and A bodies while the teal current stays over the F body, so the two hands are drawn at two places at once.
- Take 2: Round 1 take 1, with the Solo's added voices drawn as more fractures every four bars.
- Take 3: Round 1 take 1, with the currents leaving traces between the bodies.
- Picked by Silt Index: Take 1 — the hands drawn over two different bodies is the two-key Outro made visible, and the teal current never leaving F shows which hand stays home.

#### Silt Index

- Take 1: Round 1 take 1, with a thin amber rim on the F body in the Outro's last bar only, when everyone lands there.
- Take 2: Round 1 take 1, with the triangle rotating a third of a turn per key change in the Cycle.
- Take 3: Round 1 take 1, with the bodies shrinking in the Solo.
- Picked by the group: Take 1 — the amber is earned by the last bar's arrival, drawn as an edge on one body rather than as light.

### Group decision

- Silt Index: Round 2, Take 1
- Nerve Current: Round 2, Take 1

Three bodies hold the three key centres in a lopsided triangle. The ostinato's current loops around whichever holds the key, and the Cycle moves the weight from body to body. In the Outro the two hands are drawn over two bodies at once. On the last bar both currents return to the F body, which takes a thin amber rim.

### Scene

- **Scene:** three-moons-one-tide
- **Label:** THREE MOONS / ONE TIDE
- **Palette:** #0a1220, #6a7a80, #d8ab55
- **Picture:** A deep blue field with three pale mineral-grey bodies at the points of a wide, lopsided triangle. A grey current loops around the body that holds the key, with a fine teal current above it. In quiet passages the frame holds the triangle with one looping current around the F body. In the last bar the F body has a thin amber rim. Without color it reads as three grey masses, a looping dim line and a bright line on black.
- **Motion:** Full: the loop traces at the ostinato's speed, fractures crack on each half note and heal within a beat, and the weight moves between bodies at each key change. Reduced: the loop moves at half speed and the weight moves only at section boundaries. Still: each section holds the frame of its first bar, and the same score position always draws the same frame.

| Source | Visual behavior |
|---|---|
| Iris Current — acoustic piano | The left-hand ostinato loops around the body of the current key; the right hand is a teal current above it. In the Outro the two are drawn over different bodies. |
| Mica Low — pitched electronic bass | Pressure in each bar's three-group only; the cycle's roots shift the weight between bodies. |
| Pax Lilt — drum kit | Fractures on the half-note pulse; in the Solo, more voices draw more fractures. |
| Cycle | The weight moves from the F body to the D flat body to the A body and back. |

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
