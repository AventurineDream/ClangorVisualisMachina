<!-- Owner: Aven. Maintained by: Malachite. Spec version 1, 2026-11-21. Changing a rule here means changing
the templates, the validator (src/clangor_visualis_machina/registry.py, notation.py), the swarm prompt and the worked test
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
[swarm prompt](../../prompts/swarm.md). It carries these rules and templates with it.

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
- Bands are instrumental unless they sing (Aven, 2026-12-09; until then albums were instrumental only).
  A band that sings sets `instrumental = false` and has at least one musician whose instrument is
  `vocals`; it sings only with a voicebank (§1.10). An instrumental band MUST NOT list a voice as an
  instrument.
- Sounds that are not people, such as rain or room air, are production layers, not members.

### 1.2 Visual groups

- A visual group has two or three members. It makes the album's visuals once the music is finished.
- A band MAY have a house visual group. Any defined visual group MAY take any band's album.
- "Visual group" is the same thing the planning notes call a visual team.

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
- Nothing else from the human enters the album. With no direction, the band chooses its own and says so in
  the album's concept.
- A person MAY write a band or visual group doc themselves, or give the swarm prompt a seed of at most 220
  characters for each. The swarm then writes the members.

### 1.5 Composition

- A track MAY be composed by one member, by several together, or by members taking turns.
- Composition covers the form, the harmonic movement, the core rhythms, the head melody or melodies, and
  lyrics if the track has a sung part (§1.10). Nothing else: no full arrangements, written voicings, fills or solos. That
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

- The visual group receives the finished, mastered music and runs the same loop: in `visual_round1_order`,
  each member makes three takes of the track's scene and the next member picks; round 2 runs in reverse;
  then the group decides on the final combination.
- Scenes are drawn for the terminal player. Audio and the score move geometry; they MUST NOT drive
  beat-synchronized flashes of light or full-screen luminance changes.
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
  (`composition`), musicians (their part), the mastering member (`mastering`) and every visual member
  (`visuals`). Model IDs are written `provider/model`, for example `anthropic/claude-opus-5-5`.
- Music and images are original. Do not quote existing melodies or lyrics, use samples of recordings, or
  depict real people.

### 1.10 Vocals and voicebanks

Aven opened sung parts on 2026-12-09 (decision record: `docs/decisions/0007-sung-parts.md`).

- A member sings only through a **voicebank**: recordings of a real person's voice, sung against the
  `cvm voice` guide tracks and labelled for Studio. Only Aven adds a voicebank, and each has a card in
  `voicebanks/` (§11). Agents MUST NOT record, download, train or clone a voice, and MUST NOT imitate a
  real singer.
- The singing member is a fictional persona; the voicebank is the voice they sing with. Their
  instrument is `vocals`. A band's Studio rig fixes each singer's voicebank and formant shift, so a
  member keeps one voice across albums.
- Lyrics are composition (§1.5): words original to the track's composers, in the voicebank's
  language, written in the track's `### Lyrics` as one line per sung line. ABC heads MAY carry `w:`
  lines under a sung voice. In the performance score each sung note carries one syllable in the
  voicebank's phonemes (`docs/studio.md`).
- A track with a sung part credits it as `part = "vocals"` with `voicebank = "VB-NN"`. A track with no
  `vocals` credit keeps `None — instrumental.`, even on an album with sung tracks.
- An album with a sung track sets `instrumental = false`, and its band does too. An album whose scope
  is not `test` MAY use only a voicebank whose card sets `cc0_renders = true`, because the catalog's
  media is CC0.
- The recordings stay in the voicebank folder, outside the repository, unless Aven publishes them.
  The card pins their hash, and a render records the hash it sang with.

## 2. Files and identifiers

```text
bands/B-01-coupon-seance.md
visual-groups/V-01-coupon-seance-house-visuals.md
albums/B-01-coupon-seance/A-03-<album-slug>/album.md
albums/B-01-coupon-seance/A-03-<album-slug>/tracks/01-<track-slug>.md
templates/{band,visual-group,album,track}.md
voicebanks/VB-01-<slug>.toml
templates/voicebank.toml
prompts/swarm.md
```

| Thing | ID | Rule |
|---|---|---|
| Band | `B-NN` | Two or three digits, never reused. File `bands/<id>-<slug>.md`. |
| Visual group | `V-NN` | Two or three digits, never reused. File `visual-groups/<id>-<slug>.md`. |
| Album | `A-NN` | Numbered within its band in release order. Folder `albums/<band id>-<band slug>/<id>-<slug>/`. |
| Track | `NN` | Two-digit position on the album. File `tracks/<NN>-<slug>.md`. |
| Voicebank | `VB-NN` | Two or three digits, never reused; added by Aven. File `voicebanks/<id>-<slug>.toml` (§11). |

A slug is the name in lowercase ASCII words joined by single hyphens (`Coupon Seance` → `coupon-seance`).
`README.md` files in these folders are indexes, not docs, and the validator skips them.

| Text | Limit |
|---|---|
| Album direction, each previous-album review, swarm seeds | 220 characters |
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
instrumental = true              # required: false only when a musician plays `vocals` (§1.10)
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

Sections, in order:

| Section | Content |
|---|---|
| `## Members` | One `### <name>` per member, in card order, each holding the persona paragraph (§1.3). |
| `## Description` | One paragraph, written after the personas. |
| `## Sound` | Bullets that start `**Core sound:**`, `**Keep:**` and `**Avoid:**`; MAY add `**Production layers:**`. |
| `## Discography` | Table `ID \| Title \| Year \| Length \| Tracks \| Made with`. A new band keeps the header with no rows. |
| `## Provenance` | Bullets: who wrote the doc and when, sources, and anything carried over or derived. |

## 6. Visual group doc

Card:

```toml
[visual_group]
id = "V-05"                     # required, V-NN
name = "…"                      # required
slug = "…"                      # required
status = "active"               # required: active | retired
house_band = "B-05"             # optional: the band this group is the house group of

[[members]]                     # two or three
name = "…"                      # required, unique in the group
medium = "…"                    # required: tool or medium
responsibility = "…"            # required: what this member owns in a scene
influences = ["…", "…"]         # required: two to five genres or traditions
from = "V-02"                   # optional: group the member was recycled from

[process]                       # optional default take order
order = ["…", "…"]
```

Sections, in order: `## Members` (as for bands), `## Description` (one paragraph, written after the
personas), `## Visual language` (bullets starting `**Motifs:**`, `**Palette:**`, `**Motion:**` and
`**Avoid:**`), `## Discography` (table `Band | ID | Title | Year | Scenes`, may be empty) and
`## Provenance`.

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
instrumental = true                # required: false only when a track has a `vocals` credit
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
side = "A"                     # EP, LP and 2LP only, required there: record side A to D (§7.1)

[[credits]]                    # one per member per part
member = "…"
part = "composition"           # composition | mastering | visuals | an instrument part
model = "provider/model"
voicebank = "VB-01"            # vocals parts only, required there: the voicebank sung with (§1.10)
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
### Lyrics                        "None — instrumental.", or the sung words (§1.10)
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

`### Group decision` does the same for visual members (`- June Orbit: Round 2, Take 3`). `### Scene` is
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
- `w:` lyric lines only on a track with a `vocals` credit (§1.10); they hold no bars.
- Not allowed: `&` overlays and single-letter decoration shortcuts such as `T` or `H`.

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

It checks: card fields, types and IDs; file names; section order; member counts and roles; voice
instruments only on singing bands, spelled `vocals`; sung credits, their voicebank cards and CC0 terms;
lyrics only on sung tracks; voicebank cards (§11); persona, description and concept lengths; the 220- and 160-character limits; that every
referenced band, visual group, member and track doc exists; that each instrument part is on the player's
band card; composer passes; three takes and a valid pick per slot per round; decisions covering every slot;
credits and model IDs for every member; form, chord, rhythm and ABC bar arithmetic; track and album
length; record track counts and sides (§7.1); scene fields; and a fully checked self-review.

It cannot check that members were played by separate agents, that the work happened in the order logged,
or that the music is good. Those are the honor system.

## 11. Voicebank cards

`voicebanks/VB-NN-<slug>.toml`, copied from `templates/voicebank.toml`. A voicebank card is TOML only:

```toml
[voicebank]
id = "VB-01"                   # required, VB-NN; the same ID as the voicebank folder's voicebank.toml
name = "…"                     # required
slug = "…"                     # required; file voicebanks/<id>-<slug>.toml
voice = "…"                    # required: the real person who sang the recordings
consent = "…"                  # required: what they agreed to, in one sentence
recorded = 2026-12-20          # required: the day the takes were finished
language = "en"                # required: ISO 639 tag of what it sings
inventory = "arpabet-en-1"     # required: its phoneme inventory
pitches = ["A3"]               # required: its pitch layers
sha256 = "…"                   # required: the hash `cvm voice info` prints
cc0_renders = false            # required: true only if renders may be released under CC0
samples_public = false         # required: whether the recordings are published
```

Whether renders may be CC0 and whether the recordings are published are the voice owner's choices; the
card records them and the validator enforces them (§1.10). Re-labelling or re-recording changes the hash,
so update the card when the voicebank changes.

## 12. Sources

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
