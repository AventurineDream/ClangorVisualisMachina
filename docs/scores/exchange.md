# MusicXML exchange, MuseScore and composition (prototype)

CVM exchanges scores with MuseScore and other notation software through **MusicXML 4.0
partwise**. It's the interchange format MuseScore 3 and 4 both read and write; `.mxl` is read
too. CVM never reads or writes MuseScore's own `.mscz` format. Everything here works without
MuseScore. When MuseScore is installed, it adds PDF engraving, opening the score in its own
window, and a second round-trip route.

| Task | Command |
|---|---|
| Export (arrangement, lead sheet, one part, print layout) | `cvm score export B-03/A-04/02 --layout arrangement -o out.musicxml` (`--layout part --part hollis-chord.fuzz-guitar`) |
| Round-trip report (internal, repeat case, MuseScore if found) | `cvm score roundtrip B-03/A-04/02 [--json report.json] [--keep DIR] [--musescore auto\|off\|PATH]` |
| Import into composition (Studio draft) | `cvm score import edited.musicxml --track B-03/A-04/02 -o draft.toml` |
| Find MuseScore | `CVM_MUSESCORE=off\|PATH`, else MuseScore 4 names first (`mscore4portable`, `mscore4`, `musescore4`, `MuseScore4`), then 3, then unversioned names on `PATH`, then the macOS app bundle |

## Export conventions

- **Pitch and transposition:** saxes carry `<transpose>` (tenor −14, bari −21). The guitar is a
  treble-8vb staff at sounding pitch with no `<transpose>`, because the octave clef carries the
  octave. It also gets a TAB staff (staff 2) with `<string>`/`<fret>` and `<staff-tuning>`.
- **Drums:** unpitched notes, one `score-instrument` per piece with `midi-unpitched` = GM + 1,
  and hands and feet in two voices. Inferred drum durations end at the next beat so hits are
  never tied.
- **Rain production layer:** one unpitched instrument (`midi-unpitched` 61, program 122) on its
  own channel, so readers keep it apart from the kit.
- **Timing:** tempo marks at each section. Each note's `attack` holds its offset from the grid in
  divisions (480 per quarter), so readers that honor `attack` restore performed seconds. Free time
  becomes seven hidden 4/4 measures spaced one quarter per second, with "Free time · 25 s" text.
- **Dynamics:** `dynamics` on each note gives velocity. Chord symbols, rehearsal marks and the
  key (−7, phrygian) are written.
- **Identity:** `<miscellaneous-field>` holds the track id, source hash, schema, layout, band and
  album. Each `<score-part>` carries its CVM part id. Part names include the credited member, for
  example "Fuzz guitar (Hollis Chord)".

## Import

The importer refuses entity declarations and unpacks `.mxl`. It unrolls repeats (nested ones
included), endings and `times`, merges ties, reads chords (a chord head never moves the measure
cursor, whatever its length) and `backup`/`forward`. Grace and cue notes are skipped and counted;
cue notes still take their time in the measure. It pairs TAB with notation by string and fret
against the staff tuning, and computes written pitch from the transposition and octave clef in
force at each note, so mid-part changes are honoured. Parts are matched to the track by CVM part id first, then by part name. A part
that matches no credited member is skipped and reported, never credited to anyone.

## Round-trip results, B-03/A-04/02 (3964 notes)

Checks: part assignments, pitches, written spelling, durations, articulations, guitar
string/fret, drum pieces, production layer, tempo map, measures and meters, performance timing,
velocity, chord symbols, rehearsal marks, key signatures, transposition, tuning, CVM identity.
Repeats are tested on a synthetic case with first and second endings and a three-times repeat,
because the track itself has no repeats.

| Check | Internal reader | MuseScore 3.2.3 re-export |
|---|---|---|
| Part assignments | 7/7 by part id | 7/7 by part name |
| Pitches (sounding / drum piece) | 3964/3964 | 3964/3964 |
| Written spelling | 1597/1597 | 1597/1597 |
| Durations | 3964/3964 | 3964/3964 |
| Articulations | 52/52 | **40/52**: MuseScore stores articulations per chord and writes them on the first head, so per-head drum accents in chords are lost |
| Guitar string/fret | 87/87 | **56/87**: MuseScore re-frets 31 notes in its own lower positions (same pitches) |
| Drum pieces | 2306/2306 | 2306/2306 |
| Production layer | kept | kept |
| Tempo map | 7/7 | 7/7 |
| Measures, meters, free time | 143/143, 7 free | 143/143, 7 free |
| Performance timing | max 0.5 ms metered, 1.0 ms free | **30 ms metered, 121.8 ms free**: `attack` is dropped, so notes fall back to the grid |
| Velocity | exact | max error 0.0039 |
| Chord symbols, rehearsal marks | 131/131, 10/10 | 131/131, 10/10 |
| Key | −7 phrygian | **−7, mode dropped** (MuseScore 3: "Unsupported mode") |
| Transposition, tuning | kept | kept |
| CVM identity | kept | **dropped**: track id, source hash and part ids (parts pair by name instead) |
| Repeat case | order 1,2,1,3,4,5,4,5,4,5,6 · 44 quarters · staccato/tenuto/accent/ghost | same |

Losses on every route, whatever reads the file (`roundtrip.exchange_losses`):

- **Provenance status (6693 field statuses):** MusicXML has no field for them. A re-imported file
  is a new source.
- **Archive roles (3964):** not exported.
- **Pan and Studio voice names:** no MusicXML field.
- **Rain pitch parameter (61):** restored from the part's single value.
- **Section texture and open-space text (10):** stays in the track doc.
- **Free time (14):** spaced one beat per second; `attack` restores the seconds.
- **Drum note values (142):** ended at the beat.

MuseScore 4 couldn't be tested here: its download host is outside this container's network
allowlist. MuseScore 3.2.3 (Ubuntu `musescore3`) ran headless through `mscore3 -o`.

## Composition

`cvm score import` turns a MusicXML file into a **Studio performance-score draft**: TOML that
`studio.score.PerformanceScore.load` validates. Members and instruments come from the track's
credits, and tempo changes are baked into note times. Performed offsets become `microtiming`
(folded into `time` beyond ±0.25 s). Staccato, tenuto, ghost and choke map to Studio
articulations, and accents travel as velocity. The header marks the file as a draft, not
rendered and not part of the album until the band reviews and commits it. Nothing is written
into `albums/`.

Prototype evidence: MuseScore's re-export of the track gave a draft with 3964 notes, all 7 parts
resolved and 406.849 s, and Studio's loader accepted it. It rendered with `cvm render` in a
scratch folder outside Git: 406.9 s, −16.0 LUFS, −2.43 dBTP, every member audible, longest quiet
gap 1.8 s. That audio uses Studio's instruments, not the archive's synthesis, and is a review
draft only.
