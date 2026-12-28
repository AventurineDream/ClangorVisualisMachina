<!-- Owner: Aven. Maintained by: Malachite. Spec version 1, 2026-11-21. Changing a rule here means changing
the templates, the validator (src/clangor_visualis_machina/registry.py, notation.py), the school prompt and the worked test
in the same change. -->

# Bands, visual groups and albums — format and process spec

Version 1, written 2026-11-21 for the third round of albums (the A-03s). It turns the album process from
the project's planning notes (the 2026-11-18 school review and Aven's answers) into rules and four
document formats that agents and people can follow without help, and that the validator can check.

**Quick reference.** A band doc lives in `bands/`, a visual group doc in `visual-groups/`, an album in
`albums/<band>/<album>/` as `album.md` plus one track doc per track under `tracks/`. Copy the matching file
in [`templates/`](../../templates/). Check your work with:

```bash
uv run python -m clangor_visualis_machina.registry
```

To make a band, visual group or album in another agent harness, use the one-shot
[school prompt](../../prompts/school.md). A **school** is a group of agents working together; an album's
school is its band, its visual group and its mastering engineer. The prompt carries these rules and templates with it.

The words MUST, MUST NOT, SHOULD and MAY are used as in RFC 2119. "Characters" means Unicode characters,
spaces included.


## Spec v2

New records declare `spec = 2` in `[album]`. Existing cards without a version
retain spec v1. The musical commission uses `direction` and `reviews`. Use
`visual_direction` and optional `visual_reviews` for the visual group. Each
direction and review is limited to 220 characters. Reviews refer to previous
work. An empty direction leaves creative decisions to the commissioned group.

Use the public `[provenance]` table to record `interaction` as `one-shot`,
`guided-choices`, or `custom-steered`. Always include `guided_revisions` (a list
of selected polish choices), `custom_steering` (a boolean), and `steering_summary`
(a plain-language description of at most 220 characters for custom steering,
empty otherwise). Keep the existing Markdown provenance section for attribution.

Each scene states six `role=#rrggbb` palette entries named `background`,
`midground`, `primary`, `secondary`, `accent`, and `highlight`. A seventh
`reactive` role is optional. State three or more distinct depth layers in
`Layers` and at least four distinct moving groups in `Groups` with one group
per musician. Write each group as `Musician / group name`. Specify the primary
`Axis` as horizontal, vertical, diagonal, radial, orbital, or depth. Albums
with multiple tracks use at least two axes.

A band may include `## Musical DNA` after `## Sound` with its pocket, voicings,
phrase habits, and characteristic meters. In the album self-review, check
that track introductions differ within the first four bars and that meter
or subdivision and harmonic movement vary across the record.

## 1. Process rules

These rules are the album process. The validator checks what can be checked (§10); the rest is an honor
system, and every doc records enough of the process that a reader can see whether it was followed.

### 1.1 Bands

- A band MUST have at least two musicians, and at least one musician MUST also be a composer. There is no
  upper limit on members.
- A person making an album MAY use an existing band or make a new one, from scratch or by recycling members
  of other bands (`from` in the member's card entry, §5).
- Bands are model-agnostic. A band doc names no models; every track lists the model that played or made
  each member's part (§8, `credits`).
- Albums are instrumental for now (Aven, 2026-11-18): no lyrics, vocals or voicebanks. A band MUST NOT list
  a voice as an instrument until that changes.
- Sounds that are not people, such as rain or room air, are production layers, not members.
- A band MUST offer three to five play-along instruments: voices a listener can improvise with over its
  albums, chosen to fit the band's register and harmony without doubling a member (§5.1).

### 1.2 Visual groups

- A visual group has one to three members. It makes the album's visuals once the music is finished.
- A band MAY have a house visual group. Any defined visual group MAY take any band's album.
- "Visual group" is the same thing the planning notes call a visual team.
- A visual group's scenes answer a listener's play-along notes in the group's own look (§6). The answer
  is shapes, not light: the player caps the light it adds.

### 1.3 Member definitions

- Every member of a band or visual group MUST have a name, a one-paragraph persona, an instrument (for a
  visual member: a tool or medium) and personal genre influences.
- A persona is one paragraph of 60–140 words in the present tense. It says how the member plays or makes
  images, how they listen, and what they protect in the music. It MUST NOT be based on a real person.
- Influences are two to five genres, scenes or traditions. They MUST NOT name real artists.
- The band or visual group description MUST be written after the member personas, and is shaped by them.
  The docs put members first for that reason.

### 1.4 Commissioning: what the human gives

- The person commissioning an album picks a band, picks a visual group (the album's visual theme), and
  writes an album direction of at most 220 characters.
- If the band has previous albums, they MAY add one review of at most 220 characters per previous album.
- Nothing else from the human enters the album, except an answer the school asks for (§1.10) or later
  steering; both are recorded in `[provenance]`. With no direction, the band chooses its own and says so in
  the album's concept.
- A person MAY write a band or visual group doc themselves, or give the school prompt a seed of at most 220
  characters for each. The school then writes the members.

### 1.5 Composition

- A track MAY be composed by one member, by several together, or by members taking turns.
- Composition covers the form, the harmonic movement, the core rhythms, the head melody or melodies, and
  lyrics if any (none for now). Nothing else: no full arrangements, written voicings, fills or solos. That
  room belongs to the performers.
- Each composer does two or three passes on each track they compose, refining each time. Each pass is
  logged: what was written or changed, and why.

### 1.6 Recording: the 3×2 loop

- Once a track is composed, the band sets the recording order (`round1_order`, §7).
- **Round 1.** The first member records three takes. The next member picks the best of them, then records
  three takes of their own; the member after that picks among those, and so on. A member who plays two
  parts records three takes of each, one part after the other.
- **Round 2 (refinement).** The loop runs again over the finished round 1, by default in the reverse
  order. A band that wants another order records it as `round2_order`.
- A pick is made by a different member than the one who recorded the takes, normally the next one in the
  order. The last takes of round 2 are picked by the band.
- **Band decision.** After both rounds, the members decide together on the final combination: one take per
  part, from either round, with reasons.
- A take is one complete performance of the member's part over the whole track. When no audio is rendered,
  a take is written as performance directions: feel, dynamics, articulation, register, how the open space is
  used, and any deliberate departure from the composition. The three takes MUST differ in a way a listener
  would hear.
- An album MAY be recorded by track (each track through both rounds before the next) or by album (every
  track's round 1 before any round 2). The album card says which.

### 1.7 Mastery

- After the band decision, one member does the mastery pass: the balance of levels, tone, space and
  dynamics, and the loudness of the finished track. The `mastered_by` member MUST be a band member or the
  band's house engineer (§5, `house_engineer`).
- House reference for rendered audio: −16 LUFS integrated, true peak at most −1.2 dBTP, loudness range
  about 12 LU. Digital checks do not replace listening; the creator's listening review is the acceptance
  step.

### 1.8 Visuals: the same 3×2 loop

- Offer each artist a visual start, a joint sketch with a musician or a private first
  listen to the finished master. An early study may shape composition. Revisit the
  finished master in every route. Disclose earlier exposure. Artists may choose a title-free first
  listen, work alone, invite willing collaborators, revise or decline. Respect the commission.
  A two-passage rehearsal is optional. See the [visual invitation](../../prompts/school.md#25-visuals).
- Keep the full roster in both album orders. On each track, skip nonparticipants in both
  orders. Each participating artist makes three distinct takes per round. Round 2 reverses
  the order. With collaborators the next participating artist picks, skipping the maker,
  and the group makes the last pick. A solo artist signs both picks with their own name.
  Record one kept take per participant under `### Group decision`, even for a solo.
- Native playback targets 24 fps. The visual group chooses the pace and may use rapid motion,
  rhythmic changes in color and beat-synced light pulses. Check the displayed frames for flash
  violations and revise any failures. Reduced mode MUST soften motion and light responses.
- Every scene MUST read in full, reduced and still motion, and without color. A quiet passage keeps a
  composed picture; nothing is faked when there is no signal. Pictures are deterministic: the same moment
  always draws the same frame.
- Each scene has three palette colors: background, body and highlight.

### 1.9 Names, cover and credits

- Track and album titles are chosen after the music exists: a track is named after its band decision, the
  album after its last track.
- The album has three written cover options (A, B, C) and one chosen option with a reason. Making the image
  is optional; covers have no text, logos or real people.
- Every track credits each member who worked on it, with the model that did the work: composers
  (`composition`), musicians (their part), the mastering member (`mastering`) and every participating visual member
  (`visuals`). Model IDs are written `provider/model`, for example `anthropic/claude-opus-5-5`.
- Music and images are original. Do not quote existing melodies, use samples of recordings, or depict real
  people.

### 1.10 The school's say

The project treats its members as having interests ([regard for agents](../model-regard.md)). What they
say here is taken as a genuine expression of preference, not pure role-play.

- Every member MAY state a preference about how their contribution is used, decline or ask to revise a
  direction that feels mismatched, and comment on the final selection of takes. None of it is required,
  and a note MUST NOT be made up to fill the section.
- A decline MUST NOT be overruled or quietly worked around. The school finds a route that member accepts
  and logs what was asked, why it didn't fit and what was done instead. If no route still answers the
  commission, the school stops and asks the person who commissioned the album.
- A comment doesn't change a band or group decision unless they reopen it. It stays on record either way.
- Notes go in the album doc's `## School notes` (§7). Albums without that section predate it.

### 1.11 Memory

- Each band and visual group has a generated page in `memory/`, named like its doc: what each member has
  worked on, their last three kept takes, and every note they have left. The commission wizard adds both
  pages to the prompt; someone filling in the prompt by hand pastes them.
- Memory is a record, not a set of instructions. The band and visual group docs and the commission come
  first, and a member MAY change its mind.
- Each finished album also has a generated page in `docs/contributions/` with the person's choices, every
  pick and every kept take.
- Both are built from the album docs. After adding or changing one, run:

  ```bash
  uv run python -m clangor_visualis_machina.school           # write the pages
  uv run python -m clangor_visualis_machina.school --check   # only report stale ones
  ```

- **Limit:** continuity is still scoped to a session or commission. Memory hands the next session a
  written record; it doesn't carry over anything that wasn't written down, and the next model may be a
  different one. Test-scope albums and albums without docs (the A-01s and A-02s of B-01 to B-04) aren't
  in it.

## 2. Files and identifiers

```text
bands/B-01-coupon-seance.md
visual-groups/V-01-coupon-seance-house-visuals.md
albums/B-01-coupon-seance/A-03-<album-slug>/album.md
albums/B-01-coupon-seance/A-03-<album-slug>/tracks/01-<track-slug>.md
templates/{band,visual-group,album,track}.md
memory/B-01-coupon-seance.md                        generated (§1.11)
docs/contributions/B-01-A-03-<album-slug>.md        generated (§1.11)
prompts/school.md
```

| Thing | ID | Rule |
|---|---|---|
| Band | `B-NN` | Two or three digits, never reused. File `bands/<id>-<slug>.md`. |
| Visual group | `V-NN` | Two or three digits, never reused. File `visual-groups/<id>-<slug>.md`. |
| Album | `A-NN` | Numbered within its band in release order. Folder `albums/<band id>-<band slug>/<id>-<slug>/`. |
| Track | `NN` | Two-digit position on the album. File `tracks/<NN>-<slug>.md`. |

A slug is the name in lowercase ASCII words joined by single hyphens (`Coupon Seance` → `coupon-seance`).
`README.md` files in these folders are indexes, not docs, and the validator skips them.

| Text | Limit |
|---|---|
| Album direction, each previous-album review, school seeds | 220 characters |
| Library blurb (the player's album description) | 160 characters |
| Persona | one paragraph, 60–140 words |
| Band or visual group description | one paragraph, 60–160 words |
| Album concept | one to three paragraphs, 80–300 words |

## 3. Document format

Every doc is Markdown in this shape:

1. One `# Title` line: the band, group, album or track name.
2. A **card**: the first fenced code block, tagged `toml`, holding the doc's structured fields. Only TOML
   that Python's `tomllib` reads is valid.
3. The doc's `##` sections, every required one, in the order given below. No other `##` sections.

HTML comments (`<!-- … -->`) are guidance and are ignored by the validator. Prose is plain Markdown. A
"paragraph" is text without a blank line inside it.

The order of each doc follows the order of the work: members before the description, composition passes
before the final composition, takes before decisions. Write a doc top to bottom and the process runs in
order.

## 4. Shared card rules

- `id`, `slug` and the file name MUST agree.
- Every name referenced anywhere (orders, credits, `mastered_by`, headings) MUST match a member's `name`
  exactly.
- `status` is `active` or `retired` for bands and visual groups.

## 5. Band doc

Card:

```toml
[band]
id = "B-05"                      # required, B-NN
name = "Example Band"            # required; also the album-artist credit
slug = "example-band"            # required
status = "active"                # required: active | retired
genres = ["…", "…"]              # required: two or three genre tags
instrumental = true              # required: true (albums are instrumental for now)
house_visual_group = "V-05"      # optional: an existing visual group
label = "…"                      # optional: the label the band records for
house_engineer = "…"             # optional: label mastering persona allowed to master this band
production_layers = ["…"]        # optional: non-member sounds, e.g. "rain"
# rig = "rigs/B-NN-band-slug.toml"  # optional Studio rig; use the band document stem

[[members]]                      # one table per member, in display order
name = "…"                       # required, unique in the band
roles = ["musician", "composer"] # required: any of musician, composer
instruments = ["…"]              # required for musicians
influences = ["…", "…"]          # required: two to five genres or traditions
from = "B-02"                    # optional: band the member was recycled from

[process]                        # optional band defaults; each album records its own orders
composer_rotation = ["…"]        # composers, in rotation order
recording_order = ["…"]          # each musician once
refinement_order = ["…"]         # same musicians; usually the reverse
```

A declared Studio rig must use the band card filename stem, live under
`bands/rigs/`, and define the same band ID and musician roster.

A band with a Studio rig MAY add `[[presets]]` tables in the band card. Each has a
musician's exact `member` name, a nonempty single-line `name` unique to that member,
and at least one setting. All musicians may use `brightness`, `pressure`, `bite`
and `room_send` (numbers in 0–1). Only `drums` may use `close_mic`, `overhead`
(numbers in 0–1) and `kit` (`studio`, `felt`, `chrome`). A Felt or
Chrome preset MAY add nonempty `parts.<piece>.<control>` settings as specified in
[the kit builder](../studio.md#kit-builder). The Studio rig validator checks each
piece, type, choice and range. Custom shells accept `head` (`clear`, `coated` or
`double-ply`) and `muffle` (0–1). Stroke techniques belong in score events. No other instrument or kit accepts parts.
A wavetable preset may expose `synth.macros.NAME` as 1 to 16 strings of
the form `"target depth"` using the modulation matrix destinations and bounds.
Up to eight names are allowed. Each must be a valid Python identifier with at
most 48 characters. The owning member chooses what to expose. A rig score can
use a member macro only on a preset declaring that control. The standard
`play.pan` and `play.width` are built into wavetable voices unless the member
maps the same name. A rig may opt in to direct `pan` via its controls. Score gestures and
connected lines are described in [Playing phrases](../studio.md#playing-phrases).

Members with primary instrument `wavetable` or `subtractive` may save
`synth` settings. A subtractive musician can select a model, override individual
controls and name up to eight additional macros. The original `open`, `heat`,
`tide`, `tear`, `pan` and `width` names are reserved. Member macros called
`spark` or `sway` override the built-in strike and drift gestures. See [Perihelion](../studio.md#perihelion)
for distinct route names and units.

The following settings apply to [wavetable](../studio.md#wavetable).
A patch MAY use a named `bank` or up to nine embedded `harmonics` frames with
optional matching `cosines`. Import stores coefficients in the card. The score
and rig never load a source WAV. A patch MAY include up to 16 `routes`, each
a string with a source, a destination and a signed depth as defined in the guide.
A `curve` or `loop` source requires the corresponding array of 2–32 time/value
pairs. Points, frequency splits and drive amounts follow the
[Studio guide](../studio.md#drawing-motion). Resampling reads only a preset owned
by that musician and embeds its new coefficients, with no live preset references.
Members may add 1–24 unique harmonic rows in `synth.partials` and use
[texture controls](../studio.md#texture-and-space). Each routed partial must
have a matching row. Grains use that note's own synthesis. No external
sample, room file or additional step is required.
A wavetable player may choose a [resonant body](../studio.md#resonant-bodies).
Body controls and routes require `synth.body`. Morphing also needs `synth.body_to`.
A custom endpoint requires 1–16 rows in `synth.modes`. Friction requires a bow,
and breath requires a bow or air. Only overlapping notes with positive
`synth.coupling` in the same member's part can excite each other.
See [bow pressure and sympathetic chords](../studio.md#bow-pressure-and-sympathetic-chords).
An optional [spectral hold and stereo delay](../studio.md#spectral-hold-and-stereo-delay)
can accompany any wavetable sound. Frequency translation, per-band compression
and delay sends can follow the player's routes. The same validation
applies to auditions, scores and saved sounds.
A member chooses whether to save or recall a sound. Use a fresh name for revisions so earlier scores
keep their sound. See [the Studio guide](../studio.md#member-presets).

Sections, in order:

| Section | Content |
|---|---|
| `## Members` | One `### <name>` per member, in card order, each holding the persona paragraph (§1.3). |
| `## Description` | One paragraph, written after the personas. |
| `## Sound` | Bullets that start `**Core sound:**`, `**Keep:**` and `**Avoid:**`; MAY add `**Production layers:**`. |
| `## Musical DNA` | Optional prose: pocket, voicings, phrase habits and characteristic meters. |
| `## Play-along` | Table `Key \| Instrument \| Sound \| Why it fits`, three to five rows (§5.1). MAY open with a sentence of prose. |
| `## Discography` | Table `ID \| Title \| Year \| Length \| Tracks \| Made with`. A new band keeps the header with no rows. |
| `## Provenance` | Bullets: who wrote the doc and when, sources, and anything carried over or derived. |

### 5.1 Play-along instruments

While a band's album plays natively, Tab opens play-along: the listener improvises on the computer
keyboard with one of the band's play-along instruments. Keys 1 to N choose them, in the table's order.

- Each instrument MUST fit the band: its register, harmony and attack sit beside the members' parts
  without doubling one, and it obeys the band's `**Avoid:**` bullet (no fuzz in a band that avoids
  fuzz, no keyboard in a band that adds none).
- The table MUST have three to five rows, keys `1` up in order, distinct names, a short `Sound` and a
  `Why it fits` of at least four words that names what the instrument sits beside.
- The sounds live in `src/clangor_visualis_machina/playalong/instruments/B-NN.toml`, named for the band
  ID, with the band's `band` ID and `name` and the table's instruments in the same order. Each
  `[[instruments]]` entry has `name`, `engine` (`fm`, `pluck`, `bowed`, `organ`, `pulse`, `mallet`,
  `reed`, `fuzz`, `wind` or `pad`), a one-line `summary` the player shows, and the bounded shaping keys
  the existing files use; `playalong/patches.py` documents every key and its range.
- Audition a new set before submitting it:

  ```bash
  uv run python tools/audition_playalong.py B-NN   # add --out DIR to keep WAVs to listen to
  ```

  It plays a seeded improvisation and a chord through each instrument and fails when one is more than
  2 LU from the set's median loudness, peaks above −0.5 dBFS, or costs more than 40% of real time.
- A band without a file plays along with the generic set, and the validator reports the band doc.

## 6. Visual group doc

Card:

```toml
[visual_group]
id = "V-05"                     # required, V-NN
name = "…"                      # required
slug = "…"                      # required
status = "active"               # required: active | retired
house_band = "B-05"             # optional: the band this group is the house group of
playalong = "trail"             # required: orbit | pressure | growth | trace | trail | bloom | halo

[[members]]                     # one to three
name = "…"                      # required, unique in the group
medium = "…"                    # required: tool or medium
responsibility = "…"            # required: what this member owns in a scene
influences = ["…", "…"]         # required: two to five genres or traditions
from = "V-02"                   # optional: group the member was recycled from

[process]                       # optional default take order
order = ["…", "…"]
```

Sections, in order: `## Members` (as for bands), `## Description` (one paragraph, written after the
personas), `## Visual language` (bullets starting `**Motifs:**`, `**Palette:**`, `**Motion:**`,
`**Play-along:**` and `**Avoid:**`), `## Discography` (table `Band | ID | Title | Year | Scenes`, may be
empty) and `## Provenance`.

`playalong` names the look the player draws over the group's scenes when a listener plays along. Each
look is code in `src/clangor_visualis_machina/playalong/visuals.py`: `orbit` (V-01, orbital rings and
bowed ribbons), `pressure` (V-02, rising pressure bodies and ripples), `growth` (V-03, spores and stems),
`trace` (V-04, measuring traces and apertures), `trail` (V-05, map trails between notes), `bloom`
(V-06, wordless windows that unfold mirrored petals) and `halo` (rings and soft halos, for any group
the player has no look for). The value MUST be the look the player
actually uses for the group, so a new group is `halo` until `LOOKS` in that module names it and a new
scene family is mapped to the group in `FAMILY_GROUPS`. The `**Play-along:**` bullet says in words how
the group answers a played note. Every look follows the visual rules: geometry moves at once, and the
light it adds is capped per pixel and over the whole frame.

## 7. Album doc

`albums/<band>/<album>/album.md`. Card:

```toml
[album]
id = "A-03"                        # required, A-NN
band = "B-01"                      # required: existing band
visual_group = "V-01"              # required: existing visual group (the commission's visual theme)
title = "…"                        # required, chosen after the last track
slug = "…"                         # required
scope = "album"                    # required: album | EP | LP | 2LP | test (§7.1)
status = "final"                   # required: draft | final
date = "2026-11-21"                # required: date finished, YYYY-MM-DD
instrumental = true                # required: true
rendered = false                   # required: true once audio exists
recording = "by-album"             # required: by-album | by-track
round1_order = ["…"]               # required: every musician on the album, once
round2_order = ["…"]               # required: same musicians, reverse unless the band chose otherwise
visual_round1_order = ["…"]        # required: every visual group member, once
visual_round2_order = ["…"]        # required: same members
mastered_by = "…"                  # required: band member or the band's house engineer
made_with = ["provider/model"]     # required: every model that worked on the album
harness = "…"                      # optional: the agent harness used
tracks = ["tracks/01-….md"]        # required: track docs in order

[commission]
direction = "…"                    # required: at most 220 characters; "" when none was supplied
reviews = [{ album = "A-01", text = "…" }]  # optional: at most 220 characters each
```

Sections, in order:

| Section | Content |
|---|---|
| `## Concept` | The band's response to the commission, written by the band: one to three paragraphs. |
| `## Tracklist` | Table `# \| Title \| Length \| Key \| Meter \| Tempo \| Composers`, one row per track doc, matching their cards. |
| `## Mastery` | The mastering member's album-level decisions: sequence, gaps, loudness and balance across tracks. |
| `## Cover` | Bullets `**A:**`, `**B:**`, `**C:**` (one-sentence directions) and `**Chosen:** <letter> — <reason>`. |
| `## Library blurb` | One line of at most 160 characters, as the player's library would show it. |
| `## School notes` | Optional, for what members want to say (§1.10). Bullets `- <speaker> — <kind>: <note>`, where the kind is `preference`, `declined`, `revision` or `comment`, with `(track N)` after it when the note is about one track. The speaker is a member, the house engineer, `the band`, `the group` or `the school`. `- None offered.` when nobody has one. |
| `## Self-review` | The album checklist from the template, every item checked (`- [x]`). |
| `## Provenance` | Bullets: who made it, with which models and harness, and when. |

### 7.1 Scopes and record sides

| Scope | Tracks | Total | Sides |
|---|---|---|---|
| `album` | 6–8 (prompt guidance) | 25:00–30:00 | — |
| `EP` | 2–5 | 20:00–30:00 | A, or A and B |
| `LP` | 2–10 | 30:00–44:00 | A and B |
| `2LP` | 4–20 | 44:00–1:28:00 | A, B, C and D |
| `test` | any | any length | — |

`EP`, `LP` and `2LP` are vinyl records. Every track card on them MUST carry a `side`; sides run A, B, C,
D in tracklist order with no gaps, and each side's track lengths MUST add up to at most 22:00, when the
record is flipped. The gaps between tracks come out of that 22:00 too, so the mastering member says in the
album's `## Mastery` where each side ends and how long it runs. Every scope except `test` is a release: a
`final` release MUST appear in its band's discography.

## 8. Track doc

`albums/<band>/<album>/tracks/NN-<slug>.md`. Card:

```toml
[track]
album = "A-03"                 # required: matches the album card
band = "B-01"                  # required
number = 1                     # required: position, matches the file name
title = "…"                    # required, chosen after the band decision
slug = "…"                     # required
key = "F Lydian"               # required: tonal centre and mode
meter = "4/4"                  # required: main meter
tempo = "1/4=88"               # required: beat unit = beats per minute (ABC Q: syntax)
length = "4:31"                # required: m:ss, from the form and tempo (§9.5)
composers = ["…"]              # required: members with the composer role
# visual_artists = ["…"]        # optional subset of the visual group for this track
side = "A"                     # EP, LP and 2LP only, required there: record side A to D (§7.1)

[[credits]]                    # one per member per part
member = "…"
part = "composition"           # composition | mastering | visuals | an instrument part
model = "provider/model"
```

Every credit with an instrument part is a recording slot: a member who plays two parts has two credits.
The part is one of the member's `instruments` on the band card, spelled the same, so a band never gains
an instrument nobody in it plays. A track MUST have at least two recording members.

Sections and subsections, in order:

```text
## Composition passes
### Pass 1 — <composer>          two or three passes per composer
## Composition
### Form                          table, §9.1
### Harmony                       chords block, §9.2
### Core rhythms                  rhythm and/or abc blocks, §9.3
### Heads                         abc blocks, §9.4
### Lyrics                        "None — instrumental."
## Recording
### Round 1
#### <member> — <part>           one per recording slot, in round 1 order
### Round 2
#### <member> — <part>           in round 2 order
### Band decision
## Mastery
## Visuals
### Round 1
#### <visual member>             in visual round 1 order
### Round 2
#### <visual member>
### Group decision
### Scene
## Self-review
```

A take subsection holds exactly this:

```markdown
#### Dale Rebate — electric bass
- Take 1: Roots on beat one only; pickups held back until the second A.
- Take 2: Walks from bar 9, quotes the head's falling third in the turnaround.
- Take 3: Plays the B section an octave down, leaving bars 21–24 empty.
- Picked by Vera Rosin: Take 2 — the walk gives the bow something to lean on.
```

`### Band decision` names one take per recording slot, then gives the reasons:

```markdown
- Sid Spindle — crooked keys: Round 2, Take 1
- Dale Rebate — electric bass: Round 1, Take 2
```

If `[track].visual_artists` is omitted, every group member participates. Otherwise list
one to three distinct group members. Only these artists receive `visuals` credits, one each,
and supply the take blocks and picks. A solo pick reads `- Picked by June Orbit: Take 2 — …`
when June Orbit is the sole visual artist. Recording picks still require another player or the band.

`### Group decision` does the same for participating visual members (`- June Orbit: Round 2, Take 3`). `### Scene` is
bullets `**Scene:**` (a slug, unique on the album), `**Label:**` (upper case, e.g. `ARRIVAL / RINGS OPEN`),
`**Palette:**` (six named color roles in v2, three `#rrggbb` colors in v1), `**Picture:**` and `**Motion:**` (full, reduced and still), plus a
table `Source | Visual behavior` mapping parts or sections to what they move.

## 9. Notation

### 9.1 Form table

```markdown
| Section | Bars | Meter | Texture and intensity | Open space |
|---|---|---|---|---|
| Intro | 4 | 4/4 | keys alone, pp | — |
| A1 | 16 | 4/4 | full band, mp | violin fills in bars 15–16 |
| Solo | 16 | 4/4 @ 1/4=96 | bass and keys, mf | violin solo over the A changes |
| Coda | 20s | free | violin alone, rubato | the whole coda |
```

- List sections in playing order and write repeats out as rows (`A1`, `A2`). Labels are unique.
- `Bars` is a whole number; a free-time section writes its length in seconds (`20s`) with meter `free`.
- `Meter` is `n/d`; add `@ unit=bpm` to change tempo for that section.
- At least one section MUST name open space (a solo, a feature, room to improvise).

### 9.2 Chord chart

A fenced block tagged `chords`. One line per form section; every bar written out between `|` signs.

```chords
Intro | Fmaj7#11 | % | Ebmaj7#11 | % |
A1    | Fmaj7 | Bbmaj7 | Am7 D7b9 | Gm7 C7 |
      | Fmaj7 | Bbmaj7 | Am7 D7b9 | Gm7 C7 |
A2 = A1
```

- A bar holds one or more chord symbols separated by spaces, `%` (same as the bar before) or `N.C.`.
- A line that starts with `|` continues the section above. `A2 = A1` reuses a section's chords; both
  sections MUST have the same number of bars.
- Every metered section in the form MUST have a line with exactly its number of bars. Modes and voice
  leading go in prose under the block.

### 9.3 Core rhythms

Unpitched rhythms are grids in a fenced block tagged `rhythm`:

```rhythm
meter: 7/8 (2+2+3)  step: 1/8
kick  | x . . . x . . |
snare | . . X . . . o |
bass  | x - x - x - - |
```

- A `meter:` line sets the meter and step for the rows below it; a block MAY change meter.
- Cells: `x` hit, `X` accent, `o` ghost, `-` hold, `.` rest. Spaces between cells are optional.
- Every bar MUST have exactly meter ÷ step cells (7/8 in eighths: 7).

Pitched cells such as a bass ostinato MAY be written in ABC (§9.4) instead.

### 9.4 Heads (ABC)

Heads are written in [ABC notation](https://abcnotation.com/wiki/abc:standard:v2.1), in fenced blocks
tagged `abc`, restricted to what the validator can count:

- Header lines `X:`, `T:` (the head's name), `M:`, `L:`, optional `Q:` and `V:` lines, and `K:` last.
- Notes with `^` `_` `=` accidentals, octave marks `'` `,` and lengths (`2`, `3/2`, `/`, `/2`); rests `z`;
  whole-bar rests `Z` (`Z4` is four bars); chords `[CEG]`; ties `-`; slurs; tuplets `(3` and `(p:q:r`;
  broken rhythm `>` `<`; grace notes `{…}` (no time); chord symbols `"Dm7"`; decorations as `!name!`, `.`
  (staccato) or `~` (roll).
- Bar lines `|`, `||`, `|]`, `[|`, `|:`, `:|`, `::` and endings `[1`, `[2`; inline meter changes `[M:7/8]`.
- Several voices (for example two independent piano hands) use `V:` lines; each voice is counted on its
  own, and every voice MUST have the same number of bars.
- Not allowed: `&` overlays, `w:` lyrics, and single-letter decoration shortcuts such as `T` or `H`.

Every written bar MUST add up to its meter. An opening pickup bar MAY be short if the last bar completes
it.

### 9.5 Length arithmetic

A bar of meter n/d at tempo `u=bpm` lasts (n/d ÷ u) × 60 ÷ bpm seconds: a 4/4 bar at `1/4=88` lasts
2.73 s, a 7/8 bar at `1/8=208` lasts 2.02 s. The track's `length` is the sum over the form (free sections
count their seconds), plus any written tail. It MUST fall between 5 seconds under and 20 seconds over that
sum. An album with scope `album` MUST total 25:00–30:00; records follow §7.1.

## 10. Validation

```bash
uv run python -m clangor_visualis_machina.registry              # every doc under the current directory
uv run python -m clangor_visualis_machina.registry . path/to/x  # also docs under x; references resolve across both
```

It prints one line per problem (`path:line: message`) and exits 1 if there are any. `uv run pytest` runs it
over every doc in the repository and checks each template against its kind, so CI enforces this spec.

It checks: card fields, types and IDs; file names; section order; member counts and roles; no voice
instruments; persona, description and concept lengths; the 220- and 160-character limits; that every
referenced band, visual group, member and track doc exists; that each instrument part is on the player's
band card; composer passes; three takes and a valid pick per slot per round; decisions covering every slot;
credits and model IDs for every member; form, chord, rhythm and ABC bar arithmetic; track and album
length; record track counts and sides (§7.1); scene fields; who speaks in the school notes, never what
they say (§1.10); a fully checked self-review; each band's
play-along table against its instruments file (§5.1); and each visual group's `playalong` look (§6).

`uv run pytest` also fails when `memory/` or `docs/contributions/` is out of date (§1.11).

It cannot check that members were played by separate agents, that the work happened in the order logged,
or that the music is good. Those are the honor system.

## 11. Sources

Built from the vault's ClangorVisualisMachina notes (Scratchpad, Next Slice draft, Bands and Albums index,
all treated as input), the Drive band folders (`00_About`, READMEs and the B-00 template), and the four A-02
band cards. Changes from those sources:

- The Drive template's favorite color and favorite animal fields are dropped; they were unspecified for
  every member and are not among the member fields Aven listed.
- Models move from the member record to each track's credits, because bands are model-agnostic and the
  model is chosen per album.
- Round 2 and the band decision follow the A-02 practice (reverse-order refinement, then a joint choice)
  that Aven's 3×2 rule describes.
- Mastery may be done by the label's house engineer as well as a band member, which keeps The Night
  Operator's role in the existing albums valid.
