# 0007 — Play along with the band from the computer keyboard

## Status

Proposed 2026-12-09 for the release; accepted when Aven merges it. Extends 0003 (native playback)
and 0004 (numpy scenes) without changing their contracts: mpv's clock, exact held pictures, one
synchronized write per frame, no per-frame clear, the no-color renderer and the three motion modes
all stand.

## Context

The roadmap's last big feature before release is play-along: a listener improvises with a band while
its album plays. Aven asked for it on the computer keyboard, with `Tab` to enter and leave, `1`–`5`
for instruments, the punctuation on the right of the keyboard to shape the sound, `a w s e d f j i k
o l p ;` laid out C to C with the upper row as the black keys, an option to keep out-of-key notes
silent, three to five instruments per band that fit it tonally, and scenes that answer what the
listener plays. The roadmap had MIDI in mind; MIDI stays a later option (below).

Three things make this hard in a terminal. Most terminals report key presses but not releases, and
auto-repeat only the newest key. The render loop holds Python's interpreter lock for most of each
frame, so audio synthesized in-process would stutter. And the project's light rule (audio moves
geometry, not light) has to hold when a listener hammers keys at 15 notes a second.

## Decision

**Keys.** `Tab` toggles play-along during native playback; `Esc` also leaves. The home row `a s d f
j k l ;` plays C D E F G A B C and `w e i o p` play C♯ D♯ F♯ G♯ A♯; `g` and `h` stay silent so the
hands rest apart, as on a piano's two groups of black keys. Shift accents. `1`–`5` choose the
instrument. The right-hand punctuation shapes the sound: `,` `.` octave, `-` `=` dynamics, `[` `]`
tone, `/` vibrato, `\` space (dry, room, hall, echo), `'` sustain, `0` key lock; `↑` `↓` bend and
`Backspace` silences. `?` shows every key. While play-along is open, `Space` and `←` `→` keep their
playback meanings and every other playback key is inert, so a stray `q` cannot end the album.

**Releases.** On opening, the player pushes kitty keyboard flags (`CSI > 15 u`), queries them, and
pops them on every exit path. Terminals that accept report releases, so notes last as long as keys
are held and chords work. Elsewhere a release is inferred when a key stops auto-repeating; the
repeat delay is learned from the first held key and saved, so a deliberate restrike is told apart
from auto-repeat by timing. The `'` latch holds chords there, and the `?` card says which case the
terminal is in. Focus loss releases everything. Caps Lock does not change notes.

**Latency.** While play-along is open, `tty.KeyPump` reads the terminal on a thread and routes note
and control keys to the performer as they arrive; keys it declines go to the render loop, which
handles them as before. Sound comes from a child Python process (`playalong/engine.py`) that
receives JSON lines, keeps two 256-sample blocks (11 ms at 48 kHz) ahead of real time, drops
note-ons that arrive stale, and writes raw PCM to the first of `pw-cat`, `pacat`, `aplay` or
`ffplay`. A missing sink is a message on the strip, not an error. When rendering a block takes more
than 60% of its time the engine lowers its voice cap and fades the quietest tails over 30 ms; it
raises the cap again when load falls under 30%.

**Instruments.** Each band's three to five instruments live in
`playalong/instruments/B-NN.toml`: an engine (`fm`, `pluck`, `bowed`, `organ`, `pulse`, `mallet`,
`reed`, `fuzz`, `wind`, `pad`) and bounded shaping values, validated on load. Every bundled band has
five, chosen beside its members and its Avoid bullet (for example Nurse Log's Peat Alto above its
tenor and baritone, Velvet Acacia's set with no fuzz and no keyboard). A band with no file gets a
generic set. `tools/audition_playalong.py` plays a seeded improvisation and a chord through each one
and fails a set whose instruments sit more than 2 LU from its median loudness, peak above −0.5 dBFS
or cost more than 40% of real time. Play-along sits around −21 LUFS at *mf*, under the albums' −16
LUFS masters, so the band stays in front. Settings (instrument, octaves, dynamics, tone, vibrato,
space, key lock) are remembered per band in `playalong.json` beside the library's preferences.

**Key lock.** `0` cycles *off*, *in key* (notes outside the movement's key are silent and their keys
dim on the strip) and *snap* (they move to the nearest note in the key). A movement's key is, in
order: declared in its score payload (new Studio performance scores copy the track doc's `key`;
the extraction revision rose to 4 to carry it), a reviewed name in `keys.CURATED`, or an estimate
from the score's note time. The reviewed names cover *Saturn Has a Dollar Store*, which has no
pitched score, and *Every Path Leans Closer*, published before scores carried keys: changing its
scores would make the publish workflow re-render and re-release it, so its track docs' keys are
copied into the table instead. In a movement with none, every note plays whatever the
key lock says, and the strip says so.

**Visuals.** The listener's notes are a layer composited after the stage's tone map, never stored in
the stage's held picture, so pausing still holds the exact scene beneath it. Each visual group
answers in its own grammar: V-01 orbital rings and bowed ribbons, V-02 pressure bodies and ripples,
V-03 spores and stems, V-04 measuring traces and apertures, V-05 map trails; any other group gets
rings and halos. A note's pitch class sets its column, so the screen reads like the keyboard, and
the palette colors each instrument. Geometry moves at once. Light is capped: moving marks add at
most 0.06 linear luminance per pixel (below the 0.10 change that counts toward a flash), glows at
most 0.12 and may rise no faster than over 0.25 s and fall no faster than over 1 s, and the layer
adds at most 0.03 to the mean. Reduced motion slows and dims the layer; still motion draws nothing.
The look is named in each visual group's card (`playalong`), and the validator checks it.

**Layout.** The key strip takes four rows, two, or one, by terminal size, below the stage and
above the transport (`nowplaying.playback_layout(reserve=)`); in full screen it covers the stage's
bottom rows. The status row shows `tab play along`.

**Docs and process.** The band/album spec (§5.1, §6), templates, validator and school prompt now
require a band doc's `## Play-along` table to match its instruments file, and a visual group to name
its look. Bands' and groups' public docs list theirs. The album submission gate requires a new
Studio album's scores to carry each track's key when the player can read it.

## Alternatives

- *Synthesis in the render process, or a thread.* Rejected: frames hold the interpreter lock for
  tens of milliseconds, which would underrun any short audio buffer.
- *Sending notes through mpv or a soundfont player.* Rejected: mpv cannot synthesize, and a soundfont
  adds a large binary asset and a dependency without fitting each band any better.
- *MIDI first.* Deferred, not rejected: the performer takes note events, so a MIDI port can feed it
  later. The keyboard path needs no hardware and no compiled dependency.
- *Brightening the scene on each note.* Rejected by the light rule; the layer moves shapes instead.

## Consequences

- Play-along needs a sink binary (`pw-cat`, `pacat`, `aplay` or `ffplay`); without one it still
  draws and says why there is no sound.
- Chords need the kitty keyboard protocol or the sustain latch.
- A new band needs an instruments file and a new visual group a look (or `halo`); a new scene family
  needs an entry in `FAMILY_GROUPS`, or its play-along falls back to `halo`.
- While the layer is visible the loop renders at 30 fps even when paused, which costs CPU a held
  picture otherwise saves.
- Verified in tests: key mapping and controls, release inference, key lock, settings, the strip at
  every size (pyte), each look against the flash meter in dark and light palettes, held pictures,
  the engine process end to end through a file sink, and play-along in a PTY with a fake player.
  Not verified here: sound through a real speaker, and latency on Aven's hardware.
