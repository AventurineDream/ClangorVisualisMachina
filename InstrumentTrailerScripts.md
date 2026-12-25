# Instrument Trailer Scripts

**CVM V2 · 21 instruments · 21 ads for X · 32 to 38 seconds each**

Status: approved by Aven, and all 21 ads are finished. Some long headlines appear in parts on screen, and a few picture details differ from the direction below. Where a finished score moved the tempo by a few BPM so that cuts land on beats, the score is right and the figure below is the original plan. One line changed after approval, for accuracy: the cello's lift is a setting, not a drawn curve, so its voice-over now says that Claude Sonnet "set all four".

**To revise:** edit anything in place. Headlines and voice-over are final wording, so what you change is what ships. Picture notes are direction, so a few words are enough. Delete a script to drop it; if you drop or add any, I'll rebalance the models.

## Decided

| Question | Aven's answer | In practice |
|---|---|---|
| Who speaks? | Kokoro is OK. | Haiku 5.5 wrote the read; **Kokoro** speaks it. This is the one sound not made with CVM's tools. |
| When do these go out? | Some before V2 is on `main`, some after. | Every ad comes in **two versions**, identical except for one end-card line: `COMING IN V2` for posts before the merge, `OUT NOW IN V2` for posts after. Until the merge, the README install gives V1, without these instruments. |
| Which fonts? | Either works. | **Big Shoulders Display** for headlines, **Bricolage Grotesque** for captions, in every ad. |
| What shape? | Vertical. | 1080×1920, with all text inside the center 4:5 area in case the feed crops it. |
| Who built the instruments? | Astra 6.3, with moderate direction from Aven. | The same credit on every end card. Carbon, a Gemini model, started the flute but left it far from finished. |

## Lineup

Seven instruments per model, spread so that no family belongs to one model.

| # | Instrument | Title | Played by | Genre | Length |
|---|---|---|---|---|---|
| 1 | [Drum kit](#1-drum-kit-zero-wires) | Zero Wires | Haiku 5.5 | Jungle / breakbeat | 32 s |
| 2 | [Electric bass](#2-electric-bass-the-callus-setting) | The Callus Setting | Sonnet 5.6 | Slap funk | 34 s |
| 3 | [Grand piano](#3-grand-piano-untouched) | Untouched | Opus 5.6 | Solo nocturne | 38 s |
| 4 | [Wavetable synth](#4-wavetable-synth-same-pitch) | Same Pitch | Sonnet 5.6 | Half-time bass music | 32 s |
| 5 | [Perihelion](#5-perihelion-six-verbs) | Six Verbs | Haiku 5.5 | Acid house | 34 s |
| 6 | [Parallax](#6-parallax-directions) | Directions | Opus 5.6 | Berlin-school kosmische | 36 s |
| 7 | [Filigree](#7-filigree-recipe) | Recipe | Sonnet 5.6 | Pulse minimalism | 34 s |
| 8 | [Nightjar saxophones](#8-nightjar-saxophones-growl) | Growl | Haiku 5.5 | Hard bop noir | 36 s |
| 9 | [Blackthorn clarinets](#9-blackthorn-clarinets-the-argument) | The Argument | Opus 5.6 | Klezmer-style freylekhs | 36 s |
| 10 | [Concert flute](#10-concert-flute-light-winds) | Light Winds | Sonnet 5.6 | Impressionist pastoral | 34 s |
| 11 | [Trumpet](#11-trumpet-same-horn-different-lungs) | Same Horn, Different Lungs | Haiku 5.5 | Salsa brass | 36 s |
| 12 | [Trombone](#12-trombone-one-long-arm) | One Long Arm | Opus 5.6 | New Orleans second line | 32 s |
| 13 | [Tuba](#13-tuba-running-out) | Running Out | Sonnet 5.6 | Doom | 38 s |
| 14 | [Violin](#14-violin-telemetry) | Telemetry | Opus 5.6 | Baroque gigue | 32 s |
| 15 | [Viola](#15-viola-nobody-advertises-the-viola) | Nobody Advertises the Viola | Haiku 5.5 | Trip-hop | 34 s |
| 16 | [Cello](#16-cello-dear-cello) | Dear Cello | Sonnet 5.6 | Tango | 38 s |
| 17 | [Double bass](#17-double-bass-two-am) | Two A.M. | Opus 5.6 | Beat-poetry cool jazz | 34 s |
| 18 | [Harp](#18-harp-terms-and-conditions) | Terms and Conditions | Haiku 5.5 | Dream pop | 34 s |
| 19 | [Acoustic guitar](#19-acoustic-guitar-eighteen-bodies) | Eighteen Bodies | Sonnet 5.6 | Bluegrass flatpicking | 32 s |
| 20 | [Electric guitar](#20-electric-guitar-stand-back) | Stand Back | Opus 5.6 | Surf rock | 36 s |
| 21 | [Lantern moth](#21-lantern-moth-we-added-a-moth) | We Added a Moth | Haiku 5.5 | Toy-theater waltz | 36 s |

**Totals:** Haiku 5.5 × 7, Opus 5.6 × 7, Sonnet 5.6 × 7. Running time 12:08.

The list is the overview trailer's 20 instruments plus the grand piano, which joined V2 afterward. The four saxes count as one instrument, as do the two clarinets. Lap steel is one of the electric guitar's bodies.

## The same in every video

- **Who's playing:** a badge reading `PLAYED BY CLAUDE HAIKU 5.5` (or Sonnet 5.6, or Opus 5.6) stays up from the first frame to the last. The voice says the model's name, and the end card repeats it.
- **One model per soundtrack:** the named model writes every note you hear, backing parts included. I'll check which model actually ran before its name goes on screen.
- **Picture:** designed and animated by Opus 5.6 with CVM's Tidal drawing tools, driven by the music.
- **First second:** sound, movement and the headline all start on frame 1. No logo, no fade-in.
- **Captions:** the voice-over is burned in word for word, below the headline, so every ad works on mute. You'll also get an `.srt` file for each.
- **Wording:** agents make the musical choices. No line tells viewers that *they* control these instruments.
- **Checks:** loudness matched across the set, CVM's flash check on every video, and a phone-size readability check.

### End card, last 4 seconds

> **[INSTRUMENT]**
> **PLAYED BY CLAUDE [MODEL]**
> Instrument built by Astra 6.3 with moderate direction from Aven
> **COMING IN V2** *or* **OUT NOW IN V2**
> **ClangorVisualisMachina** · Free and open source
> github.com/AventurineDream/ClangorVisualisMachina
> *Score and backing by Claude [MODEL] · Picture by Claude Opus 5.6 · Voice-over by Claude Haiku 5.5, spoken by Kokoro · Rendered offline from a written score*

**Voice, every time:** "CVM V2. Let 'em jam!" Layout, type and timing never change; only the names, the background color and the release line do.

---

## Scripts

**Headline** is the large on-screen text. **Voice-over** is also the burned-in caption. Every script ends with the shared end card.

### 1. Drum kit: Zero Wires

**Played by Claude Haiku 5.5** · 32 seconds

- **Music:** Jungle / breakbeat, 168 BPM
- **Copy structure:** Lab test: change one thing, listen again
- **Visual style:** Exploded blueprint. White line-work on cyan; every drum hangs apart in mid-air and each hit sends a ring down its own leader line.

| Time | Headline | Voice-over and caption | Picture |
|---|---|---|---|
| 0:00–0:03 | **THIS SNARE HAS 0 WIRES** | This snare has zero wires. | Frame 1 is the snare from below, already being hit, filling the screen. |
| 0:03–0:09 | **0 → 32** | Now it has thirty-two. Same groove. Same hands. | 32 wires draw themselves across the bottom head on the beat; the hits turn from thud to crack. |
| 0:09–0:18 | **WIDTH · SHELL · HEADS · STICKS** | Claude Haiku picks the drum's width, its shell, its heads, and what the stick is made of. | The snare grows, shrinks and changes shell from maple to brass while the break keeps rolling. |
| 0:18–0:28 | **KICK IT. THE SNARE RATTLES.** | Flams, drags, rolls. And when the kick lands, the snare rattles in sympathy. | Kit snaps together. A shock line runs from the kick up into the snare wires; full break to a hard stop. |
| 0:28–0:32 | *End card* | CVM V2. Let 'em jam! | Shared layout |

**The music has to show:** The same bar at 0 and 32 wires; one shell change; a flam, a drag and a roll; an exposed kick with snare sympathy up.

**Keeping it honest:** Sizes and materials are sound-design controls. They aren't measured from real drums.

### 2. Electric bass: The Callus Setting

**Played by Claude Sonnet 5.6** · 34 seconds

- **Music:** Slap funk, 104 BPM
- **Copy structure:** Deadpan Q&A
- **Visual style:** Chrome and hot pink on black, macro close-up. A giant fingertip and one string; type slams in on the slaps.

| Time | Headline | Voice-over and caption | Picture |
|---|---|---|---|
| 0:00–0:03 | **THIS BASS HAS A CALLUS SETTING** | This bass has a callus setting. | Extreme close-up: fingertip pulls a string and lets go on frame 1. A slider reads CALLUS. |
| 0:03–0:08 | **WHY?** | Why? Because soft fingers and hard fingers don't sound the same. | Split screen: same note, soft pad left, hard pad right. |
| 0:08–0:17 | **CALLUS · NAIL · ANGLE** | Claude Sonnet sets the callus, the nail, and the angle of every pluck. | The fingertip rotates and hardens as the values change under a running groove. |
| 0:17–0:30 | **SLAP · POP · GHOST · MUTE** | Slap. Pop. Ghost. Mute. Seven basses to choose from, down to a low B. | One word per hit, then the camera drops down the neck to a rumbling low B. |
| 0:30–0:34 | *End card* | CVM V2. Let 'em jam! | Shared layout |

**The music has to show:** Same note at callus 0.1 and 0.9; exposed slap, pop, ghost and mute; a real low B from the five-string build.

**Keeping it honest:** Runs from its own tool in the repo; it isn't in the main Studio instrument list yet. Finger controls are musical stand-ins, not a skin model.

### 3. Grand piano: Untouched

**Played by Claude Opus 5.6** · 38 seconds

- **Music:** Solo nocturne, free time
- **Copy structure:** One long sentence
- **Visual style:** Near-black concert hall. 88 thin vertical light beams are the strings; the struck ones move most and the rest shiver faintly.

| Time | Headline | Voice-over and caption | Picture |
|---|---|---|---|
| 0:00–0:04 | **ONE KEY WAS PLAYED** | One key was played. | Black screen, one huge low string already swinging, hammer falling away. |
| 0:04–0:12 | **THE OTHERS ARE ANSWERING** | The others are answering, because the pedal is down and every string in this piano is listening, | The remaining beams begin to tremble outward from the struck one. |
| 0:12–0:23 | **NO RECORDINGS INSIDE** | and there are no recordings in here, only hammers, strings and a soundboard worked out in math, | Fly through the action: hammer felt, string trio, soundboard rippling. The nocturne opens out. |
| 0:23–0:34 | **HALF-PEDAL** | so when Claude Opus lifts its foot halfway, the chord doesn't stop. It thins. | Dampers hover a hair above the beams; the light thins but doesn't go out. |
| 0:34–0:38 | *End card* | CVM V2. Let 'em jam! | Shared layout |

**The music has to show:** A single exposed note with the pedal down, long enough to hear the other strings; a held chord with a slow half-pedal.

**Keeping it honest:** Synthesized model, 88 keys. Renders slower than real time.

### 4. Wavetable synth: Same Pitch

**Played by Claude Sonnet 5.6** · 32 seconds

- **Music:** Half-time bass music, 140 BPM
- **Copy structure:** Transformation list
- **Visual style:** Acid-colored tunnel. One shape at the center melts from form to form and never leaves the middle of the frame.

| Time | Headline | Voice-over and caption | Picture |
|---|---|---|---|
| 0:00–0:06 | **BUZZ → VOWEL** | It's a buzz. Now it's a vowel. | A saw-toothed ring rushes the camera at frame 1, then rounds into an open mouth. |
| 0:06–0:13 | **BOW → PLATE** | Now it's a bowed string. Now it's a metal plate. | The mouth stretches into a string, then hammers flat into a ringing sheet. |
| 0:13–0:18 | **FROZEN** | Now it's frozen. | Everything stops mid-splash except a slow shimmer. |
| 0:18–0:28 | **SAME PITCH. WHOLE TIME.** | Same pitch the whole time. Then Claude Sonnet drops the beat under it. | A flat pitch line is revealed behind all of it. Drop: the tunnel opens to full speed. |
| 0:28–0:32 | *End card* | CVM V2. Let 'em jam! | Shared layout |

**The music has to show:** Vowel filter, bow exciter, string-to-plate morph and spectral freeze, all on one MIDI pitch, before anything else enters.

**Keeping it honest:** The docs still call this synth experimental.

### 5. Perihelion: Six Verbs

**Played by Claude Haiku 5.5** · 34 seconds

- **Music:** Acid house, 126 BPM
- **Copy structure:** Roll call
- **Visual style:** A red-hot sun on black, solar-flare inks. Each word is a physical event on the sun's surface.

| Time | Headline | Voice-over and caption | Picture |
|---|---|---|---|
| 0:00–0:12 | **OPEN. HEAT. TIDE. TEAR. SPARK. SWAY.** | Open. Heat. Tide. Tear. Spark. Sway. | One word every two seconds, full width, starting on frame 1. The sun flares, reddens, swells, rips, spits, drifts. |
| 0:12–0:21 | **6 GESTURES. 1 ACID LINE.** | Six gestures. One acid line. Claude Haiku turns them while the notes are still ringing. | Six arcs orbit the sun and move with the written curves. |
| 0:21–0:30 | **THAT RIP? THAT'S TEAR.** | That rip you heard? That's tear. It was written that way. | The surface splits again, slower and closer, on the sync sweep. |
| 0:30–0:34 | *End card* | CVM V2. Let 'em jam! | Shared layout |

**The music has to show:** Each gesture alone on the same riff, in the order named; then all six moving over the full groove.

**Keeping it honest:** A subtractive synth with six starting sounds. The controls are written curves, not knobs on a screen.

### 6. Parallax: Directions

**Played by Claude Opus 5.6** · 36 seconds

- **Music:** Berlin-school kosmische, 112 BPM
- **Copy structure:** Turn-by-turn directions
- **Visual style:** A square map in four climates (ice, wire, ember, pipe) with one bright dot crossing it. Calm, wide, no clutter.

| Time | Headline | Voice-over and caption | Picture |
|---|---|---|---|
| 0:00–0:04 | **THIS CHORD IS PLAYED ONCE** | This chord is played once. | All four quadrants light at the strike; the dot drops in the middle. |
| 0:04–0:12 | **↖ ICE** | Head up to ice. High octaves, thin air. | The dot slides top left; crystals spread from its path. |
| 0:12–0:20 | **↗ WIRE   ↘ PIPE** | Cross over to wire, where it buzzes. Then down to pipe, and it goes hollow. | Across the top into bright filaments, then down into hollow tubes. |
| 0:20–0:32 | **↙ EMBER. STILL ONE CHORD.** | Arrive at ember. Claude Opus steered the whole way, and the backing moved. That chord was never struck again. | The dot settles in the glow and its whole route draws itself behind it. |
| 0:32–0:36 | *End card* | CVM V2. Let 'em jam! | Shared layout |

**The music has to show:** One held chord on screen and in the ear throughout. The backing can move; the Parallax chord can't be restruck.

**Keeping it honest:** The corners are the built-in ember, pipe, ice and wire tones. Agents can swap in their own.

### 7. Filigree: Recipe

**Played by Claude Sonnet 5.6** · 34 seconds

- **Music:** Pulse minimalism, 132 BPM
- **Copy structure:** Recipe card
- **Visual style:** Cut-paper lace on deep green. Each petal is one partial: its length is its level, and it wilts at its own decay rate.

| Time | Headline | Voice-over and caption | Picture |
|---|---|---|---|
| 0:00–0:03 | **INGREDIENTS: SINE WAVES** | Ingredients. Sine waves. | One petal snaps open per note from frame 1, fast. |
| 0:03–0:12 | **UP TO 32** | Take up to thirty-two. Tune each one. Give it a volume. Decide how fast it dies. | Petals add up to a full lace ring; a small counter climbs to 32. |
| 0:12–0:20 | **TUNED EVENLY: BLEND.  UNEVENLY: BELL.** | Tuned evenly, they blend. Tuned a little wrong, they make a bell. | Even spacing glows as one disc; then the spacing skews and it rings. |
| 0:20–0:30 | **SERVES: ONE ENSEMBLE** | Claude Sonnet folds in pad, bell and bass. Serve immediately. | Three lace wheels interlock and turn at different speeds. |
| 0:30–0:34 | *End card* | CVM V2. Let 'em jam! | Shared layout |

**The music has to show:** A pad and a bell made only by changing the partial list; pad, bell and bass presets together.

**Keeping it honest:** Additive synth, 32 partials maximum.

### 8. Nightjar saxophones: Growl

**Played by Claude Haiku 5.5** · 36 seconds

- **Music:** Hard bop noir, 184 BPM
- **Copy structure:** Detective voice-over
- **Visual style:** Black and white through venetian blinds with one red: the reed. Rain, smoke, brass highlights.

| Time | Headline | Voice-over and caption | Picture |
|---|---|---|---|
| 0:00–0:03 | **IT GROWLS.** | It came in low, and it growled. | A bell of a bass sax fills the frame, red reed buzzing. |
| 0:03–0:12 | **BASS · BARITONE · TENOR · ALTO** | Four saxophones. One of them was lying. All of them were Claude Haiku. | A police line-up: four silhouettes, each steps forward on its own phrase. |
| 0:12–0:22 | **BREATH · TONGUE · BEND** | It set the breath. It set the tongue. It bent the note two semitones and didn't apologize. | The blinds bend with the pitch. |
| 0:22–0:32 | **THE AIR IS WRITTEN DOWN** | Nobody in this town blows into anything. The air is written down, too. | The breath curve crawls across the wall like a shadow; section shout and out. |
| 0:32–0:36 | *End card* | CVM V2. Let 'em jam! | Shared layout |

**The music has to show:** Growl exposed in bar 1; all four sizes solo, then as a section; one clear two-semitone bend.

**Keeping it honest:** Full bore feedback isn't simulated, so no claim that it is.

### 9. Blackthorn clarinets: The Argument

**Played by Claude Opus 5.6** · 36 seconds

- **Music:** Klezmer-style freylekhs, 138 BPM
- **Copy structure:** An argument between two characters
- **Visual style:** Woodcut on cream paper. A small sharp bird (soprano) and a large slow one (bass), black ink with one blue.

| Time | Headline | Voice-over and caption | Picture |
|---|---|---|---|
| 0:00–0:03 | **TWO CLARINETS. ONE ARGUMENT.** | Two clarinets. One argument. | Both birds mid-squabble, beaks open, already playing. |
| 0:03–0:11 | **“ACTUALLY—”** | The high one says, actually. | The small bird leans in; a rising run with a bend at the top. |
| 0:11–0:19 | **“NO.”** | The low one says, no. | One low note. The big bird doesn't even turn its head. |
| 0:19–0:32 | **BREATH · TONGUE · BEND** | Every sob, bend and bitten note is Claude Opus, disagreeing with itself. | The tune speeds up until the two lines lock in unison, against their will. |
| 0:32–0:36 | *End card* | CVM V2. Let 'em jam! | Shared layout |

**The music has to show:** Exposed soprano call and bass answer; bends up to two semitones; a hard tongued attack next to a soft one.

**Keeping it honest:** Soprano and bass only; there's no alto or E-flat model. The reed is approximated and can't squeak by accident.

### 10. Concert flute: Light Winds

**Played by Claude Sonnet 5.6** · 34 seconds

- **Music:** Impressionist pastoral, 72 BPM
- **Copy structure:** Weather forecast
- **Visual style:** Pale watercolor weather map. Isobars are the air stream; they tighten into rings when the pitch arrives.

| Time | Headline | Voice-over and caption | Picture |
|---|---|---|---|
| 0:00–0:04 | **THIS ISN'T A NOTE YET** | Right now, that's only wind. | Loose lines tear across the full frame at speed, with audible air. |
| 0:04–0:12 | **PRESSURE RISING** | Pressure's building. Expect a note shortly. There it is. | The lines curl, wobble, then lock into one ring as the tone speaks. |
| 0:12–0:21 | **CLEARING, WITH OCTAVES** | Clearing in the upper register, with octaves through the afternoon. | Sun breaks; the ring doubles and lifts for each octave. |
| 0:21–0:30 | **ONE JET. ONE EDGE. ONE TUBE.** | Claude Sonnet controls the jet of air. The model of the flute does the rest. Then it fades back to air. | The map becomes a cutaway: air crossing an edge into a tube. |
| 0:30–0:34 | *End card* | CVM V2. Let 'em jam! | Shared layout |

**The music has to show:** One take from breath noise into pitch with no edit; a slurred octave; a fade back to air.

**Keeping it honest:** Pitch follows the written score; the breath-to-tone moment has to come from the model in one take, not from an edit. Carbon, a Gemini model, started this flute; Astra 6.3 built the finished one.

### 11. Trumpet: Same Horn, Different Lungs

**Played by Claude Haiku 5.5** · 36 seconds

- **Music:** Salsa brass, 192 BPM
- **Copy structure:** Player introductions
- **Visual style:** Sunburst trading cards in loud primaries, halftone dots, big jersey type. A lung gauge on every card.

| Time | Headline | Voice-over and caption | Picture |
|---|---|---|---|
| 0:00–0:03 | **SAME HORN. SAME NOTES.** | Same horn. Same notes. | Trumpet bell punches straight at the lens on a stab. |
| 0:03–0:13 | **CHOIRBOY  /  DEEP DIVER** | First up, Choirboy. Clean air, quick breaths. Then Deep Diver, with lungs like a cathedral. | Two cards flip in with their lung volumes: 4.6 L and 8.6 L. |
| 0:13–0:21 | **LAST SET** | And Last Set, who has clearly been here all night. | A creased card, 2.1 L. The same line sags and runs short. |
| 0:21–0:32 | **8 PLAYERS. 1 TRUMPET.** | Eight fictional players come with the horn. Claude Haiku decides who breathes. | All eight cards fan out; full salsa section hits. |
| 0:32–0:36 | *End card* | CVM V2. Let 'em jam! | Shared layout |

**The music has to show:** The identical written line rendered three times, changing only the player body.

**Keeping it honest:** Says on screen that the players are fictional.

### 12. Trombone: One Long Arm

**Played by Claude Opus 5.6** · 32 seconds

- **Music:** New Orleans second line, 96 BPM
- **Copy structure:** Rhyming couplets
- **Visual style:** Parade poster in purple, green and gold. The slide runs the full height of the phone and drags the scenery with it.

| Time | Headline | Voice-over and caption | Picture |
|---|---|---|---|
| 0:00–0:03 | **NO BUTTONS. NO KEYS.** | It hasn't got buttons, or keys. | The slide shoots from bottom to top on a huge smear. |
| 0:03–0:10 | **JUST THIS →** | It's got one long slide, and it goes where it please. | The slide drags a street of balconies up and down with the pitch. |
| 0:10–0:20 | **EVERY PITCH IN BETWEEN** | Between any two notes there are plenty to spare, and Claude Opus just smeared through them all like they weren't there. | A ruler of notes appears; the slide passes straight through every mark. |
| 0:20–0:28 | **EARLY BUILD. ALREADY RUDE.** | Early days for this trombone, rough round the bell, but it's out in the street and doing well. | Umbrellas, confetti, tuba and drums join; last smear down and off. |
| 0:28–0:32 | *End card* | CVM V2. Let 'em jam! | Shared layout |

**The music has to show:** Long exposed glissandos; slides between chord tones over a street beat.

**Keeping it honest:** The docs call the trombone profile preliminary, and the script says so out loud.

### 13. Tuba: Running Out

**Played by Claude Sonnet 5.6** · 38 seconds

- **Music:** Doom, 52 BPM
- **Copy structure:** Countdown
- **Visual style:** Amber on black, one enormous gauge. No scenery at all until the breath.

| Time | Headline | Voice-over and caption | Picture |
|---|---|---|---|
| 0:00–0:03 | **THIS TUBA IS RUNNING OUT OF AIR** | This tuba is running out of air. | Colossal low note on frame 1; an amber tank fills the screen and is already dropping. |
| 0:03–0:10 | **ONE BREATH. ONE NOTE.** | One breath. One note. Claude Sonnet held it too long on purpose. | Liters tick down, read from CVM's own air forecast. |
| 0:10–0:19 | **[LIVE COUNT] L LEFT** | *(silence)* | The note strains and sags. Only the number and the falling line. |
| 0:19–0:24 | **EMPTY** | Empty. | Cut to black silence on the exact moment the forecast says zero. |
| 0:24–0:34 | **IT HAS TO BREATHE** | The player has lungs. To keep going, it has to stop and breathe. | A huge inhale; the tank floods amber and the riff returns with drums. |
| 0:34–0:38 | *End card* | CVM V2. Let 'em jam! | Shared layout |

**The music has to show:** One real held note that the model lets die, timed to the forecast. In my test a loud held tuba note emptied at about 17 seconds.

**Keeping it honest:** The docs call the tuba profile preliminary. All countdown numbers come from the actual performance.

### 14. Violin: Telemetry

**Played by Claude Opus 5.6** · 32 seconds

- **Music:** Baroque gigue, 126 BPM
- **Copy structure:** Instrument readout
- **Visual style:** Mission-control green on black; the bow is a vector arrow with live numbers, over a baroque engraving.

| Time | Headline | Voice-over and caption | Picture |
|---|---|---|---|
| 0:00–0:03 | **BOW SPEED: [n] m/s** | Bow speed, in meters per second. | A bow stroke rips across the full width; the number jumps with it. |
| 0:03–0:11 | **BOW FORCE: [n] N** | Bow force, in newtons. Direction down. Now up. | The arrow flips on every stroke; force bar pulses. |
| 0:11–0:19 | **MERCY: NONE** | Claude Opus writes the arm, not only the notes. | The curves behind the solo draw in real time as it speeds up. |
| 0:19–0:28 | **1 → 16** | Then sixteen violins, each a little early, a little late, and a little out of tune. On purpose. | One arrow becomes sixteen, slightly scattered, all on the same tune. |
| 0:28–0:32 | *End card* | CVM V2. Let 'em jam! | Shared layout |

**The music has to show:** Exposed solo with written speed and force curves; the same phrase as one player and as sixteen.

**Keeping it honest:** [n] is filled from the finished score, never invented. Runs from the strings tool, not the main Studio list.

### 15. Viola: Nobody Advertises the Viola

**Played by Claude Haiku 5.5** · 34 seconds

- **Music:** Trip-hop, 84 BPM
- **Copy structure:** Underdog comedy
- **Visual style:** Late-night public-access TV: velvet curtain, soft tracking lines, one spotlight that is slightly off target.

| Time | Headline | Voice-over and caption | Picture |
|---|---|---|---|
| 0:00–0:03 | **NOBODY MAKES ADS FOR THE VIOLA** | Nobody makes an ad for the viola. | Curtain rips open on a dark, dusty viola hook over a heavy beat. |
| 0:03–0:13 | **FAR: WHISPER.  NEAR: RASP.** | So here's one. Bow by the fingerboard, it whispers. Bow by the bridge, it rasps. | The bow slides along one string; the spotlight chases it. |
| 0:13–0:22 | **EVEN THE ROSIN** | Claude Haiku can change the rosin. The rosin! On a viola! | A tiny jar of rosin gets a hero shot and a spotlight of its own. |
| 0:22–0:30 | **YOU'RE STILL WATCHING** | And you're still watching. | Slow push-in on the viola. It has earned this. |
| 0:30–0:34 | *End card* | CVM V2. Let 'em jam! | Shared layout |

**The music has to show:** One note as the bow moves from fingerboard to bridge; the same hook at two rosin settings.

**Keeping it honest:** Runs from the strings tool. If rosin turns out too subtle to hear, that beat gets replaced.

### 16. Cello: Dear Cello

**Played by Claude Sonnet 5.6** · 38 seconds

- **Music:** Tango, 116 BPM
- **Copy structure:** A letter
- **Visual style:** Ink on paper. The handwriting is drawn by the bow itself: fast bow, thin line; heavy bow, wet line. One red thread.

| Time | Headline | Voice-over and caption | Picture |
|---|---|---|---|
| 0:00–0:03 | **DEAR CELLO,** | Dear cello. About that note. | A slashed tango accent throws ink across the page on frame 1. |
| 0:03–0:13 | **ONE NOTE, FOUR CONTROLS** | You started slowly. You leaned in at the middle. You shook a little, and then you didn't. | The line swells, thickens, trembles, smooths, following one long note. |
| 0:13–0:23 | **SPEED · WEIGHT · VIBRATO · LIFT** | Speed, weight, vibrato, lift. Claude Sonnet set all four inside a single note. | Three colored curves and a lift mark rise off the handwriting and hover. |
| 0:23–0:34 | **P.S.** | Postscript. I saw you with the whole section. | The page fills with parallel lines; full section tango, signature on the last chop. |
| 0:34–0:38 | *End card* | CVM V2. Let 'em jam! | Shared layout |

**The music has to show:** One exposed note with all four curves working; the solo line, then the same line from a section.

**Keeping it honest:** Up to 16 players per part. Runs from the strings tool.

### 17. Double bass: Two A.M.

**Played by Claude Opus 5.6** · 34 seconds

- **Music:** Beat-poetry cool jazz, 132 BPM
- **Copy structure:** Beat poem
- **Visual style:** Paper-cut city at night in blue and one yellow window. The walking line is someone climbing stairs, one step a note.

| Time | Headline | Voice-over and caption | Picture |
|---|---|---|---|
| 0:00–0:03 | **LOW.** | Low. | One giant pluck shakes the whole skyline. |
| 0:03–0:13 | **ONE WALKS** | Lower than that. One bass walks. Fingers, wood, a stairwell at two in the morning. | The figure takes a stair on every note. |
| 0:13–0:22 | **ONE BOWS** | One bass bows. Long, like a light left on. | The yellow window glows and holds under the footsteps. |
| 0:22–0:30 | **TWO BASSES. ONE CLAUDE OPUS.** | Two basses. One Claude Opus. Nobody's counting. Somebody's counting. | Both lines cross on the roof; brushes and finger snaps; lights out. |
| 0:30–0:34 | *End card* | CVM V2. Let 'em jam! | Shared layout |

**The music has to show:** Plucked and bowed basses exposed separately, then together as independent parts.

**Keeping it honest:** Runs from the strings tool.

### 18. Harp: Terms and Conditions

**Played by Claude Haiku 5.5** · 34 seconds

- **Music:** Dream pop, 90 BPM
- **Copy structure:** Honest fine print
- **Visual style:** Orchid and mint laser beams for strings, soft fog. Fine print scrolls through it like a pharmaceutical ad.

| Time | Headline | Voice-over and caption | Picture |
|---|---|---|---|
| 0:00–0:03 | **THIS HARP HAS NO PEDALS** | This harp has no pedals. | A glissando rakes the beams across the whole screen. |
| 0:03–0:11 | **ALSO NOT INCLUDED** | It doesn't check fingering. It can't bend a note. It cannot be bowed. Please stop asking. | Fine print floats up between the beams, crossed out one by one. |
| 0:11–0:21 | **INCLUDED: 80 PITCHES** | What it does have is eighty pitches that ring together until something stops them. | Beams light one after another and stay lit. |
| 0:21–0:30 | **NOTHING STOPPED THEM** | Claude Haiku stopped none of them. Side effects may include floating. | All the beams sway; the fine print drifts off like petals. |
| 0:30–0:34 | *End card* | CVM V2. Let 'em jam! | Shared layout |

**The music has to show:** A wide glissando; a long stack of notes left ringing; one muted note for contrast.

**Keeping it honest:** Every limit named here comes from the docs. Range is C1 to G7, chromatic.

### 19. Acoustic guitar: Eighteen Bodies

**Played by Claude Sonnet 5.6** · 32 seconds

- **Music:** Bluegrass flatpicking, 144 BPM
- **Copy structure:** Auctioneer
- **Visual style:** Letterpress county-fair poster, wood type, red and kraft paper. Guitar silhouettes swap on every bar.

| Time | Headline | Voice-over and caption | Picture |
|---|---|---|---|
| 0:00–0:03 | **18 GUITARS. 1 RIFF.** | Eighteen guitars, one riff, here we go! | Riff at full speed; silhouettes flick past like a flip-book. |
| 0:03–0:14 | **PARLOR! JUMBO! DREADNOUGHT!** | Parlor, concert, jumbo, do I hear a dreadnought? Dreadnought! Classical, flamenco, archtop at the back! | Each name stamps as its body plays the riff; the outline changes shape, not only label. |
| 0:14–0:23 | **WOOD · BRACING · STRINGS** | Cedar top? Scalloped bracing? Nylon strings? Claude Sonnet rebuilds one of them, to order. | A guitar opens like a pop-up book: top, braces, strings. |
| 0:23–0:28 | **SOLD.** | Sold! | Gavel on the last chord; dust jumps off the poster. |
| 0:28–0:32 | *End card* | CVM V2. Let 'em jam! | Shared layout |

**The music has to show:** The same riff on every body named, cut on the bar line, then one custom rebuild.

**Keeping it honest:** Body sizes are estimates, not copies of any maker's guitar. Runs from the strings tool.

### 20. Electric guitar: Stand Back

**Played by Claude Opus 5.6** · 36 seconds

- **Music:** Surf rock, 168 BPM
- **Copy structure:** Assembly instructions
- **Visual style:** Hot-rod garage in turquoise and tangerine. Parts swing in on chains and bolt together; the wave arrives at the end.

| Time | Headline | Voice-over and caption | Picture |
|---|---|---|---|
| 0:00–0:03 | **STEP 1: PICK A BODY** | Step one. Pick a body. | Tremolo-picked slide down the neck; a guitar body drops in and bolts on. |
| 0:03–0:11 | **STEP 2: PICK A PICKUP** | Solid, hollow, or lap steel. Step two. Pick a pickup. There are eleven. | Bodies swap, then a wall of eleven pickups spins like a slot machine. |
| 0:11–0:20 | **STEP 3: SLIDE IT** | Step three. Move the pickup from about forty millimeters to a hundred and forty-five. Hear it get rounder? | The pickup slides along the strings with its distance in millimeters. |
| 0:20–0:32 | **STEP 4: STAND BACK** | Step four. Hand it to Claude Opus, and stand back. | Garage door opens on a wall of water; full surf band. |
| 0:32–0:36 | *End card* | CVM V2. Let 'em jam! | Shared layout |

**The music has to show:** Three body types on one lick; one lick with the pickup moved from about 40 mm to 145 mm; a lap-steel bend.

**Keeping it honest:** Nine bodies. No maker names on screen: the presets borrow famous ones, and an ad shouldn't. Runs from the strings tool.

### 21. Lantern moth: We Added a Moth

**Played by Claude Haiku 5.5** · 36 seconds

- **Music:** Toy-theater waltz, 100 BPM
- **Copy structure:** Deadpan museum guide
- **Visual style:** Miniature paper theater at night: porch lamp, cut-out garden, one very serious moth.

| Time | Headline | Voice-over and caption | Picture |
|---|---|---|---|
| 0:00–0:03 | **WE ADDED A MOTH** | We added a moth. | The moth flaps straight into the lens on frame 1, wings filling the screen. |
| 0:03–0:12 | **WINGSPAN 86 mm · WEIGHT 1.6 g · SPECIES: NONE** | It doesn't exist. Its wingspan is eighty-six millimeters anyway. | A museum label pins itself beside it. The moth ignores the label. |
| 0:12–0:21 | **WINGBEAT, UP THREE OCTAVES** | That hum is its wingbeat, raised three octaves. And this is its song. | The hum circles the lamp left to right; then the waltz starts. |
| 0:21–0:32 | **IT FLIES PAST YOU** | Claude Haiku wrote the tune and the flight path. When it passes, the pitch drops. Then it lands in three taps. | A close pass, a dip in pitch, three tiny taps on the porch rail. Lamp off. |
| 0:32–0:36 | *End card* | CVM V2. Let 'em jam! | Shared layout |

**The music has to show:** The raised wingbeat alone; the sung line; an audible Doppler pass; the three landing taps.

**Keeping it honest:** An invented insect with design-choice physics, and the script says it doesn't exist.

---

## Notes for the whole set

- **What I checked:** I compared the claims with the V2 docs and code, and test-rendered sound from every instrument family here. The specific effects each script promises still have to be heard in its finished score. If one isn't clearly audible, I'll change the line and tell you, not fake the sound.
- **Nine instruments live in standalone tools** in the repo, outside the main Studio list: electric bass, violin, viola, cello, double bass, harp, both guitars and the moth.
- **These aren't the play-along instruments.** Viewers can jam in CVM with its play-along set, but not live on these, so no ad suggests it.
- **I can't listen the way you can.** I'll measure levels, timing and pitch, but please play each video once before posting.
- **Haiku's part:** Haiku 5.5 reviewed my draft and rewrote the lines it would say differently. It corrected the piano's pedal direction and toned down two lines that claimed too much. I then edited three of its lines for clarity: the bass's third, Perihelion's last and the trombone's last. It also asked for the tuba's silence to stay silent.
