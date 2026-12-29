# Score map contract, `cvm.score-map/1` (proposed)

Status: **proposed for review** (#102). Nothing outside the score lane reads this yet. The schema
freezes only once Aven and the backfill (#103) and play-along (#104) lanes have agreed to it.
Until then a change bumps nothing and needs no migration.

A score map ties one catalog track to its notes on two clocks: the performance in seconds, which
is authoritative, and a notation clock in quarter-note beats. It records where every value came
from, and what is missing or was inferred. `clangor_visualis_machina.scores.model.load` is the
executable form of this page. It refuses any document that breaks the rules below and lists
every problem it finds.

| What | Where |
|---|---|
| Reader and validator | `src/clangor_visualis_machina/scores/model.py` (`load`, `parse`, `ScoreMapError`) |
| Builder (repo docs + archive → map) | `src/clangor_visualis_machina/scores/build.py`, `cvm score build B-03/A-04/02 --root .` |
| Packaged map (prototype track) | `src/clangor_visualis_machina/scores/maps/B-03-A-04-02.score.json.gz` |
| **Shared fixture for other lanes** | `tests/fixtures/scores/code-blue-excerpt.score.json` (254 notes) |
| Check any map | `cvm score check PATH` |

## Prototype track

**B-03/A-04/02, "Code Blue at Half Speed"** (Nurse Log, *Low Water Ward*): E♭ phrygian, 4/4,
♩=72 with three surges at ♩=138/150/138 and a 25-second free-time coda. It has fuzz guitar
(Hollis Chord), an acoustic kit (Oren Floor), tenor and baritone sax (Tavi Reed, Quinn Reed),
harp (Mira Fern), centered sub-bass (Briar Root), and an uncredited rain production layer. Credits
come from the track card verbatim. Every member's model is `meta/muse`.

It was chosen because it is the only catalog track with all of these at once:

- a real guitar and a real kit;
- tempo changes and an unmetered section;
- a transposing pair of saxes;
- a production layer that has no credit;
- one documented disagreement between prose and archive (below).

Its archive stores every event with seconds, MIDI, velocity and role. B-05 (electric guitar,
Latin kit) and B-06 (acoustic guitar, cajon and snare) have Studio sources, but both albums are
`rendered = false`. There is no verified archive a listener plays yet, so there is nothing to
align a score to. B-02 has a kit but no guitar.

## Identifiers (stable)

| Id | Form | Example |
|---|---|---|
| Track | `B-NN/A-NN/NN` (band, album, track number) | `B-03/A-04/02` |
| Part | `member-slug.part-slug`; uncredited layers use `production.<slug>` | `hollis-chord.fuzz-guitar`, `production.rain` |
| Staff | `<part id>/notation` or `<part id>/tab` | `hollis-chord.fuzz-guitar/tab` |
| Note | `<part id>@<start in ms, 7 digits>:<sounding MIDI>` | `oren-floor.acoustic-drum-kit@0060000:36` |

Ids are derived from the track card and the archive, not from file order. Rebuilding gives the
same ids, and the builder test checks that the rebuilt map is byte-identical. A part id never
encodes a model, so a later model change for the same member keeps the same part.

## Document

Top-level keys: `schema`, `track`, `provenance`, `credits`, `time`, `parts`, `notes`,
`lead_sheet`, `coverage`, and `excerpt` (fixture only).

- **`provenance`**: the builder version, a `source_hash` over all inputs, and one entry per
  source, each with role, kind, repository path and sha256. The performance comes from the
  bundled archive (pinned by `catalog-index.json`), the composition from the track doc, and the
  album and band docs are listed too. `authority` says which source wins for timing, pitch,
  form, spelling and credits.
- **`credits`**: the track card's credit rows, verbatim and in order, including mastering and
  visuals. Nothing is invented. The rain layer has no credit, so its part's `member` is `null`
  and coverage lists it as missing.
- **`time`**: the tempo map, one segment per form row, with `section`, `start_s`, `end_s`,
  `start_beat`, `qpm` (`null` for free time), `meter`, `first_bar`, `bars`, plus the form table's
  texture and open-space text.
- **`parts`**: `id`, `name`, `member`, `instrument`, `model`, `kind` (`pitched`, `fretted`,
  `percussion`, `production`), `transposition` (`written_offset` semitones, `fifths_shift`,
  text, status), `clef`, `staves`, `tuning` (fretted parts; strings high→low as MIDI) and
  `pieces` (percussion).
- **`notes`**: one per archive event. Fields are listed below.
- **`lead_sheet`**: melody roles and chord symbols per bar, from the track doc's chord row
  (`%` repeats are expanded, and the written form is kept).
- **`coverage`**: `counts` (status totals per field), and lists of `missing`, `inferred` and
  `conflicts`, each entry with a field, a scope and a reason or method.

### Note fields

| Field | Clock | Meaning | Status recorded |
|---|---|---|---|
| `start_s`, `end_s` | performance | seconds from track start, from the archive | always source |
| `sounding` | performance | sounding MIDI, from the archive | always source |
| `velocity` | performance | archive velocity (0–1) | always source |
| `role`, `section` | performance | archive role name (`head`, `kick`, `clipped-fuzz-answer`…) and form section | always source |
| `piece` | performance | drum piece key (table below), or null | `piece` |
| `beat` | notation | quarter-note beats from track start; null in free time | `beat` |
| `beat_q`, `bar`, `bar_beat` | notation | the beat quantized to the grid (sixteenths), its bar and beat within the bar | follows `beat` |
| `dev_s` | both | seconds the performance sits off `beat_q` | follows `beat` |
| `dur_q` | notation | notated length in quarters | `dur_q` |
| `written`, `spelling` | notation | written MIDI and `{step, alter, octave}` | `written`, `spelling` |
| `string`, `fret` | notation | string 1 = high e; fret number | `fret` |
| `articulations` | notation | names with their own statuses | per articulation |

**Consistency rule:** for every note with a beat, `seconds_at(beat_q) + dev_s` equals `start_s`
to within 1 ms. If it doesn't, the reader refuses the map. Players and play-along should key on
`start_s`, `sounding`, `piece` and part ids. Beats exist for notation.

**Pitch:** `sounding` is authoritative. `written = sounding + part.transposition.written_offset`:
tenor sax +14 and baritone sax +21 by convention. The guitar is +12, notated on a treble-8vb
clef, as guitar notation does. Spelling follows the key (E♭ phrygian has seven flats). Where the
track doc's ABC head matches a note, its spelling is `source`. Otherwise it is inferred on the
line of fifths nearest the written key.

**Guitar fret mapping:** the tuning is standard EADGBE `[64, 59, 55, 50, 45, 40]`, inferred
because no doc states one. The frets are inferred by dynamic programming over hand position.
They are not the artist's, and every view and export says so.

**Drum piece mapping** (General MIDI, from `scores/drums.py`):

| piece | GM | tab row | | piece | GM | tab row |
|---|---|---|---|---|---|---|
| crash | 49 | CC | | high-tom | 50 | T1 |
| china | 52 | Ch | | mid-tom | 47 | T2 |
| ride | 51 | Rd | | snare | 38 | SD |
| ride-bell | 53 | RB | | side-stick | 37 | SS |
| open-hat | 46 | HO | | floor-tom | 43 | FT |
| hat | 42 | HH | | kick | 36 | BD |
| | | | | pedal-hat | 44 | HF |

## Statuses: what counts as missing or inferred

Each status applies to one field of one note (or part):

- **source**: read verbatim from an authoritative source (archive seconds, MIDI and velocity; a
  credit; an ABC spelling).
- **exact**: computed by a rule that involves no choices, for example a beat whose seconds sit
  on the nominal grid within 1 ms.
- **convention**: a standard notation convention that the artist didn't state (sax and guitar
  transposition).
- **inferred**: one valid reading chosen among several. Examples: a quantized beat in a surge
  played up to 30 ms off the grid, any notated duration, a spelling without an ABC source, a
  fret, the tuning, and accents or ghosts read from velocity (< 0.6× or > 1.3× the piece's
  median in its section).
- **missing**: the field applies but nothing gives it. The value is `null` and coverage says why.
- **conflict**: the sources disagree. The map keeps the performance value, and coverage records
  both sides.

A field that doesn't apply (a fret on a drum, a beat in free time) is `null`. A missing field is
`null` with status `missing`. The difference is whether the field applies.

On the prototype track:

- **Missing:** the rain layer's member (no credit); the beats and notated durations of the 14 Coda
  notes (free time: 25 s and no meter).
- **Inferred:** the tuning; Surge1/2/3 beats (920 notes, performance up to 30 ms off the grid,
  with `dev_s` keeping the difference); every `dur_q`; 1260 spellings; all 87 frets; accents and
  ghosts.
- **Conflict:** the Recording prose names a "ride bell" in the Coda. The archive plays GM 51,
  named `ride`, three times. The map keeps what the listener hears.

## Shared fixture

`tests/fixtures/scores/code-blue-excerpt.score.json` is a valid map (same schema) cut from the
packaged map. It covers bars 19–22 (A1 into Surge1, ♩=72→138), bars 55–58 (B, the guitar
feature), bar 136 and the free-time Coda. Its `excerpt` block names the full map's
`source_hash` and note count. It contains every field the other lanes need: ids, provenance,
written and sounding pitch, seconds and beats, three tempos plus free time, guitar frets, kick,
snare, hat, china and side-stick, and the missing, inferred and conflict entries. Regenerate it
with `cvm score build B-03/A-04/02 --fixture tests/fixtures/scores/code-blue-excerpt.score.json`.
`tests/test_scores.py` checks that every fixture note equals the same note in the packaged map.

## Clock feed for score windows, `cvm.player-clock/1` (proposed)

A score window in another terminal follows the player without controlling it. While a window is
asked for (`W`), the player writes one JSON file:

- Path: `$XDG_RUNTIME_DIR/clangor-visualis-machina/player-<pid>.json`, or
  `$TMPDIR/clangor-visualis-machina-<uid>/` when that variable is unset. The folder is mode 0700.
- Fields: `schema`, `track_id`, `position_s`, `paused`, `speed`, `seek_seq` (bumped on seek and on
  movement change), `sampled` (monotonic), `wall`, and `pid`.
- The file is written atomically (temp file, then rename), at most every 0.1 s, and removed when
  the player closes.
- A follower extrapolates while playing and reads the states `playing`, `paused`, `stalled` (no
  sample for 2 s) and `closed`. A window the player opened closes when the player does. One you
  start yourself (`cvm score view --follow`) stays open.

Seeking stays with the player. The feed is one-way by design.

## For the other lanes

- **#103 backfill:** `build.build(root, track_id)` shows what one track needs (a track card with
  credits, a form table with tempo and meter, chords, an ABC head if any, and an archive with
  per-event seconds, MIDI and role). Any new archive family needs its own event reader.
  Everything else in the contract is generic. Tracks without a map show "No score for this track
  yet" and never a guess.
- **#104 play-along:** use `start_s`, `end_s`, `sounding`, `piece`, `velocity` and the part ids.
  Don't use beats in free time, where they are `null`.
