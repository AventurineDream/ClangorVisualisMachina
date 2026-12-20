# Score views (prototype)

The visualizer stays the default. The score view opens only on request, in three places:

- **Library, album details and album page:** `o` (button "Score"). It opens over the library
  and returns to the same place. Without audio there is no playhead; the footer says to play the
  track and press `o`.
- **Native player:** `o` opens the view over the stage. The player keeps audio, the clock, the
  transport rows, seeking, play-along and cleanup. `o`, `Esc` or `Tab` returns to the picture;
  `Tab` then opens play-along as usual.
- **Another terminal:** `W` in the view opens a follower window. In tmux, a wide pane splits side
  by side, a tall one splits top and bottom, and a small one gets its own tmux window. Outside
  tmux, a graphical terminal is used if there is a display; otherwise the view shows the command
  to run. Focus stays with the player, and a window the player opened closes with it. A hand-run
  `cvm score view --follow` follows the newest player and stays open.
- Standalone: `cvm score view B-03/A-04/02 [--tab guitar]`. Without a TTY it prints one plain
  frame.

Tracks without a map show "No score for this track yet". Bulk maps are #103's work.

## Tabs

1. **Arrangement:** a tracker grid with one row per part and one cell per sixteenth. Note names
   are written pitch (`w` toggles sounding). A held note spills its name across its own cells,
   so accidentals survive at one cell per sixteenth. Drums show `o` drum, `x` cymbal, `*` both;
   rain shows `≈`. `z` widens the grid to two cells per sixteenth.
2. **Lead sheet:** melody at concert pitch with the track doc's chord symbols.
3. **Parts:** one part at a time (`-` / `+`), with credit, transposition and range.
4. **Guitar tab:** six strings, with frets labelled "inferred · not from the artist". Empty bars
   collapse into one rest block.
5. **Drum tab:** one row per piece played (BD, SD, SS, HH, Ch, Rd, CC…). Accents and ghosts are
   marked as inferred at every width.
6. **Print:** an 80-column text score (17 pages, form feeds between pages) with the credits
   verbatim. `s` saves print text and MusicXML, `d` makes a PDF via MuseScore, and `r` sends it
   to `lp` after a second `r`. Each says what is missing when a tool is absent.

## Keys

| Key | Action |
|---|---|
| `1`–`6`, `{` `}` | tab / previous, next tab |
| `[` `]` | previous / next bar (turns follow off) |
| Up Down, PgUp PgDn, Home End | by system, by page, first / last bar |
| Enter | play from the selected bar (player only; a follower window says to seek from the player) |
| `c` | follow the playhead again |
| `w`, `z`, `-` `+` | written/sounding, zoom, part |
| `M`, `W` | open in MuseScore (its own window; playback continues), score window |
| `?`, `o` / Esc | keys, back |
| player keys | Space k , . j l Left Right m t q f keep their player meanings |

## Readability and focus

- The focused tab is bracketed (`[4 Guitar tab]`) and the selected bar too (`[22]`), so focus
  is visible with no color, in `--no-color`, `TERM=dumb` and ASCII glyph tiers.
- `▼` marks the playhead. It never covers the bar number.
- Narrow terminals: tab names shrink to numbers below 48 columns, label columns shrink below 40,
  the arrangement uses one cell per sixteenth below 60, the guitar tab uses two cells only when
  two bars fit (≥ 68), and drum and guitar notes shorten without dropping "inferred". Long
  messages wrap onto up to three lines and stay longer.
- Tested at 32×12, 40×16, 60×20, 80×24, 100×30, 120×40 and 160×40: no line passes the width.
  Below 24×6 the overlay says it needs a larger terminal and clears its area.
- Frames are one synchronized write; the view repaints only when its content changes.
