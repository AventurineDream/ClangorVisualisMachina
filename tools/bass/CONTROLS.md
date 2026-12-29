# Bass controls · isolated adapter v0.3

[Contact response, impact and controlled auditions](REVIEW.md) · [Playable card](CARD.md)

Keep the [v0.1 physical contract](README.md#contract-v01). The additions below live in the bass
lane. Vincent and their Astra's #88 solver remains unchanged. No V2 Studio keys are reserved here.

## Pick a starting instrument

```sh
.venv/bin/python tools/bass/run.py play --list
.venv/bin/python tools/bass/run.py play --show glass > ../custom.toml
.venv/bin/python tools/bass/run.py play --inspect --score tools/bass/extended.toml
.venv/bin/python tools/bass/run.py play ../try-it --card ../custom.toml --score tools/bass/extended.toml
.venv/bin/python tools/bass/run.py tour ../bass-range
```

The tour uses FFmpeg with libmp3lame and loudnorm. Listen to seven-basses.mp3.
Each build plays [Side Door](range.toml) with the same notes, accents and timing,
including its own default hand. Individual WAVs, MP3s, raw output before listening gain
and levels.json accompany it. The raw output includes any onboard processing.

| Start | Preset | What changes |
|---|---|---|
| 0:00 | [hinge](voice.toml) | Original 34-inch nickel rounds, one single coil |
| 0:06 | [velvet](rigs/velvet.toml) | 30-inch flats, neck humbucker, soft thumb, persistent mute |
| 0:12 | [anchor](rigs/anchor.toml) | Long-scale flats, firmer pad, mid pickup, mild drive |
| 0:18 | [copper](rigs/copper.toml) | Bronze wrap, mobile bridge, chamber modes, saddle piezo |
| 0:24 | [wire](rigs/wire.toml) | Steel rounds, two single coils, bridge emphasis |
| 0:30 | [forge](rigs/forge.toml) | Low B, 35-inch five-string, hot ceramic pickup, hard pick, drive |
| 0:36 | [glass](rigs/glass.toml) | B through high C, parallel humbucker, light damping, scooped mids |

No build claims to reproduce a particular manufacturer's bass. Each card can edit string
materials, winding, flex, gauge and tuning independently, setup action and bridge, pickup
wiring, location, height, loading and per-string balance. Use Copper's optional body
table for mobility and modes (Hz, Q, gain). Pickups and string gauge stay fixed during
a take. Use a separate take to swap hardware. A CLI card or preset overrides the score's
preset. With no selection the earlier Hinge score renders unchanged.

## Write a player

- Start with a rig's hand. Add a score `[hand]` table to change default note fields.
  The order is card, score hand, grid, named touch, individual row. The explicit
  `contact={...}` table wins over derived contact values. CLI style overrides play except
  ghost. Keep custom touch names inside `[touches.NAME]` and select via `touch="NAME"`.
  `cycle=["index","middle"]` alternates named touches by row, including chords and ghosts.
  A row's explicit touch replaces that cycle entry. See [Across six](extended.toml).
- Choose `finger` from index, middle, ring or thumb. The settings select different pad
  widths, release times and default angles. `callus` 0–1 narrows the pad and shortens
  release as hardness increases, with more scrape unless noise is explicit. `nail` 0–1
  adds edge and switches to #88 nail contact at 0.5. For pick strokes `hardness` 0–1
  changes blade contact width, release and noise instead. These are musical proxies.
  Finger settings are inactive on pick strokes and pick hardness is inactive on fingers.
- Direct attack overrides are `angle_deg` −85 to +85, `width_mm` 0.2–15,
  `attack_ms` 0.1–5, `noise` 0–1 and `position` 0.035–0.95 from the saddle as a
  fraction of speaking length. Positive angle lengthens the release, negative shortens
  it, and steep angles reduce the impulse. `mute` 0–1 sets continuous contact loss.
  Use `contact={pick="felt"}` to choose a specific #88 contact material.
- [Same string, eight hands](contact.toml) holds A fret 3, velocity 0.74 and position
  fixed. Pairs compare soft/hard callus, −60°/+60°, thumb/nail and soft/hard pick.
  The first two pairs vary one parameter each. No scrape randomness in this study.
- For a palm mute use `play="mute"`. For left-hand cutoff use `stop` 0.05–1 of
  written duration. It replaces the muted gate fraction. Omit staccato and harmonic
  when using stop. `release_ms` 1–3000 ramps mute to 1 over the end of the gate,
  capped at the gate, with solver control updates about every 3 ms. Choose either
  release_ms or your own mute curve. Use `offset_ms` −250 to +250 to place an attack.
- Hammer, pull and legato need adjacent gates on the same named string and fingerstyle.
  `slide_from` takes an absolute MIDI starting pitch, `slide_ms` 1–30000 (default 120).
  A slide can connect on a touching gate. Keep that course free for the whole path.
  `vibrato_cents` 0–200, `vibrato_hz` 0–30, `delay_ms` 0–30000. Vibrato cannot go
  below the open pitch. A harmonic sounds an octave above the specified fret. A MIDI
  input always names the sounding pitch. Pop uses a narrow nail and the slap impulse.
- For per-note movement use [Heel and wire](gestures.toml). `bend=[[0,0],[1,2]]`
  raises pitch by two semitones over the gate. Allow ±24 within reach. Use bend or
  slide. Position and mute also accept gate-fraction curves. A position change after
  release has little effect on an already excited pluck.

## Automate across notes

Use `[grid]` with absolute beat/value points for the numeric player fields listed by
`--list`. Values interpolate linearly and are sampled at written attacks, with endpoint
holds. Use strictly increasing times. For example, `callus=[[0,0.1],[8,0.9]]` gradually
changes the next eight beats of attacks. A score can also interpolate over a single
note's gate as described above.

`[knobs]` sets instrument controls in 0–1. Note-level knob changes latch until the next
move with a 6 ms transition into the onset. For a continuous move use `[sweep]` with
absolute beat/value pairs instead. A sweep starts from the knob default if its first
point comes after beat zero. Knobs affect **all ringing strings**, including tails.
Set each once per chord. Choose either a sweep or note edits for a given knob.

| Knob | Action |
|---|---|
| blend | Linear first to second pickup. Requires exactly two. A moving blend renders both paths with identical excitation and costs about twice as much. |
| tone | Mix a 390 Hz low-pass with the open signal. The card's passive coil loading remains separate. |
| bass, middle, treble | Three complementary bands split at 155 and 1300 Hz. Neutral 0.5, range ±12 dB. |
| drive | Soft saturation at 4× sample rate, sensitive to pickup output. Zero bypasses coloration. |
| volume | Linear gain after the preamp. Zero silences the whole instrument. |

## Review

Second Astra listened to all builds and studies via 24 kHz mono monitor copies. Velvet
had the shortest, softest attack. Wire emphasized a nasal upper edge. I reduced
Forge's drive after the first pass to retain more pitch under the grit. Anchor and
Hinge are closer in character. The callus contrast is clear, and angle alone is
subtler. The pitch glide and pickup sweep in Heel and wire overlap. Use the contact
study for isolated comparisons. The low B on Glass benefits from headphones.

The seven 44.1 kHz WAVs measured −23.01 to −22.99 LUFS after constant gain. The
192 kbps MP3s measured −23.28 to −23.26 LUFS. The 100 ms attack on the hard pad
had more high-frequency energy than the soft pad at the same velocity. The mapping
represents the sound of harder contact by changing pluck parameters. It has no
measured skin model, thumb collision or independent fret-rattle simulation.
The V2 wavetable and drum implementations were unavailable in this worktree.
These isolated controls follow #90's score conventions where possible. Shared
registration, Weather compatibility and Aven's listening review remain open.
