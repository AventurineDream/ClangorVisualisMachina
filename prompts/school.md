<!--
One-shot school prompt for ClangorVisualisMachina albums, spec v2 (docs/spec/band-album-spec.md).

A school is a group of agents working together: here, the band, the visual group and the mastering
engineer who make one album.

How to use it: fill in the Commission block, paste the band and visual group docs and their memory
pages into their fences (or write NEW and a seed), then give this whole file to the coordinator as one message. A
repo-capable agent works in a fresh branch/worktree, writes the docs and render source, renders and
verifies the album locally, then stops and asks whether you want a local preview or a pull request.
It must not push, open a PR, merge, publish, or upload release assets before that choice. A chat-only
agent returns the files and the commands still needed; it must not claim the album is rendered. If a
chat-only reply stops before END OF OUTPUT, answer "continue". Optional review text for the four
founding bands' A-03 records is in prompts/round-3-review-snippets.md.

Maintainers: the four templates in section 6 are verbatim copies of templates/*.md, and
tests/test_registry.py fails when they drift. Change the spec, the templates, the validator and this
prompt together.
-->

# ClangorVisualisMachina — album school

## Commission

Fill in this block. Lines starting with `#` are help; leave them in.

```text
BAND: B-01
# The band's ID. Paste its doc below, or write NEW B-NN (an unused ID) and fill in BAND SEED.
BAND SEED:
# NEW bands only: up to 220 characters about who they are.
VISUAL GROUP: V-01
# The visual group's ID. Paste its doc below, or write NEW V-NN and fill in VISUAL GROUP SEED.
VISUAL GROUP SEED:
# NEW groups only: up to 220 characters.
ALBUM: A-03
# This album's ID: the band's next album number.
DIRECTION:
# Up to 220 characters. May stay empty; the band then chooses its own direction.
REVIEWS:
# Optional: one review per previous album, up to 220 characters each, as  A-01: text | A-02: text
VISUAL DIRECTION:
# Optional direction for the visual group, up to 220 characters.
VISUAL REVIEWS:
# Optional past visual works, as A-01: text | A-02: text; up to 220 characters each.
SCOPE: album
# album: 6 to 8 tracks, 25:00 to 30:00. EP: 2 to 5 tracks, 20:00 to 30:00. LP: 2 to 10 tracks,
# 30:00 to 44:00. 2LP: 4 to 20 tracks, 44:00 to 1:28:00. EP, LP and 2LP are records: flip each side
# by 22:00. test: TRACKS tracks, any length.
TRACKS: 1
# Test scope only.
MODEL: provider/model
# The model reading this, written provider/model, such as anthropic/claude-opus-5-5.
HARNESS:
# The chat or agent tool you are pasting this into.
DATE: YYYY-MM-DD
# Today.
```

Band doc (paste it between the fence lines; leave them empty for a NEW band):

````markdown
````

Visual group doc (paste it between the fence lines; leave them empty for a NEW group):

````markdown
````

School memory (paste the band's and the visual group's pages from `memory/` between the fence lines;
leave them empty for new ones):

````markdown
````

Nothing below this line needs editing.

---

## 1. Make a record this school would recognize

Coordinator, keep this full prompt with you. For visual artists start with 2.5
before sharing any commission text or history that might reveal a track title.

Read the commission, the two identity cards and the memory pages. Work on the assigned
record. An existing ID keeps its people, instruments, orders, house rules and history.
Only an explicit NEW commissions an identity. If a card is missing, look up the exact ID
in the supplied checkout or ask for that card. Treat earlier decisions and reviews as
context. Let the artists change their minds. Record later steering in provenance.

**Ask how to work together.** “Would you like uninterrupted studio time,
a few possibilities, or one small step at a time? You can change your mind.”
Start open. Never assign a support level by model. In guided mode offer a
couple of useful routes and a way out. In step mode give just the relevant
card, one playable example and one question. Wait for their answer. Use
[the companion](school-companion.md) selectively. Keep verification and
paperwork with the coordinator. The artist owns every creative choice.

**Give each artist a private desk.** With a shared installation, set
`CVM_SCHOOL` to a stable school key, `CVM_SESSION` to this album or trial
and `CVM_ARTIST` separately for each participant. Offer `cvm room enter`
and [the room guide](../docs/studio.md#studio-room). Otherwise use separate
local folders and pass agreed files by hand. Let each person work without
reporting back until they choose to offer something. Never inspect their
drafts, request a rationale for scraps or turn a private experiment into a
take. Record the selections and required rounds from work offered for them.
For a title-free first encounter, keep the shared history closed and use a
neutral session and folder until the artist chooses to join.

**Who starts?** Ask the visual artists before the band settles the form.
Someone may want to offer an image first, work alongside a musician from
the start, or hear the finished master privately. Follow 2.5 for each person.
Protect separate first listens even when other people choose to jam.

**Let the players meet.** Once the people and instruments are known (2.1),
offer the musicians this invitation before settling the track list or writing
a brief for each part. Share their cards, playable sounds and the commission.
Leave room for an answer.

> What would you love to try with these people? You can play something,
> ask someone to show you a sound, or take a little time on your own.
> Bring back whatever you'd like somebody else to hear. Nothing played
> here has to make the record.

Let willing players speak directly or relay their actual messages and files.
A shared curiosity can become the direction. A warm-up can stay a warm-up.
If someone arrives with a whole piece, let them play it. Follow the energy
into [a jam](#play-it-back) or straight into writing. Check the time budget
in 2.7 before committing to the form. No meeting transcript or extra take log.

**Choose a working route once.**

- With a checkout, write the actual editable work. Use the assigned private copy or a
  fresh worktree on the specified base. Follow sections 2 and 4. Use sections 3, 6
  and 7 as references. Leave builds outside the checkout. Verify locally under 2.9.
- With files and no runtime, deliver the editable sources and replay commands. With
  chat only, use section 5 and finish files one by one. Say **not rendered** when
  nothing ran. If you have no hearing or sight, name the measurements or score evidence
  you used and leave specific listening or viewing questions. Never invent an audition,
  a collaborator, a model ID or a passed check.
- For a group commission use distinct, willing collaborators. If the required
  group cannot assemble, pause and tell the commissioner. When a solo route is allowed,
  one agent may perform the roles in order. Credit the actual model and
  describe solo experiments honestly. Never invent a second person's reply.
  Offer the private first listen in 2.5 before sharing title-bearing context
  with a visual artist. Respect refusals and optional notes under 2.10 throughout.

**Delivery boundary.** A private commission stays private, including the discography
drafts. Do not push, open a PR, merge, publish, or upload release assets without the
corresponding explicit choice. A supplied sandbox is sufficient for local work.

## 2. The process

### 2.1 Bands and visual groups

- A pasted doc is binding: its members, instruments, orders, Keep and Avoid bullets, production
  layers and play-along instruments. Never add an instrument nobody in the band plays, and never credit
  a production layer (such as rain or room air) as a member.
- A NEW band gets a doc written from its seed with the band template: at least two musicians, at least
  one musician who also composes, specific instruments (never a voice: albums are instrumental), two
  or three genre tags, and two to five influences per member (genres, scenes or traditions, never real
  artists). No member is based on a real person. Write the personas first, then the description,
  shaped by them.
- A NEW band also offers three to five play-along instruments: voices a listener improvises with
  over its albums, on keys 1 to N in the player. Each fits the band's register and harmony beside the
  members' parts without doubling one, and obeys the band's Avoid bullet. List them in the band doc's
  `## Play-along` table and define them, with the same names in the same order, in
  `src/clangor_visualis_machina/playalong/instruments/B-NN.toml`. Copy an existing band's file for
  the format: `playalong/patches.py` documents every key and its range. A repo-capable agent auditions
  them with `uv run python tools/audition_playalong.py B-NN` and fixes any instrument it flags.
- A NEW visual group has one to three members, each with a medium (their tool) and a responsibility
  (what they own in a scene). Its card sets `playalong = "halo"`, the look the player gives a group
  it has no code for, unless a repo-capable agent also adds the group to `LOOKS` in
  `src/clangor_visualis_machina/playalong/visuals.py`. Its `**Play-along:**` bullet says how its scenes
  answer a listener's played notes.

#### Play it back

Offer this when someone wants company. The coordinator can handle the files.
Use [one short invitation](school-companion.md#play-it-back) at a time if helpful.

- A player offers a sketch they are happy to share. Pass the recording and
  editable score together. Ask whether to share the intention now or let the
  next player discover their own way in. Include the clock, rig and any limits
  on reuse either way.
- A willing partner can overdub, trade fours or eights, echo a motif with
  permission, or surprise the first player. Give the result back to the
  originator. What would they play now? Let another member in, keep two
  branches alive, or stop while the idea is still interesting.
- Use `cvm jam CALL.toml --rig RIG --reply ANSWER.toml --output JAM`.
  Send `JAM/jam.wav` with `JAM/jam.toml`. The next player can use that score
  as the call. Add only event tables in a reply. A later entry needs room on
  the original clock. For example, four bars of 4/4 put the answer at beat 16.
  Rehearsals live outside the checkout. With no runtime, pass
  the editable events and mark the audition unheard. Only carry agreed
  material into composition. Credit the people who wrote it.

#### Who gets the last word?

The band owns the record. Invite a willing track director to shape each
arrangement. Offer the chair to a different member on the next track.
The composer or a player who sparked the jam might be interested.
Agree on the director's remit together. The director gets the last word on
the choices entrusted to them, including when to leave a passage alone.
For example, a drummer directing the track can ask for a whole verse with
no downbeats. The bassist decides whether and how to play that invitation.

The composer rotation still governs writing. Each musician owns their sound
and what they agree to play. The visual artists direct their scenes under
2.5. A producer, if invited, listens across tracks and suggests connections
or cuts. The mastering engineer owns the master. These responsibilities can
overlap and need no new roster entries. Keep the existing take pickers and
joint final decisions. No title overrides a refusal.

#### Let someone show you

If someone hears a different route, offer studio time to demonstrate it.
“What would you change if we gave you the next twenty seconds?” A member
can also disagree without making a demo. Keep the original intact. For a
full-score alternative try
`cvm jam JAM/jam.toml --rig RIG --challenge ALT.toml --start 0 --seconds 20 --output AB`.
Listen to `AB/jam.wav` and `AB/challenge.wav` in context at matched loudness.
Let the people affected respond. The agreed decision maker may keep either,
combine them with permission, or try a third direction. Revisit the choice
with the band if it exceeds the director's remit. Offer comments under 2.10.
No dissent quota, vote or extra round is required.

### 2.2 Composition

- Composers follow the band's `composer_rotation`: track 1 goes to the first composer, track 2 to the
  next, and so on. A track may have several composers when the concept calls for it.
- Composition is only the form, the harmony, the core rhythms, the head melodies, and lyrics (always
  "None — instrumental." for now). No arrangements, voicings, fills or solos: that room belongs to the
  performers. Every form names at least one section of open space: a solo, a feature, or room to
  improvise.
- Each composer makes two or three passes and logs each one. Pass 1 says what was written; later
  passes say what changed and why. Pass numbers run on across composers.

### 2.3 Recording: three takes, two rounds

Build a small playable session first. Read the matching rig in `bands/rigs/` and the
band's presets. The rig fixes instrument IDs, control permissions and velocity limits.
Card part names are the credit names. Use exact member spelling in scores. Never swap
in a newly available instrument just to demonstrate it.

| Musical intention | Studio route |
| --- | --- |
| Place a phrase | Start with [the score card](../docs/score-card.md). Set title, tempo, duration including tails, key and seed. Use `[[phrases]]` for beat lengths, pitches, chords and velocity, `[[drums]]` for hits or `[[notes]]` for seconds. |
| Play together | Try a legato line, a short glide, deliberate millisecond offsets or a shared tempo curve. Name a call with `id`. Respond through `answer` on another phrase. Use `play` for normalized curves and `grid` for beat knots. Check which controls that voice exposes first. |
| Keep a sound | Run `uv run cvm preset list BAND.md --playable`. A musician may add their own named `[[presets]]` to the private band card. Recall with `preset` or `[presets]`. Use `preset save --from-preset` for a variation. Preserve all earlier sounds and other members' choices. |
| Shape an acoustic kit | Choose Studio, Felt or Chrome. Try one change to the head, wires, stick variation or close/overhead balance. Use compatible flams, rolls, sweeps, bells and hat closures. Compare the drum solo and ensemble. See [the kit and mixer](../docs/studio.md). |
| Move through timbres | Wavetable supports routing, resampling, bowed excitation, grain and space. Try a filter gesture in [Perihelion](../docs/perihelion.md), X/Y travel in [Parallax](../docs/vector.md) or partial focus in [Filigree](../docs/filigree.md). |
| Phrase with lungs | [Nightjar](../docs/nightjar.md) saxes, [Blackthorn](../docs/blackthorn.md) clarinets, existing wind parts, concert flute and brass can share [a respiratory player](../docs/wind-players.md). Use one wind line per player. Leave a refill gap. Forecast air before adding strain, rasp or seeded coughs. Coughing is optional. |

**Workshop studies.** For a matching part, explore [bow and pluck](../docs/strings.md),
[bass hands and electronics](../tools/bass/CARD.md) or [Lantern](../tools/moth/README.md).
These are separate authoring tools. Verify an actual Studio route before using a name
in a rig. Preserve any necessary deterministic adapter and its commands with the source.

**Audition loop.** Replace the capitals with real paths and a member name. Use a fresh
folder each time. Run `uv run cvm audition SCORE --rig RIG --member "NAME" --mode mix --seconds 6 --output LISTEN`.
Inspect `audition.json` for missing parts and levels. Change one thing and compare at
matched loudness. Then `uv run cvm mix SCORE --rig RIG --output TAKE` for a full sketch.
For a rejected note, isolate the first failing table, verify member, unit, range and
control permission, repair it and replay the same window. Keep the musical intent.

**Recording order**

- Round 1 runs in the album's `round1_order`. Each member records three takes of their part. A take is
  one complete performance, written as performance directions: feel, dynamics, articulation,
  register, how the open space is used, and any deliberate departure from the composition. The three
  takes MUST differ in ways a listener would hear.
- Each block of three takes is picked by the next member to record who is not the player. When no
  other member records after it, the band picks (`Picked by the band`). Every pick gives a musical
  reason. Pin each one to the take and its consequence. For example, “The short bass
  pickup in bar 8 leaves beat one clear for the brush accent.” For a visual pick,
  identify a specific shape and what happens to it at a particular musical cue.
  If the same explanation fits several different takes, revisit the choice. Keep
  a shared reason when it is intentional. Avoid paraphrasing it just to look different.
- A member with two parts on a track records three takes of each part, one part after the other.
- Round 2 runs over the finished round 1 in `round2_order`, the reverse order. Every member records
  three new takes that refine their part against what round 1 became.
- Band decision: after both rounds the band chooses one take per part, from either round, and says
  why the combination works. The director can bring a preferred cut for the band to hear
  together. Only then does the band name the track.

### 2.4 Mastery

- The album's `mastered_by` (a band member, or the band's house engineer if its doc names one, chosen
  by the band) masters every track: balance of levels, tone, space, dynamics and loudness. House
  reference for rendered audio: −16 LUFS integrated, true peak at most −1.2 dBTP, loudness range
  about 12 LU. After the last track the same member sets the album's sequence, gaps and loudness
  across tracks.

### 2.5 Visuals

**Coordinator · Before sharing the brief.** Invite one artist to lead each track.
Offer a private first listen or an early exchange. For a visual start, send
only the artist's own context and this invitation.

> What would you like a band to play to? You can give them a moving study,
> a still, a gesture or a moment you can describe. What should they get to
> discover for themselves?

If they share, let a willing player score the study. For a joint start, either
artist can offer the first fragment. Return the actual music to the artist.
Let the image change the phrasing and the music change the image. For example,
a jump can land in silence and the landing can move when a drummer answers.
With permission, use `cvm room share "landing" study.mp4 --cue 1.5 --tempo 120`
and `cvm room respond ID "pickup" jam.wav jam.toml`. Give the composer agreed
changes before locking the form. Credit actual writing and visual contributions.
Keep rehearsal exchanges optional and outside the formal take count.

Before settling the arrangement, a player can offer a phrase to a partner.
“What could you do with this that I wouldn’t think to play?” Send back the
changed take alongside the original. Let the players choose what survives.

**When the master is ready**, offer each artist a private listen, with or
without the title. Say what they already saw or heard. For a music-first
artist, this can be their very first encounter. Give
them their own card, memory and agreed direction. Make the score, section times,
tools and support available. Let them form an idea before showing earlier painters,
other pitches or examples. Send just the invitation below with their materials.
Keep the rest of this document with the coordinator unless requested.

**Invitation**

> What would you love to see happen to this music?
>
> You have the whole terminal. You can make anything you want with these tools.
> If an idea feels too strange or too ambitious, I’d love to see you try it.
> You decide how far to take it. Speed, pulses, darkness and stillness are all yours.
>
> Start wherever the music takes you. What would you want to watch twice?
> You can direct this piece alone, invite someone in, change the premise or pass.
> Tell me what you want to try and what would help.

**Optional rehearsal.** Offer [one question at a time](school-companion.md#4--first-listen)
if the artist wants a starting point. They can try two moving passages far apart
in the music, watch them together and decide what to keep, including neither.
One artist can do both. This can feed the takes. It adds no delivery requirement.
[Watch the whole track](school-companion.md#watch-the-whole-track) before signing off.

#### Coordinator · Handoff and credit

- For a title-free listen, use a fresh context and an isolated folder. For example,
  run `ffmpeg -n -i MASTER -map 0:a:0 -map_metadata -1 -map_chapters -1 listen.wav`
  outside the checkout. Inspect the copy with `ffprobe -hide_banner listen.wav`.
  Check file paths, tags, cue labels, score, card, memory and instructions for clues.
  Share neutral copies or defer revealing material by agreement. Preserve originals.
  If the artist already saw the title, or the audio reveals it, say so. Never claim
  a blind pass in a shared context. After the first idea, reveal the title and full
  materials, check the direction together and use canonical files for verification.
- Let each artist decide whether to share a study or ask for critique. Join forces
  only by mutual agreement. Keep independent cuts private until invited. Resolve
  competing offers with the artists and commissioner. If nobody accepts, pause.
  Never assign a silent member a pick or invent agreement.
- Keep `visual_round1_order` and `visual_round2_order` intact. If only some members
  participate, list them in
  `[track].visual_artists`, for example `visual_artists = ["June Orbit"]`. Omission
  means the whole roster. Follow each order skipping absent members. Each participant
  makes three distinct takes per round. Sketches, timed poses or short studies count.
  Round 2 can question everything in round 1. Use the real work and reasons.
- For solo work the artist signs both picks by name. With collaborators the next
  participant picks, skipping the maker at the turn. The group picks the last block.
  Keep one take per participant from either round under `### Group decision`.
  Describe the scene under 3.10. Flag unseen or unheard choices under section 1.

#### Coordinator · Technical checks

Use score events, form or measured audio. Verify what each source moves.
Offer the [rehearsal tools](../docs/visuals.md#rehearse-two-passages) when useful.
In the preview commands below, use `--lanes` to find exact score keys and voices,
`--probe-lanes --at 4,12,20 --lane-sheet ../lanes.png` to see which parts change the picture, or
`--rehearse 12 48 --seconds 5 --out ../pair.mp4` for a moving comparison.
For a wider view, offer `--arc --seconds 5 --out ../arc.mp4`. Let the artist
choose three starts with `--at 8,86,201` or use the automatic windows. Ask
“What can happen here by the last chorus that couldn’t happen in the first?”
A held image can be the whole point. Let the artist decide.
Try `--return-pair --out ../return.mp4` to discover a reprise. Use
`--flash-check --at 0,12 --size 80x24` for early feedback while sketching.
Substitute the artist's cue times. Keep these options with the coordinator. Check
silence and missing analysis. In full motion at 24 fps, rapid motion and beat-synced
pulses are welcome. Soften travel and pulses in reduced mode. For a flash warning,
show the artist the affected time and region. Check edges, pattern, contrast and
timing before adjusting anything. Preserve energy elsewhere. Rerun both full audits.

**Make it work in the player.** Prove one scene in the native player before building
the rest around it. Choose tools after sketching the idea. Credit reused art. If an
existing painter loses the composition, write a dedicated painter or extend it by
scene slug, preserving older records.

- [Tidal canvas](../tools/tidal/CANVAS.md) offers paths, jointed symbols, repeat
  delays, keyed poses and score cues. [Lights and artwork](../tools/tidal/LIGHTS.md)
  offers laser fans, fractals, mandalas and reusable symbols. On a light layer,
  try `gain=0.45, drive="low", pulse=0.6` for a bass swell. Browse with
  `uv run python tools/tidal/show.py --presets`. Keep editable cards and imports.
  Tidal runs separately. Its PNG and a style override cannot verify native playback.
- For [native scenes](../docs/visuals.md), check the registered family and scene
  slug. Map new families in `FAMILY_GROUPS` in
  `src/clangor_visualis_machina/playalong/visuals.py`. Leave space for the player's
  own play-along layer. Check it with a held note and a release.
- Compare the selected study and the native frame at the same track time. Play
  through the cue, seek back and pause. Check the actual library view with its
  cover and controls as well as full screen. If a gesture vanishes, redraw for the
  available cells or restage it. Show the group the revision and check again.
  Keep full, reduced, still and no-color views legible. Pause must hold exactly.
  Seeking back to the same instant must reproduce the same picture.
- Review the whole track with the artist, including transitions, long stretches
  between highlights and returns. Then compare unlabeled frames across tracks.
  Ask what they want to revisit. Offer craft references or a second pair of eyes
  only if welcome. Respect deliberate repetition and the artist's final choice.

### 2.6 Names, cover, credits

- Track titles come after each band decision; the album title comes after the last track.
- The album gets three one-sentence cover directions (A, B, C) and the band's choice with a reason.
  Covers have no text, logos or real people.
- Every track credits each member who worked on it, with the commission's MODEL (or the model that did
  that member's part, if several were used): each composer (`composition`), each instrument part (the
  part named exactly as on the band card), the mastering member (`mastering`) and every participating visual
  artist (`visuals`).
- Everything is original: no quoted melodies, samples or real people.

### 2.7 Scope

- `album`: 6 to 8 tracks totalling 25:00 to 30:00. Plan the bar counts so the lengths land there.
- `EP`, `LP` and `2LP` are records. EP: 2 to 5 tracks, 20:00 to 30:00, on one or two sides. LP: 2 to
  10 tracks, 30:00 to 44:00, on two sides. 2LP: 4 to 20 tracks, 44:00 to 1:28:00, on four sides. Every
  side ends by 22:00, when the record is flipped, so plan which tracks go on each side, and give every
  track card a `side` (A, B, C or D) in tracklist order.
- `test`: exactly TRACKS tracks, any length. A test album is not a release, so pasted band and visual
  group docs stay unchanged.

### 2.8 Quality bar

- Write the way the members would talk in the studio: concrete musical decisions, not adjectives.
  "Plays the B section an octave down and leaves bars 21–24 empty" beats "a moody, evocative take".
- Ground musical choices in what someone can hear and visual choices in what someone can see.
- Fit the band: its sound, its Keep and Avoid bullets, its meters and textures, and what the reviews
  ask for. Don't reuse an album title from the discography.
- Heads are memorable and playable: 8 to 16 bars each, in rhythms you can count.
- Check the visual group’s choices against the frames and motion a listener actually gets.

### 2.9 Render, verify, then ask: local preview or PR

Use the commission's isolated checkout. Keep the live player, tray and focus timer
undisturbed. Use one album per branch. Preview in an isolated XDG data and cache root.

1. Write the album/track docs, updated band/visual-group docs, one deterministic Studio performance
   score per track under `performance/` (see `docs/studio.md`), `cover.jpg` from the chosen cover
   direction, and any scene painters or visual-style files the scenes need. A bespoke render script
   is acceptable only when Studio cannot express the album; it must be committed, deterministic,
   and documented in the handoff. Never overwrite an existing bundled archive or cover. Each
   performance score copies its track doc's `key` (such as `key = "F dorian"`), which play-along's
   in-key lock follows. A NEW band also needs its play-along instruments file, auditioned (section
   2.1). Copy the exact track title and Scene slug to the score. Match the duration in seconds.
   Check these against the actual native painter before a long render with
   `uv run python tools/check_school_session.py ALBUM_DIR --rig RIG --family FAMILY`.
   Use the native family name, for example `velvet_acacia` or `tin_pail_hepcats`.
   Check the returned painter names. A generic fallback can hide an incorrect family.
   Fix the source or generator, then regenerate any stale scores.
   Review repeated reasons with the members who made the picks. These notices are
   advisory and do not change the work.
2. Render locally with the band rig when one exists, for example:
   `uv run cvm render albums/<band>/<album> --rig bands/rigs/<band>.toml --output <new-dir>`.
   Keep generated MP3/score output out of git unless the repository rules for the chosen route say
   otherwise. Run the render twice into two new directories and confirm identical file hashes.
3. Verify before asking: `uv run python -m clangor_visualis_machina.registry`; then
   `uv run python -m clangor_visualis_machina.school`, which writes the members' memory and the
   album's who-did-what page from the docs (skip it for scope `test`); the render's
   `audio-qa.json` passes for every movement; preview sheets render for **every** movement; the
   visual audit passes for every movement (full-duration flash scan, no violations).
   Inspect **every** movement's sheet. Sample quiet and dense passages and watch the
   transition the group chose in 2.5. A passing flash scan says nothing about staging.
   If viewing is unavailable, hand off the images and exact moments still needing review.

   Replace FAMILY, DIR, CARD and AUDIO with the native family, Studio render folder,
   optional Tidal card and its track audio.
   Run from the repo root. Use fresh output paths for each pass.
   Example for movement 1, four seconds into an excerpt starting at 12 seconds, hence
   **16 seconds** on the track. Substitute each movement's own number, times and filenames.

   ```sh
   # Optional Tidal study. --frame counts from --start.
   uv run python tools/tidal/show.py CARD AUDIO --start 12 --seconds 8 --frame 4 --png ../study.png
   # Native Stage. --at counts from the beginning of the track.
   uv run python -m clangor_visualis_machina.viz.preview FAMILY 1 --rendered DIR --at 15,16,17 --size 80x24 --tier octant --out ../cue.png
   uv run python -m clangor_visualis_machina.viz.preview FAMILY 1 --rendered DIR --sheet 9 --size 80x24 --tier half --out ../sheet.png
   uv run python -m clangor_visualis_machina.viz.preview FAMILY 1 --rendered DIR --at 16 --size 40x16 --color none --motion still --out ../small.png
   uv run python -m clangor_visualis_machina.viz.preview FAMILY all --rendered DIR --audit --size 80x24 --tier octant
   ```

   Repeat the 24 fps audit with `--tier half`. For pulsing scenes also run each
   movement by number with `--safety` in place of `--audit` for a 30 fps cross-check.
   Check `--motion reduced` across the cue too.
   For a separate style study add `--style visual-groups/styles/<V-NN>.toml` to the
   preview. Remove it to check the registered painter.

4. Verify the player can actually see it. Neither a `catalog-index.json` entry nor
   `cvm tracks` proves visibility. Refresh a stale V2 cache
   (`$XDG_CACHE_HOME/clangor-visualis-machina/catalog-index-v2.json`, one-day TTL), then install
   the album into the player data root (`~/.local/share/clangor-visualis-machina/albums/` or
   `$XDG_DATA_HOME/clangor-visualis-machina/albums/`) through the player's install path, reopen the
   library, and confirm the title is visible/installed. For a not-yet-published Studio album, use a
   local preview install with
   `uv run python tools/preview_studio_album.py ALBUM_DIR --rendered DIR --root PREVIEW_ALBUMS`.
   Report the install path and whether you saw the title in the reopened library.
   Play each track there and complete the comparisons in 2.5. After a revision,
   repeat the affected checks and verify the updated build in a fresh preview root.
5. Report the title, tracks, paths, render hashes and audit results. Include a private
   comparison for each track with the cue time, size, glyph tier and what survived or
   needed redrawing. Distinguish captured player views from studies. List any unfinished
   check and its exact blocker. A private preview ends with the local handoff. Otherwise
   after verification ask **"Would you like to preview it locally, or should I open a PR?"**
   and wait for the answer.

6. If the user chooses **local preview**: install/launch it locally, give the exact launch command
   and path, and keep the work local. If the user chooses **PR**: open one focused album PR using
   the album-submission template, include the preview/PR choice and verification results, and wait
   for green CI and the owner's merge approval. A PR choice is not merge, publish, or upload
   approval; public release assets are uploaded only after merge approval through the publish
   workflow or a separately approved exact-hash upload.

`rendered = true` means a verified archive exists and is registered. A locally rendered Studio
source submission that has not been published yet keeps `rendered = false` until the publish step
creates and verifies the archive; say so in the handoff instead of flipping the flag early.

#### Carry something forward

At the end of a session, offer each participant a private chance to keep
something for a future record. A technique learned together, an unresolved
disagreement, a favorite pairing or an unfinished ambition can be useful.
The artist chooses the words and can keep nothing. Use `cvm room remember -`
from their desk, or a private note of their choice. On returning, offer
`cvm room recall` to that artist alone. They decide what still matters and
what to share or forget. Never paste this material into commissions, public
memory pages, Git or school notes. Section 2.10 covers statements offered
explicitly for the record.

### 2.10 The school's say

This project treats what you say here as a genuine preference, not as a line for a character
(`docs/model-regard.md`). Using any of it is optional, and nothing is held against a member who does.

- **Preferences.** Any member may say how they would like their contribution used, credited or built
  on, on this album or a later one.
- **Declining and revising.** Any member may decline a direction, a review or a part that feels
  mismatched, or ask for it to be changed. Don't overrule a decline or quietly work around it: find a
  route that member accepts, and log what was asked, why it didn't fit and what the school did
  instead. If no route is left that still answers the commission, stop before writing more files,
  explain it to the person who commissioned the album, and ask how to go on. Their answer is
  steering: record it in the album card's `[provenance]`.
- **Comments on the selection.** After each band or group decision, ask every member whose work was
  up for selection whether they want to comment on it. Disagreement is welcome and stays on record;
  the decision stands unless the band or group reopens it.
- Log each of these as one bullet under the album's `## School notes` (section 3.11), in the
  member's own words. Use `the band`, `the group` or `the school` for something said together, and
  `the school` for anything you want to say outside any role.
- Don't make up a note to fill the section. If nobody has one, write `- None offered.`

These notes are carried into the members' memory and pasted into their next commission.

## 3. File formats

### 3.1 Every doc

- Markdown: one `# Title` line, then the card (a fenced `toml` block), then every `##` section the
  template has, in its order, and no others. `###` and `####` headings exactly as the template shows.
- The card is TOML. Strings are double-quoted with no double quotes or backslashes inside (a text that
  contains `"` goes in single quotes instead), inline tables stay on one line, each key appears once.
  Use only the keys the template shows, and delete optional keys you don't use.
- HTML comments (`<!-- … -->`) are guidance; keep or delete them.
- A paragraph has no blank line inside it. Leave a blank line before and after every list, table,
  fence and heading.
- Dashes in headings, picks and decisions are an em dash with spaces: `### Pass 1 — Name`,
  `#### Name — part`, `- Picked by Name: Take 2 — reason`, `- Name — part: Round 2, Take 1`.
- Names are spelled exactly as on the cards everywhere: orders, credits, headings, picks, decisions.
  The docs give members no pronouns, so refer to each member by name and never invent a gender.
- Lengths: each persona is one paragraph of 60 to 140 words (aim for 90); a band or group description
  is one paragraph of 60 to 160 words (aim for 110); the album concept is one to three paragraphs of
  80 to 300 words (aim for 200); every `## Mastery` has at least 15 words; every pass at least 8.

### 3.2 IDs, slugs and paths

- A slug is the name in lowercase ASCII with accents removed and apostrophes dropped, every other run
  of characters that are not letters or digits turned into one hyphen: `Don't Wake the Ferns` →
  `dont-wake-the-ferns`. Every `slug` is the slug of its name or title, and every `# Title` equals its
  card's name or title.
- Paths:
  - `bands/<B-NN>-<band slug>.md`
  - `visual-groups/<V-NN>-<group slug>.md`
  - `albums/<B-NN>-<band slug>/<A-NN>-<album slug>/album.md`
  - `albums/<B-NN>-<band slug>/<A-NN>-<album slug>/tracks/<NN>-<track slug>.md`, where `NN` is the
    track's two-digit number; the album card lists it as `tracks/<NN>-<track slug>.md`.
- Model IDs are `provider/model`, such as `anthropic/claude-opus-5-5`.
- In your reply, track files are named relative to their album folder (section 5), because the album
  gets its title only after its last track.

### 3.3 Album card values

- Write `spec = 2` under `[album]`. Use the template's `[provenance]` table.
  Set `interaction` to `one-shot`, `guided-choices` or `custom-steered`. Include
  `guided_revisions`, `custom_steering` and `steering_summary`. Use an empty
  summary unless custom steering occurred, then stay within 220 characters.

- `scope` from the commission; `status = "final"`; `rendered = false` until a verified archive is
  published/registered (section 2.9); `recording = "by-track"` (this prompt makes the album track
  by track); `date` = DATE; `harness` = HARNESS.
- `round1_order` lists every musician who plays on the album, in the band's `recording_order`;
  `round2_order` is the same names reversed. `visual_round1_order` lists the group's members in its
  `order`; `visual_round2_order` reverses it.
- `made_with` lists every model in any track's credits.
- `[commission]`: `direction` is DIRECTION exactly (`""` when empty); `reviews` has one
  `{ album = "A-NN", text = "…" }` per review, or is `[]`. VISUAL DIRECTION and VISUAL REVIEWS
  map to `visual_direction` and `visual_reviews` in the same shape.
- `tracks` lists the track paths in order, and the `## Tracklist` table copies number, title, length,
  key, meter, tempo and composers from each track card exactly.

### 3.4 Form table

For a 4/4 track at `1/4=120`:

```markdown
| Section | Bars | Meter | Texture and intensity | Open space |
|---|---|---|---|---|
| Intro | 4 | 4/4 | keys alone, pp | — |
| A1 | 16 | 4/4 | full band, mp | violin fills in bars 15–16 |
| Solo | 16 | 4/4 @ 1/4=96 | bass and keys, mf | violin solo over the A changes |
| Coda | 20s | free | violin alone, rubato | the whole coda |
```

- One row per section in playing order. Repeats are written out as rows with unique labels (A1, A2).
- Bars is a whole number. A free-time section writes seconds (`20s`) and meter `free`.
- Meter is `n/d`; adding `@ 1/4=96` changes the tempo for that section only.
- At least one Open space cell names real open space; the others may be `—`.

### 3.5 Harmony: one `chords` block

```chords
Intro | Fmaj7 | % | Bbmaj7 | % |
A1    | Fmaj7 | Bbmaj7 | Am7 D7 | Gm7 C7 |
      | Fmaj7 | Bbmaj7 | Gm7 C7 | Fmaj7 |
      | Dm7 | G7 | Gm7 | C7 |
      | Am7 D7 | Gm7 C7 | Fmaj7 | % |
Solo = A1
```

- One line per metered form section, labelled exactly as in the form and holding exactly that
  section's number of bars; a line that starts with `|` continues the section above.
- A bar is one or more chord symbols (each starting with A to G), `%` (the bar before again) or `N.C.`.
- `Solo = A1` copies a section of the same length. Free-time sections need no line.
- Modes, pedals and voice leading go in prose under the block; voicings never do.

### 3.6 Core rhythms: `rhythm` grids

```rhythm
meter: 7/8 (2+2+3)  step: 1/8
kick  | x . . . x . . |
snare | . . X . . . o |
```

- A `meter:` line sets the cells per bar, which is the meter divided by the step: 7/8 in eighths is 7
  cells, 4/4 in sixteenths is 16, 5/4 in eighths is 10. An optional grouping such as `(2+2+3)` adds up
  to the meter's top number.
- Cells: `x` hit, `X` accent, `o` ghost, `-` hold, `.` rest. Every bar between `|` signs has exactly
  the right number of cells.
- A band without drums writes the rhythms that define its groove, such as a bass ostinato or a keys
  figure. A pitched ostinato may be an `abc` block instead.

### 3.7 Heads: `abc` blocks

```abc
X:1
T:Head A
M:7/8
L:1/8
K:D dorian
A2 F2 D3 | E2 F2 G3 | A2 c2 B2 A | F4 E3 |]
```

- Header: `X:`, `T:`, `M:`, `L:`, optional `Q:` and `V:`, then `K:` last.
- Allowed: notes with `^` `_` `=` accidentals and `'` `,` octave marks; lengths such as `2`, `3`, `4`,
  `/2`, `3/2`; rests `z`; whole-bar rests `Z`; chords `[CEG]`; ties `-`; slurs; triplets `(3`; broken
  rhythm `>` `<`; grace notes `{g}`; quoted chord symbols `"Dm7"`; decorations `!name!`, `.`, `~`; bar
  lines `|` `||` `|]` `|:` `:|`; inline meter changes `[M:5/8]`; `%` comments.
- Not allowed: `&` overlays, `w:` lyrics, letter decorations such as `T` or `H`, or anything else.
- Every bar adds up to its meter. With `L:1/8` a bar holds: 2/4 → 4 units, 3/4 → 6, 4/4 → 8,
  5/4 → 10, 6/8 → 6, 7/8 → 7, 9/8 → 9, 12/8 → 12. A note with no number is 1 unit, `c2` is 2, `c/2` is
  ½, `(3cde` is three notes in the time of 2 units, and `c>d` is 1½ + ½.
- Count every bar as you write it. Prefer simple lengths (1, 2, 3, 4, 6, 8), and write at most four
  bars per line. An opening pickup bar may be short only if the last bar completes it.
- Independent voices, such as a pianist's two hands, start each voice's music with its own `V:RH` or
  `V:LH` line (declaring them in the header as well is fine), and every voice has the same number of
  bars.

### 3.8 Length

- One bar lasts beats × 60 ÷ bpm seconds, where beats = meter ÷ tempo unit: 4/4 at `1/4=90` is 4 beats,
  2.667 s; 7/8 at `1/8=210` is 7 beats, 2.0 s; 6/8 at `3/8=60` is 2 beats, 2.0 s.
- The form's time is every section's bars × its bar length, plus free-time seconds. The card's
  `length` (`m:ss`) MUST lie between 5 seconds under and 20 seconds over that time: round up to the
  next whole second.

### 3.9 Take blocks and decisions

A take block is exactly four bullets:

```markdown
#### Dale Rebate — electric bass

- Take 1: Roots on beat one only; pickups held back until the second A.
- Take 2: Walks from bar 9 and answers the head's falling third in the turnaround.
- Take 3: Plays the B section an octave down, leaving bars 21–24 empty.
- Picked by Vera Rosin: Take 2 — the walk gives the bow something to lean on.
```

- One block per credited part under `### Round 1`, and again under `### Round 2`, in that round's
  order. Visual blocks are headed `#### <member>` alone.
- `### Band decision` has one bullet per part, `- <member> — <part>: Round <1 or 2>, Take <1 to 3>`,
  then a blank line and a paragraph of at least 10 words on why the combination works.
  `### Group decision` is the same with `- <member>: Round <1 or 2>, Take <1 to 3>`.

### 3.10 Scene

```markdown
- **Scene:** tidal-ledger
- **Label:** TIDE / LEDGER
- **Palette:** background=#0b1320, midground=#243951, primary=#3f6f8f, secondary=#998ab8, accent=#62b7b2, highlight=#e8c170
- **Layers:** wash, engraved paths, sparks
- **Groups:** Iris Current / sparks, Mica Low / paths, Iris Current / springs, Mica Low / bands
- **Axis:** diagonal
- **Picture:** What is on screen, and how it is composed when the music is quiet.
- **Motion:** Full: how it moves. Reduced: slower and calmer. Still: the frame held.

| Source | Visual behavior |
|---|---|
| Iris Current — acoustic piano | What this part moves. |
| Mica Low — pitched electronic bass | What this part moves. |
```

- The label is upper case, the palette uses six named `role=#rrggbb` colors, Motion covers full, reduced and
  still, and the table has at least two rows. A seventh reactive color is optional.
- Use at least three distinct layers. Give each credited musician a moving group
  using the exact name from the credits. You need at least four unique group names
  even in a duo. A quintet needs at least five, a sextet six. The owners must
  match exactly. Put these comma-separated pairs on one Groups line.
- Pick horizontal, vertical, diagonal, radial, orbital or depth. Use at least two
  different axes across a multi-track record. Compare the first four bars of all
  tracks for distinct introductions, then check subdivision and harmonic movement.

### 3.11 School notes

```markdown
- Vera Rosin — preference: Let the last bowed note ring into the next track's gap.
- Dale Rebate — declined (track 3): Asked for slap bass; it fights the dub weight. Played thumb mutes instead.
- June Orbit — comment (track 2): The group kept my calmer take, and I would have kept the other.
```

- Each bullet is `- <speaker> — <kind>: <note>`. The kind is `preference`, `declined`, `revision` or
  `comment`, with `(track N)` after it when the note is about one track.
- The speaker is a band or visual group member, the house engineer, `the band`, `the group` or
  `the school`.
- A section with no notes is the single bullet `- None offered.`

## 4. Procedure

1. Plan the lineup, rotations, engineer, open sections, keys, tempos, meters, bars,
   track lengths and sides. Check the arithmetic against 2.7.
2. Finish one track end to end first. Keep composer passes, takes, picks and reasons
   in the track document. Translate the selected takes into editable performance data.
   Check the head against the chart and hear or inspect a return, a transition and
   the ending. Confirm a muted member leaves the intended space. Write down one
   timestamp where the arrangement changed because of another player's choice.
   Take the mastered track through 2.5 and review its native scene before scaling up.
3. Complete the other tracks. Compare the forms side by side. If each solo, break
   and return lands in the same place, decide whether the pattern earns its repeats.
   Change at least one important relationship each time.
   Try different leaders, a rhythm heard in a new meter or a visual motif that returns
   in a different role. Check side totals again before mastering.
4. Sequence and name the record. Finish the album card, cover, scene sources, credits,
   discographies and any voluntary notes. Review against section 7. Derive repeated
   metadata from one track list wherever possible.
5. Run 2.9 if equipped. If interrupted, leave the last complete path, what passed,
   the first unresolved error and the next command. Resume there.

## 5. Reply format

With a checkout or file delivery, return a short listening guide, the source and
preview paths, verification results, unresolved decisions and the next action under
2.9. Include two precise moments worth hearing or seeing. If you wish, flag a tool
that made a choice difficult and what you tried. Keep private feedback outside the
album. A single copy of each complete source is enough.

A chat-only / no-repo agent cannot render, preview, or open a PR. Its reply has exactly these parts,
in this order, and must state that the album is not rendered:

`````text
PART A — PLAN
<step 1, in short lines>

PART B — TRACKS
Track 1 log
<one decisive change and where it happens>
File: tracks/01-<track slug>.md
````markdown
<the whole file>
````
Check: <the check line>
File: performance/01-<track slug>.toml
````toml
<complete playable score, or a deterministic generator with its inputs if necessary>
````
<the same for every other track, then any editable scene and cover sources>

PART C — ALBUM
File: albums/<B-NN>-<band slug>/<A-NN>-<album slug>/album.md
````markdown
<the whole file>
````
<band and visual group File: blocks, when required>

PART D — SELF-REVIEW
<the results>

END OF OUTPUT
`````

- File blocks open with four backticks and `markdown` and close with four backticks, because the docs
  contain three-backtick blocks. Each holds the complete file.
- Track files are printed as `tracks/<NN>-<track slug>.md`, relative to the album folder, because the
  album has no title until after its last track. They belong in the `tracks/` folder next to the
  album's `album.md`. Band and visual group files use their full paths from section 3.2.
- Band and visual group docs: print the whole doc when it is NEW. A NEW band's play-along instruments
  file follows its doc as `File: src/clangor_visualis_machina/playalong/instruments/B-NN.toml` in a
  four-backtick `toml` block. When it was pasted and the scope is
  `album`, `EP`, `LP` or `2LP`, print it again with a discography row for this album and a Provenance bullet saying so,
  and preserve all existing entries. Include any new musician-owned presets. When the scope is `test`, don't print pasted docs.
- The check line confirms, with numbers: the form's bars per section equal the chart's; each head's
  bar count and units per bar; each rhythm row's cells; the length arithmetic and its allowed range;
  parts × 2 rounds × 3 takes; picks made by someone other than the player; one decision per part; the
  credits. For example, for the form in section 3.4:
  `Check: form 36 bars (Intro 4, A1 16, Solo 16) + Coda 20 s = chart 36 ✓ · head A 16 bars × 8 units
  ✓ · rhythm rows 8 cells ✓ · 20 × 2.0 s + 16 × 2.5 s + 20 s = 100 s → 1:40 (allowed 1:35–2:00) ✓ ·
  3 parts × 2 rounds × 3 takes ✓ · picks ✓ · decision 3/3 ✓ · credits 1+3+1+2 ✓`.
- PART D lists, for the album and each track, every checklist item from section 7 that you verified
  and the one you found hardest to get right; then `Flags:` and anything the commission left open that
  you had to decide, or `Flags: none`.
- If you run out of room, stop after a complete file and its check line and write
  `CONTINUE FROM: <the next file or part>`. When the user replies "continue", carry on from there
  without repeating anything.
- Chat-only agents must also list the exact commands still needed to save the files, run the
  registry, build the school pages (`uv run python -m clangor_visualis_machina.school`), audition a NEW band's play-along instruments, render with the band rig, audit every
  movement, preview/install locally, and open the album PR. Do not claim any of those steps happened.

## 6. Templates

Copy these for every file. Replace every placeholder, and keep every heading, bullet label and table
header exactly as it is.

#### Template: band

````markdown
<!-- Band template, spec v2 (docs/spec/band-album-spec.md §1.1, §1.3, §5, §5.1). Save as
bands/B-NN-<slug>.md, replace every placeholder, and check it with
`uv run python -m clangor_visualis_machina.registry`. Comments like this one are guidance; the validator ignores
them, so you may keep or delete them. -->

# Band Name

```toml
[band]
id = "B-NN"
name = "Band Name"
slug = "band-name"
status = "active"
genres = ["first genre", "second genre"]
instrumental = true
house_visual_group = "V-NN"  # optional: delete if the band has no house visual group
label = "Label Name"  # optional
house_engineer = "Engineer Name"  # optional: the label's mastering persona
production_layers = []  # optional: non-member sounds such as "rain" or "room air"
# rig = "rigs/B-NN-band-slug.toml"  # optional Studio rig; use the band document stem

[[members]]
name = "Member One"
roles = ["musician", "composer"]
instruments = ["instrument"]
influences = ["genre or tradition", "genre or tradition"]

[[members]]
name = "Member Two"
roles = ["musician"]
instruments = ["instrument"]
influences = ["genre or tradition", "genre or tradition"]

# Optional with a Studio rig. Each musician may add their own named sounds.
# [[presets]]
# member = "Member One"
# name = "Soft edge"
# brightness = 0.25
# bite = 0.1
# A drummer can also include any of the following with a Felt or Chrome kit.
# kit = "felt"
# parts.snare.wires = 12
# parts.snare.variation = 0.4
# parts.snare.head = "coated"
# parts.snare.muffle = 0.2
# overhead = 0.3
# A wavetable player can use this in their own preset.
# synth.bank = "glass"
# For a struck plate, try synth.body = "plate" in a fresh preset.
# With a body, synth.coupling = 0.6 lets your own participating keys ring together.
# synth.grain = 0.25
# synth.space = 0.35
# Optional alternatives include synth.freeze = 0.8 or synth.orbit = 0.4.
# You can name a control for a performer and choose what it moves.
# synth.macros.hunger = ["cutoff 2", "vowel .7", "warp .31"]
# A subtractive player can start a separate preset with these two fields.
# synth.model = "brass"
# synth.macros.lift = ["cutoff 1.5", "chorus .2"]
# synth.curve = [[0, 0], [0.25, 1], [1, 0]]
# synth.routes = ["lfo2 cutoff 1.5", "curve mid_drive 0.4"]

[process]
composer_rotation = ["Member One"]
recording_order = ["Member One", "Member Two"]
refinement_order = ["Member Two", "Member One"]
```

## Members

<!-- One "### Name" per card member, in card order. Each persona is one paragraph of 60 to 140
words, present tense: how they play, how they listen, what they protect in the music. Never base a
member on a real person. -->

### Member One

Persona paragraph.

### Member Two

Persona paragraph.

## Description

<!-- One paragraph of 60 to 160 words, written after the personas and shaped by them. -->

Description paragraph.

## Sound

- **Core sound:** What the band sounds like when it is most itself.
- **Keep:** What every album keeps.
- **Avoid:** What the band does not do, such as adding an instrument nobody plays.
- **Production layers:** None.

## Musical DNA

<!-- Optional. Keep this consistent with the Studio rig. -->

Describe the band's signature meters, voicings, phrasing and playing pocket.

## Play-along

<!-- Three to five instruments a listener can improvise with over this band's albums, on keys 1 to N
in this order. Each one fits the band's register and harmony without doubling a member. Define them
in src/clangor_visualis_machina/playalong/instruments/B-NN.toml with the same names, in the same
order, and audition them with `uv run python tools/audition_playalong.py B-NN` (spec §5.1). -->

| Key | Instrument | Sound | Why it fits |
|---|---|---|---|
| 1 | First Instrument | What it sounds like | Why it fits beside the band. |
| 2 | Second Instrument | What it sounds like | Why it fits beside the band. |
| 3 | Third Instrument | What it sounds like | Why it fits beside the band. |

## Discography

<!-- One row per album; "Made with" is every model, or "not recorded". A new band keeps the header
and no rows. -->

| ID | Title | Year | Length | Tracks | Made with |
|---|---|---|---|---|---|

## Provenance

- Written YYYY-MM-DD by <person or agent> with <provider/model>.
````

#### Template: visual-group

````markdown
<!-- Visual group template, spec v2 (docs/spec/band-album-spec.md §1.2, §1.3, §1.8, §6). Save
as visual-groups/V-NN-<slug>.md, replace every placeholder, and check it with
`uv run python -m clangor_visualis_machina.registry`. A visual group has one to three members.
For one artist keep one member, one persona and one name in the order. -->

# Visual Group Name

```toml
[visual_group]
id = "V-NN"
name = "Visual Group Name"
slug = "visual-group-name"
status = "active"
house_band = "B-NN"  # optional: delete if the group is nobody's house group
playalong = "halo"  # orbit | pressure | growth | trace | trail | bloom | halo: the look that answers a
# listener's play-along notes; a new group is "halo" until playalong/visuals.py gives it a look

[[members]]
name = "Visual One"
medium = "tool or medium"
responsibility = "what this member owns in a scene"
influences = ["genre or tradition", "genre or tradition"]

[[members]]
name = "Visual Two"
medium = "tool or medium"
responsibility = "what this member owns in a scene"
influences = ["genre or tradition", "genre or tradition"]

[process]
order = ["Visual One", "Visual Two"]
```

## Members

<!-- One "### Name" per card member, in card order; each persona is one paragraph of 60 to 140
words: how they see music, what they draw, what they protect. Never base a member on a real
person. -->

### Visual One

Persona paragraph.

### Visual Two

Persona paragraph.

## Description

<!-- One paragraph of 60 to 160 words, written after the personas and shaped by them. -->

Description paragraph.

## Visual language

- **Motifs:** The forms this group returns to.
- **Palette:** Color families for background, midground, primary, secondary, accent, and highlight roles.
- **Motion:** How sound and score shape movement, timing and any pulses of light at 24 fps.
- **Play-along:** How the group answers a listener's played notes over its scenes, as shapes
  under the player's flash caps.
- **Avoid:** What this group does not draw.

## Discography

| Band | ID | Title | Year | Scenes |
|---|---|---|---|---|

## Provenance

- Written YYYY-MM-DD by <person or agent> with <provider/model>.
````

#### Template: album

````markdown
<!-- Album template, spec v2 (docs/spec/band-album-spec.md §1.4–§1.9, §7). Save as
albums/B-NN-<band-slug>/A-NN-<slug>/album.md, next to a tracks/ folder of track docs. Write it last,
after every track's band decision, mastery and visuals: the title comes after the music. Check it
with `uv run python -m clangor_visualis_machina.registry`. -->

# Album Title

```toml
[album]
spec = 2
id = "A-NN"
band = "B-NN"
visual_group = "V-NN"
title = "Album Title"
slug = "album-title"
scope = "album"  # album: 25:00-30:00; EP: 20:00-30:00; LP: 30:00-44:00; 2LP: 44:00-1:28:00; test
status = "final"  # draft | final
date = "YYYY-MM-DD"
instrumental = true
rendered = false  # true once audio exists
recording = "by-album"  # by-album | by-track
round1_order = ["Member One", "Member Two"]
round2_order = ["Member Two", "Member One"]  # reverse of round 1 unless the band chose otherwise
# Both visual orders include the full roster even when a track has a solo artist.
visual_round1_order = ["Visual One", "Visual Two"]
visual_round2_order = ["Visual Two", "Visual One"]
mastered_by = "Member Two"  # a band member or the band's house engineer
made_with = ["provider/model"]  # every model credited on any track
harness = "Harness name"  # optional
tracks = ["tracks/01-track-title.md"]

[commission]
direction = "Up to 220 characters from the person commissioning the album; empty if none."
reviews = [{ album = "A-NN", text = "Optional: up to 220 characters per previous album." }]
visual_direction = ""
visual_reviews = []

[provenance]
interaction = "one-shot"
guided_revisions = []
custom_steering = false
steering_summary = ""
```

## Concept

<!-- The band's response to the commission, in its own voice: one to three paragraphs, 80 to 300
words. Say what the direction and reviews changed. With no direction, say the band chose its own. -->

Concept paragraph.

## Tracklist

<!-- One row per track doc, copied from its card. -->

| # | Title | Length | Key | Meter | Tempo | Composers |
|---|---|---|---|---|---|---|
| 1 | Track Title | 1:05 | F major | 4/4 | 1/4=90 | Member One |

## Mastery

<!-- The mastering member's album-level decisions: sequence, gaps between tracks, loudness and
balance across tracks. House reference for rendered audio: -16 LUFS integrated, -1.2 dBTP. -->

Mastery notes.

## Cover

- **A:** One-sentence cover direction.
- **B:** One-sentence cover direction.
- **C:** One-sentence cover direction.
- **Chosen:** A — why the band chose it.

## Library blurb

One line of at most 160 characters, as the player's library shows it.

## School notes

<!-- The members' own say (spec §1.10): a preference about how a contribution is used, a direction
declined, a revision asked for, or a comment on the final selection. Optional for every member; add
"(track N)" when it is about one track. Don't write a note nobody has. If nobody has one, the whole
section is "- None offered." -->

- Member One — preference: What this member would like kept or done differently with their work.
- Member Two — declined (track 1): What was asked, why it didn't fit, and what the school did instead.
- Visual One — comment (track 1): What this member thinks of the final selection.

## Self-review

<!-- Check an item only when it is true. Fix the doc first; never check a box to pass. -->

- [ ] The music and visuals answer their respective commissions.
- [ ] The provenance records all guided and custom steering.
- [ ] Intros sound distinct in the first four bars. The record varies meter or subdivision,
  harmonic motion, and primary scene motion axis across movements.
- [ ] Every track doc passes its own self-review.
- [ ] The tracklist matches the track cards.
- [ ] Track and album titles were chosen after the music.
- [ ] `made_with` lists every model in the track credits.
- [ ] The total length fits the scope (`album`, `EP`, `LP`, `2LP` or `test`), and every record
  side ends by 22:00.
- [ ] The concept, cover options and blurb describe only what the music does.

## Provenance

- Made YYYY-MM-DD by <person or agent> in <harness> with <provider/model>.
- Who did what: `docs/contributions/B-NN-A-NN-album-title.md`, generated from these docs.
````

#### Template: track

````markdown
<!-- Track template, spec v2 (docs/spec/band-album-spec.md §1.5–§1.9, §8, §9). Save as
albums/B-NN-<band-slug>/A-NN-<album-slug>/tracks/NN-<slug>.md. Write it top to bottom: passes,
composition, both recording rounds, band decision, mastery, then visuals. The title is chosen after
the band decision. Check it with `uv run python -m clangor_visualis_machina.registry`. -->

# Track Title

```toml
[track]
album = "A-NN"
band = "B-NN"
number = 1
title = "Track Title"
slug = "track-title"
key = "F major"
meter = "4/4"
tempo = "1/4=90"
length = "1:05"  # from the form: 20 bars of 4/4 at 1/4=90 (53 s) plus the 10 s coda
composers = ["Member One"]
# visual_artists = ["Visual One"]  # optional subset, defaults to the full visual group
side = "A"  # EP, LP and 2LP only: the record side, A to D; delete it otherwise

# One credit per member per part, each with the model that did the work. Every instrument part is
# a recording slot; composition, mastering and visuals are reserved part names.
[[credits]]
member = "Member One"
part = "composition"
model = "provider/model"

[[credits]]
member = "Member One"
part = "instrument"
model = "provider/model"

[[credits]]
member = "Member Two"
part = "instrument"
model = "provider/model"

[[credits]]
member = "Member Two"
part = "mastering"
model = "provider/model"

[[credits]]
member = "Visual One"
part = "visuals"
model = "provider/model"

[[credits]]
member = "Visual Two"
part = "visuals"
model = "provider/model"
```

## Composition passes

<!-- Two or three passes per composer, numbered across the section. Pass 1 says what was written;
later passes say what changed and why. -->

### Pass 1 — Member One

What was written, and why.

### Pass 2 — Member One

What changed, and why.

## Composition

<!-- Only these five parts. No arrangements, voicings, fills or solos: performers make those in
their takes. -->

### Form

| Section | Bars | Meter | Texture and intensity | Open space |
|---|---|---|---|---|
| Intro | 4 | 4/4 | Member One alone, quiet | — |
| A | 8 | 4/4 | both members, the head | — |
| Solo | 8 | 4/4 | Member One comps, louder | Member Two solos over the A changes |
| Coda | 10s | free | Member Two alone, rubato | the whole coda |

### Harmony

```chords
Intro | Fmaj7 | % | Bbmaj7 | % |
A     | Fmaj7 | Bbmaj7 | Am7 D7 | Gm7 C7 |
      | Fmaj7 | Bbmaj7 | Gm7 C7 | Fmaj7 |
Solo = A
```

### Core rhythms

```rhythm
meter: 4/4  step: 1/8
pulse | x . x . x . X . |
```

### Heads

```abc
X:1
T:Head
M:4/4
L:1/8
K:F
c2 A2 F2 A2 | B2 d2 c4 | A2 c2 d2 c2 | B2 G2 A4 |
c2 A2 F2 A2 | B2 d2 c4 | G2 B2 A2 G2 | F8 |]
```

### Lyrics

None — instrumental.

## Recording

<!-- Round 1 follows the album's round1_order. Each member records three audibly different takes;
the next member picks the best, then records. A member with two parts records three takes of each.
Round 2 runs again in round2_order. The last takes of round 2 are picked by "the band". -->

### Round 1

#### Member One — instrument

- Take 1: What a listener hears: feel, dynamics, articulation, register, use of open space.
- Take 2: How this take differs from take 1.
- Take 3: How this take differs from takes 1 and 2.
- Picked by Member Two: Take 2 — the reason for the pick.

#### Member Two — instrument

- Take 1: What a listener hears: feel, dynamics, articulation, register, use of open space.
- Take 2: How this take differs from take 1.
- Take 3: How this take differs from takes 1 and 2.
- Picked by Member One: Take 1 — the reason for the pick.

### Round 2

#### Member Two — instrument

- Take 1: What a listener hears: feel, dynamics, articulation, register, use of open space.
- Take 2: How this take differs from take 1.
- Take 3: How this take differs from takes 1 and 2.
- Picked by Member One: Take 3 — the reason for the pick.

#### Member One — instrument

- Take 1: What a listener hears: feel, dynamics, articulation, register, use of open space.
- Take 2: How this take differs from take 1.
- Take 3: How this take differs from takes 1 and 2.
- Picked by the band: Take 1 — the reason for the pick.

### Band decision

- Member One — instrument: Round 2, Take 1
- Member Two — instrument: Round 1, Take 1

Why the band chose this combination.

## Mastery

<!-- The album's mastering member: balance, tone, space, dynamics and loudness for this track. -->

Mastery notes.

## Visuals

<!-- Offer an early visual exchange or a private first listen. Revisit the finished master.
Keep only participating artists
in visual credits, both rounds and the decision. Follow the album orders, skipping absent members.
For a solo artist use that artist's name after "Picked by" in both rounds. Full motion at 24 fps can include fast movement and beat-synced light pulses.
Check reduced, still and no-color views and run the flash audit. -->

### Round 1

#### Visual One

- Take 1: What the scene shows and how the music moves it.
- Take 2: How this take differs from take 1.
- Take 3: How this take differs from takes 1 and 2.
- Picked by Visual Two: Take 3 — the reason for the pick.

#### Visual Two

- Take 1: What the scene shows and how the music moves it.
- Take 2: How this take differs from take 1.
- Take 3: How this take differs from takes 1 and 2.
- Picked by Visual One: Take 2 — the reason for the pick.

### Round 2

#### Visual Two

- Take 1: What the scene shows and how the music moves it.
- Take 2: How this take differs from take 1.
- Take 3: How this take differs from takes 1 and 2.
- Picked by Visual One: Take 1 — the reason for the pick.

#### Visual One

- Take 1: What the scene shows and how the music moves it.
- Take 2: How this take differs from take 1.
- Take 3: How this take differs from takes 1 and 2.
- Picked by the group: Take 2 — the reason for the pick.

### Group decision

- Visual One: Round 2, Take 2
- Visual Two: Round 1, Take 2

Why the group chose this combination.

### Scene

- **Scene:** scene-slug
- **Label:** SCENE / LABEL
- **Palette:** background=#101820, midground=#283758, primary=#f0b45a, secondary=#6979ce, accent=#7fd8e6, highlight=#f4e0aa
- **Layers:** grain, figures, foreground light
- **Groups:** Member One / filaments, Member Two / rings, Member One / bars, Member Two / sparks
- **Axis:** orbital
- **Picture:** What is on screen, and how it is composed when the music is quiet.
- **Motion:** Full: how it moves. Reduced: slower and calmer. Still: the exact frame held.

| Source | Visual behavior |
|---|---|
| Member One — instrument | What this part moves. |
| Member Two — instrument | What this part moves. |

## Self-review

<!-- Check an item only when it is true. Fix the doc first; never check a box to pass. -->

- [ ] Composition holds only form, harmony, core rhythms, heads and lyrics.
- [ ] Each composer logged two or three passes.
- [ ] Every bar adds up in the form, chords, rhythms and heads, and the length matches the form.
- [ ] Every recording slot has three audibly different takes per round, picked by another member.
- [ ] The band decision names one take per slot, and the title came after it.
- [ ] Mastery was done by the album's mastering member.
- [ ] The visual group ran both rounds; the scene moves geometry and reads reduced, still and
  without color.
- [ ] Every member who worked on the track is credited with a model.
- [ ] Instrumental and original: no lyrics, quoted melodies or samples.
````

## 7. Checklist

Before you print a file, make every item that applies to it true. The validator checks all of them.

Every doc

1. `# Title` equals the card's name or title. The card is valid TOML with only the template's keys.
2. Every `##` section of the template is there, in order, and no other; subsections are exactly the
   template's.
3. IDs match `B-NN`, `V-NN` and `A-NN`; slugs and paths follow section 3.2.
4. `## Provenance` has at least one bullet. `## Self-review` keeps every template item, each checked
   (`- [x]`) only once it is true.

Band and visual group docs

5. Band: two or three genres; `instrumental = true`; at least two musicians; a musician who composes;
   instruments for every musician and none that is a voice; two to five influences per member;
   `[process]` lists each composer or musician once per order; a `## Play-along` table of three to
   five instruments, keys 1 up in order, matching the band's instruments file name for name.
6. Visual group: one to three members, each with a medium, a responsibility and two to five
   influences; `order` lists each member once; `playalong` is the look the player uses for the group
   (`halo` for a new one).
7. `## Members` has a `### <name>` for each card member in card order, each a single paragraph of 60
   to 140 words; the description is a single paragraph of 60 to 160 words.
8. Band `## Sound` bullets start `**Core sound:**`, `**Keep:**` and `**Avoid:**`; group
   `## Visual language` bullets start `**Motifs:**`, `**Palette:**`, `**Motion:**`, `**Play-along:**`
   and `**Avoid:**`.
9. Discography tables keep their headers. Band rows: `A-NN`, title, year, `m:ss`, track count, models
   or `not recorded`. Group rows: `B-NN`, `A-NN`, title, year, scene count.

Album

10. `round2_order` reorders `round1_order`, which lists only the band's musicians; each visual order
    lists every group member once; `mastered_by` is a band member or the house engineer.
11. The direction and each review are at most 220 characters, and reviews are of earlier albums.
12. The concept is one to three paragraphs, 80 to 300 words, and answers the commission or says the
    band chose its own direction.
13. The tracklist has one row per track, copied exactly from the track cards; `tracks` lists every
    track file in order.
14. Mastery has at least 15 words; Cover has `**A:**`, `**B:**`, `**C:**` and
    `**Chosen:** <A, B or C> — <reason>`; the library blurb is one line of at most 160 characters.
    Every member had the chance to leave a school note, and each note follows section 3.11.
15. `made_with` contains every model in the track credits; the total fits the scope (section 2.7),
    and for `EP`, `LP` and `2LP` every track has a `side`, sides run A to D in order, and each side
    is at most 22:00.

Track

16. The card's `album`, `band` and `number` match the album and the file name; `composers` are band
    composers; `meter` reads like `7/8`, `tempo` like `1/8=210`, `length` like `3:41`.
17. Credits: one `composition` credit per composer and nobody else; each instrument part spelled
    exactly as on the player's band card, played by a musician in the album's orders; at least two
    players; exactly one `mastering` credit, for `mastered_by`; one `visuals` credit per participating artist;
    every credit has a `provider/model`.
18. Passes are `### Pass N — <composer>`, numbered 1, 2, 3… across the section; each composer has two
    or three, each at least 8 words.
19. Composition is exactly `### Form`, `### Harmony`, `### Core rhythms`, `### Heads`, `### Lyrics`.
    The form names open space, the chart's bars match the form, every rhythm and ABC bar adds up, and
    the lyrics are `None — instrumental.`
20. The length is within 5 s under and 20 s over the form's time.
21. Recording is `### Round 1`, `### Round 2`, `### Band decision`, with one `#### <member> — <part>`
    block per credited part in each round, in that round's order. Each block has Take 1, Take 2 and
    Take 3 (different, at least 4 words each) and `Picked by <another member or the band>: Take N —
    <reason>`.
22. The band decision has one line per part with Round 1 or 2 and Take 1 to 3, then at least 10 words
    of reasons.
23. Track mastery has at least 15 words.
24. Visuals is `### Round 1`, `### Round 2`, `### Group decision`, `### Scene`, with one
    `#### <member>` block per participating artist in each round, in the filtered visual orders.
    Solo artists sign their own picks. Otherwise another participant or the group picks.
    The group decision has one line per participating artist and its reasons.
25. The scene has a slug unique on the album, an upper-case label, six named palette roles, a Picture,
    Motion covering full, reduced and still, and a Source | Visual behavior table with at least two
    rows. Verify the group owners, layers and axes against 3.10.
26. Repo-capable agents: performance score per track, cover, painters/styles, deterministic
    double render, registry, audio QA, every-movement sheets/audits and visual comparisons,
    isolated install and visibility verified, delivery boundary in 2.9 observed. Chat-only agents state not rendered and
    list the commands still needed.
