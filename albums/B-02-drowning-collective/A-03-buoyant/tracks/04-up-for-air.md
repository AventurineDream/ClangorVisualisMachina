# Up for Air

```toml
[track]
album = "A-03"
band = "B-02"
number = 4
title = "Up for Air"
slug = "up-for-air"
key = "Ab major"
meter = "4/4"
tempo = "1/4=88"
length = "4:10"
composers = ["Iris Current"]
side = "A"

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

Wrote a slow dance in A flat major at 1/4=88, the side's last song. Head A puts the right hand on long notes with rests between them, and the left hand answers in the rests. The verse moves Abmaj9, Cm7, Fm9 and then Dbm6, the minor four borrowed from A flat minor. Its F flat, written as E natural, is the one dark note in the verse. The hook starts on Dbmaj9 and goes through C7#9, a secondary dominant to Fm9, then an ii–V into D flat.

### Pass 2 — Iris Current

The review asked for harmonic variety, so the last two hooks move up a minor third, from A flat to B major. A key change is the most pop thing a song can do, and we have never done one. So the change does not arrive as a jump, I put a 20-second free Space before Hook3, for piano alone, and ended the Solo on F#13sus4, the dominant of the new key, so the Space already leans toward B.

### Pass 3 — Iris Current

Split the Solo into two eight-bar halves, Mica Low first and then me, and added an eight-bar Coda in B with the kit out: Bmaj9 against Em6, the same borrowed minor four as the verse, now in the new key.

## Composition

### Form

| Section | Bars | Meter | Texture and intensity | Open space |
|---|---|---|---|---|
| Intro | 4 | 4/4 | piano alone, p | — |
| A1 | 8 | 4/4 | full band, head A, mp | — |
| A2 | 8 | 4/4 | full band, head A, mp | — |
| Hook1 | 8 | 4/4 | full band, the hook, mf | — |
| A3 | 8 | 4/4 | full band, head A, mp | — |
| Hook2 | 8 | 4/4 | full band, the hook, mf | — |
| Solo | 16 | 4/4 | bass then piano over kit, mf | Mica Low solos bars 1–8, Iris Current bars 9–16 |
| Space | 20s | free | piano alone, pp, rubato | the whole section, Iris Current alone |
| Hook3 | 8 | 4/4 | full band, the hook in B major, f | — |
| Hook4 | 8 | 4/4 | full band, the hook in B major, f | — |
| Coda | 8 | 4/4 | piano and bass, kit out, p | — |

### Harmony

```chords
Intro | Abmaj9 | Dbm6 | Abmaj9 | Dbm6 |
A1    | Abmaj9 | Cm7 | Fm9 | Dbm6 | Abmaj9 | Cm7 | Bbm9 | Eb13sus4 |
A2 = A1
Hook1 | Dbmaj9 | C7#9 | Fm9 | Ebm7 Ab7 | Dbmaj9 | Dbm6 | Abmaj9/C | Eb13sus4 |
A3 = A1
Hook2 = Hook1
Solo  | Abmaj9 | Cm7 | Fm9 | Dbm6 | Abmaj9 | Cm7 | Bbm9 | Eb13sus4 |
      | Abmaj9 | Cm7 | Fm9 | Dbm6 | Abmaj9 | Cm7 | Bbm9 | F#13sus4 |
Hook3 | Emaj9 | D#7#9 | G#m9 | F#m7 B7 | Emaj9 | Em6 | Bmaj9/D# | F#13sus4 |
Hook4 = Hook3
Coda  | Bmaj9 | Em6 | Bmaj9 | Em6 | Bmaj9 | % | % | % |
```

**Verse.** A flat major, I–iii–vi, then iv borrowed from A flat minor, Dbm6.

**Hook.** IV, then V of vi (C7#9) into vi, then ii–V into IV.

**Key change.** The Solo's last bar replaces Eb13sus4 with F#13sus4, the dominant of B. The Space is free time over that suspension. Hook3, Hook4 and the Coda are the same progressions a minor third up, in B major.

**Coda.** The borrowed minor four, Em6, returns as the last colour.

### Core rhythms

```rhythm
meter: 4/4  step: 1/16
kick  | x . . x . . . . . . x . . . . . |
snare | . . . . . . . . X . . . . . . o |
hat   | x . x o x . x o x . x o x . x . |
```

The snare is on beat three only: a half-time feel at 88, slow enough to sway to.

### Heads

```abc
X:1
T:Head A
M:4/4
L:1/8
Q:1/4=88
K:Ab
V:RH
c4 B2 G2 | E4 z2 G2 | A3 G F2 C2 | =E4 z4 |
c4 e2 g2 | g4 f2 e2 | d3 c B2 F2 | A6 z2 |]
V:LH
A,,4 z2 E,2 | C,4 z B,, G,2 | F,,4 z2 A,2 | D,,4 =E,2 A,2 |
A,,4 z2 C2 | C,4 z2 G,2 | B,,4 z2 D2 | E,,4 B,,2 D,2 |]
```

```abc
X:2
T:Hook
M:4/4
L:1/8
Q:1/4=88
K:Ab
V:RH
f2 e2 c4 | =e2 g2 _e4 | c2 A2 G4 | _G2 B2 c2 G2 |
f2 e2 c'4 | b2 a2 =e4 | c3 B G2 E2 | F6 z2 |]
V:LH
D,,4 A,2 C2 | C,,4 B,,2 =E,2 | F,,4 C,2 A,2 | E,,2 D,2 A,,2 G,2 |
D,,4 A,2 C2 | D,,4 =E,2 B,2 | C,4 G,2 E2 | E,,4 B,,2 D,2 |]
```

The hook is written in A flat; Hook3 and Hook4 play it a minor third up, in B major.

### Lyrics

None — instrumental.

## Recording

### Round 1

#### Iris Current — acoustic piano

- Take 1: Plays head A as written at mp, the left hand held with the pedal under each long right-hand note. The Intro puts the Dbm6's E natural at the top of the chord. In the Space the right hand plays head A loosely, alone.
- Take 2: Lays the right hand an eighth behind the beat in every verse bar, a slow-jam lean. The left hand plays only in odd bars, so even bars have a single voice. The second half of the Solo is two-handed and spare, mostly in the middle register. The Space is five seconds of silence, then one held F#13sus4 chord.
- Take 3: Plays everything an octave higher, light and glassy, and fills the Space with arpeggios.
- Picked by Mica Low: Take 2 — the late right hand gives the song its sway, and with the left hand only in odd bars the even bars are where the bass can speak.

#### Mica Low — pitched electronic bass

- Take 1: Long notes under the verses, roots on the downbeats, with a slow glide from D flat down to the E natural in each Dbm6 bar. The Solo is one eight-bar sentence.
- Take 2: Plays syncopated sixteenth pickups into the half-time snare, filling the even bars the piano leaves. The Solo is two four-bar sentences, the second answering the first a fourth higher.
- Take 3: Plays a pure sub-bass sine with no upper partials, felt more than heard, and takes the Solo high.
- Picked by Pax Lilt: Take 2 — sixteenth pickups into beat three give the half-time snare something to land on, and the answer a fourth up ends the bass solo as a question my kit can take.

#### Pax Lilt — drum kit

- Take 1: Plays the half-time grid as written, brushes on the snare.
- Take 2: Plays sticks, leaving out the beat-three snare in every fourth bar, with ghosted, swung sixteenths on the hat. Silent through the Coda.
- Take 3: Keeps half time in the verses and doubles to a full-time backbeat on two and four in the hooks. Silent through the Coda.
- Picked by Mica Low: Take 3 — doubling the backbeat in the hooks makes them lift without anyone playing louder, and the verses stay slow enough for my pickups.

### Round 2

#### Pax Lilt — drum kit

- Take 1: Round 1 take 3, with the hat opening on every and in Hook3 and Hook4.
- Take 2: Round 1 take 3, but the kit does not play the first beat of Hook3, so the new key arrives on piano and bass alone and the kit comes in on beat two.
- Take 3: Round 1 take 3, adding round 1 take 2's missing snare in every fourth verse bar.
- Picked by Mica Low: Take 2 — leaving out Hook3's first beat lets the key change be heard before it is danced to, and the kit coming in on beat two is a push into B.

#### Mica Low — pitched electronic bass

- Take 1: Round 1 take 2, but holds F sharp a bar into Hook3 before resolving to E, so the dominant hangs over the new key.
- Take 2: Round 1 take 2, but over the Space's last two seconds it glides from A flat up to B, carrying the key change in one voice.
- Take 3: Round 1 take 2, silent in the Coda.
- Picked by Iris Current: Take 2 — the glide from A flat to B is the minor third the song climbs, played as one sound, and it arrives as my hands reach the new key.

#### Iris Current — acoustic piano

- Take 1: Round 1 take 2, but in the Space the right hand plays head A's first four bars in B major, alone and slow, so the new key arrives first as a melody.
- Take 2: Round 1 take 2, with the second half of the Solo played by the left hand alone.
- Take 3: Round 1 take 2, but the Coda alternates Bmaj9 and Em6 with the right hand climbing an octave every two bars.
- Picked by the band: Take 1 — hearing the verse melody in B before the band gets there makes the key change feel like a memory coming true, not a gear shift.

### Band decision

- Iris Current — acoustic piano: Round 2, Take 1
- Mica Low — pitched electronic bass: Round 2, Take 2
- Pax Lilt — drum kit: Round 2, Take 2

The key change is the song, and all three takes are built around it. Iris Current plays the verse melody in B alone in the Space. Mica Low's glide from A flat to B ends the Space, and Pax Lilt leaves out Hook3's first beat so the new key sounds before the groove returns. Before that, the half-time verses keep the late right hand and the bass's pickups in the even bars, slow enough to sway to. The song rises a minor third and breathes before it does. We named it after that rise. Up for Air.

## Mastery

The Night Operator sets the balance, tone, space, dynamics and loudness for this track. This closes side A, so it has the most room on the side: the piano has a longer hall than the other side A tracks, and the Space keeps all of its decay. Hook3 and Hook4 in B are matched in loudness to Hook1 and Hook2, not pushed up, so the key change sounds like a lift in pitch and not a jump in level. The bass's glide is kept mono and clean. Loudness range is about 12 LU. The rendering reference is -16 LUFS integrated, with true peak at most -1.2 dBTP.

## Visuals

### Round 1

#### Silt Index

- Take 1: A large body rests on the bottom edge through the verses and rises a short way in each hook. In the Space it lifts slowly, and from Hook3 it sits a fixed step higher, a minor third's worth.
- Take 2: Two bodies, one left and one right, drifting together in the hooks.
- Take 3: A body that splits into small bubbles in the Space.
- Picked by Nerve Current: Take 1 — a body that rises by a fixed step at the key change is the modulation drawn as a distance, and it leaves the top of the frame open for the currents.

#### Nerve Current

- Take 1: The right hand is a slow teal current of long strokes and the left hand a grey current that moves only in the rests. The bass is pressure from below; the kit's half-time snare cracks one fracture per bar.
- Take 2: The currents are drawn as vertical columns rising from the body, one per note.
- Take 3: The bass's pickups are drawn as short arrows pointing at the snare's fracture.
- Picked by Silt Index: Take 1 — the left hand moving only in the right hand's rests shows two speakers taking turns, and one fracture a bar is the half time made visible.

### Round 2

#### Nerve Current

- Take 1: Round 1 take 1, but the bass's glide from A flat to B is drawn as one pressure line climbing the frame across the Space's last two seconds.
- Take 2: Round 1 take 1, with the currents redrawn a step higher from Hook3, in step with the body.
- Take 3: Round 1 take 1, with the hooks' doubled backbeat drawn as two fractures a bar.
- Picked by Silt Index: Take 1 — the climbing pressure line carries the key change in one gesture, the way the bass does.

#### Silt Index

- Take 1: Round 1 take 1, with a small, restrained amber disc at the top edge that appears in the Coda only, above the risen body.
- Take 2: Round 1 take 1, with the body's rise in the Space paced by the right hand's notes, one step per note.
- Take 3: Round 1 take 1, with a black void opening in the body when the kit leaves for the Coda.
- Picked by the group: Take 2 — the body rises one step per note of the melody in the Space, so the rise is the melody, and it lands at the new height on Hook3.

### Group decision

- Silt Index: Round 2, Take 2
- Nerve Current: Round 2, Take 1

The body rests on the floor through the verses and rises one step per note while the verse melody plays in B in the Space. At the same time the bass's glide climbs the frame as one pressure line. From Hook3 everything sits higher, and the Coda holds it there, with the kit's fractures gone.

### Scene

- **Scene:** up-for-air
- **Label:** UP / FOR AIR
- **Palette:** #081420, #5c6a72, #e0b25a
- **Picture:** A deep blue field with a large mineral-grey body on the bottom edge, slightly right of centre, and two currents above it: a slow teal stroke and a grey line that moves only in the rests. From Hook3 the body sits a fixed step higher, and in the Coda a thin amber rim edges its top. In quiet passages the frame holds the body at its current height with one current. Without color it reads by value: a grey mass, a bright line and a dim line on black.
- **Motion:** Full: the currents trace at score speed, the snare cracks one fracture per bar that heals within a beat, and the body rises one step per note in the Space. Reduced: the body moves only at section boundaries and the currents at half speed. Still: each section holds the frame of its first bar, and the same score position always draws the same frame.

| Source | Visual behavior |
|---|---|
| Iris Current — acoustic piano | A slow teal right-hand current and a grey left-hand current drawn only in the rests; the Space's melody raises the body one step per note. |
| Mica Low — pitched electronic bass | Pressure from below; the glide from A flat to B is one line climbing the frame. |
| Pax Lilt — drum kit | One fracture per half-time snare, two in the hooks; none in the Coda. |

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
