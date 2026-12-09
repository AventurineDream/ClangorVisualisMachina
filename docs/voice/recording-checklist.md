# Voicebank recording checklist

How to record a voicebank for Studio's sung parts (spec §1.10, decision 0007). You sing 70 short lines
against guide tracks: 5 held vowels and 65 strings of up to seven syllables, at one steady pitch. The
guides add up to about 8 minutes; with warm-up, retakes and breaks, plan on 1½ to 2 hours, split over
two sessions if your voice tires.

The lines are in [`reclist-arpabet-en-1.txt`](reclist-arpabet-en-1.txt). Each syllable is written in
phonemes, such as `k aa`; the key is at the end of this page.

## 1. Decide first

- [ ] **Your pitch.** Pick a note you can hold at a steady, medium volume for an hour without strain,
  in the middle of your comfortable range. Sing a relaxed "aa" and check it on a tuner, then round to
  the nearest note: for example `A3`, `C4` or `E4`. Studio repitches from this note, so notes far
  above or below it sound less natural. A second layer a fourth or fifth higher can come later.
- [ ] **ID and name.** The first voicebank is `VB-01`. The name is how it appears in docs.
- [ ] **Where the recordings live.** They stay on your machine, outside the repository, unless you
  decide to publish them. Back the folder up.
- [ ] **Terms.** Before the voicebank goes on a card, decide whether renders may be released under
  CC0 (needed for public albums) and whether the recordings themselves are published. Nothing needs
  deciding before recording.

## 2. Gear and room

- [ ] Microphone on a stand, with a pop filter. A USB microphone is fine.
- [ ] **Closed-back headphones**, at low volume, so the guide does not leak into the microphone.
- [ ] A quiet room with soft furnishings. Turn off fans, air conditioning and anything that hums; put
  the phone on silent.
- [ ] Any recording software (DAW) that plays one track while it records another, such as Audacity
  or Reaper.
- [ ] Water at room temperature.

## 3. Make the folder and guides

Run these in the repository. The default folder below is where `cvm render` looks for voicebanks, so
no extra flags are needed later. Replace `A3` with your pitch and the name with yours.

```bash
uv run cvm voice init ~/.local/share/clangor-visualis-machina/voicebanks/vb-01 --id VB-01 --name "Your Name" --pitch A3
```

```bash
uv run cvm voice reclist ~/.local/share/clangor-visualis-machina/voicebanks/vb-01
```

The first command writes `voicebank.toml`, `reclist.txt`, an empty `A3/` folder for your takes, and
one guide per line in `guide/A3/`. The second prints every line with an example word for each sound.
Keep that list in front of you while you sing.

## 4. Set up the recording software

- [ ] Project at **44.1 kHz** (48 kHz also works), **24-bit**, one **mono** input.
- [ ] Turn off every effect on the input: noise reduction, compression, automatic gain, reverb.
- [ ] Set the microphone 15 to 20 cm from your mouth. Mark the spot and keep it all session.
- [ ] Set the gain: sing a loud "aa". Peaks should sit around −12 to −6 dBFS and never reach −1.
- [ ] Record 10 seconds of silence and listen back with the volume up. If you hear hum or hiss, fix
  the room or the cable before you go on.
- [ ] Put the line's guide (`guide/A3/001.wav`) on one track starting at zero, and record onto
  another track starting at the **same instant**. The take must line up with the guide; the checker
  flags any take more than a quarter of a second off.

## 5. How to sing a line

Each guide plays four count-in clicks, with the reference pitch on the third and fourth. Then one
click per syllable, and a quiet reference tone under the sung part.

- [ ] Stay silent through the count-in.
- [ ] Put each **vowel on the click** and its consonant just before it, as a singer naturally does.
- [ ] **Legato lines** (one syllable per click): join the syllables smoothly, with no breaths between
  them. A line ending in a consonant (`b eh b`) closes that consonant on the next click.
- [ ] **Sustain lines** (001 to 005): hold each vowel for two clicks, stop cleanly, stay silent for
  one click, then sing the next.
- [ ] **One pitch, one volume, one tone** for the whole line: the reference pitch, a medium volume,
  no vibrato and no expression. Studio adds the expression later; even takes make a better voicebank.
- [ ] Pronounce each sound the way you normally would. Glide through diphthongs (`ay`, `aw`, `oy`,
  `ey`, `ow`) naturally.
- [ ] Let the line end in silence until the guide stops.
- [ ] Stumbled? Sing it again. Keep only the best take.
- [ ] Export it from the start of the guide as `A3/001.wav` (then `002.wav`, and so on): mono, 24-bit
  WAV, without trimming the start.

## 6. Pace the session

- [ ] Warm up for 10 minutes first.
- [ ] Record lines 001 to 005 first; they are your reference sound.
- [ ] Take a short break every 20 minutes, and drink water.
- [ ] Every ten lines, run the checker (section 7) so problems are caught early.
- [ ] If your voice gets tired, hoarse or noticeably different, stop for the day. When you continue,
  sing line 001 again and compare it with the first session before going on.

## 7. Check, label and listen

```bash
uv run cvm voice check ~/.local/share/clangor-visualis-machina/voicebanks/vb-01
```

- [ ] Re-record every take marked **error**: not recorded, clipped, noisy count-in, more than a
  semitone off pitch, or cut short. Listen to each **warning** and decide.

```bash
uv run cvm voice label ~/.local/share/clangor-visualis-machina/voicebanks/vb-01
```

- [ ] This drafts `A3/oto.ini`, the labels saying where each sound starts and ends. They are placed
  from the guide's beat grid, so they are drafts. An existing `oto.ini` is never overwritten: a new
  draft goes to `oto.draft.ini` unless you pass `--force`.

```bash
uv run cvm voice info ~/.local/share/clangor-visualis-machina/voicebanks/vb-01
```

- [ ] Every sound should be covered (no "missing" line). Note the `sha256` value; the voicebank card
  needs it.

```bash
uv run cvm voice demo ~/.local/share/clangor-visualis-machina/voicebanks/vb-01 demo.wav
```

- [ ] Listen to `demo.wav`. Try your own syllables with `--lyrics "l aa, m iy, n ow"`, and a different
  apparent size with `--formant 3` or `--formant -3`.
- [ ] If a syllable sounds clipped, late or doubled, fix its line in `A3/oto.ini` with an oto editor
  that reads the UTAU format (vLabeler, for example), or re-record the take and label again.

## 8. Make it available to bands

- [ ] Copy `templates/voicebank.toml` to `voicebanks/VB-01-<slug>.toml` and fill it in, with the
  `sha256` from `cvm voice info`.
- [ ] Set `cc0_renders` and `samples_public` to what you decided in section 1. Only test albums may use
  a voicebank with `cc0_renders = false`.
- [ ] Give a band a singer: `instrumental = false` on its card, a member with
  `instruments = ["vocals"]`, and that member in the band's rig with `instrument = "vocals"`,
  `voicebank = "VB-01"` and a `formant` shift between −6 and 6 semitones (docs/studio.md).
- [ ] Re-recording or re-labelling changes the hash: update the card when you do.

## 9. Later: songs for a neural voice (option 3)

A neural voice (DiffSinger) learns from real songs, not from this list. When you want to start:

- [ ] Use the same microphone, distance, room and settings as above.
- [ ] Sing **one to two hours** of complete songs a cappella to a click, across your whole range and
  at varied loudness, with expression (the opposite of the voicebank takes).
- [ ] Sing songs you wrote, or songs in the public domain, so the training data's rights are clear.
- [ ] Save each song as a 44.1 kHz, 24-bit mono WAV with a text file of its lyrics, and leave a short
  breath between phrases.
- [ ] Keep them in a separate folder from the voicebank. Phoneme alignment and training come later
  and are not set up in this repository yet; `cvm voice ds` already exports a score's sung part in
  the `.ds` format a trained model reads.

## Phoneme key

Vowels: `aa` father · `ae` cat · `ah` cup · `ao` law · `aw` cow · `ay` my · `eh` bed · `er` bird ·
`ey` say · `ih` sit · `iy` see · `ow` go · `oy` boy · `uh` book · `uw` blue

Consonants: `b` bee · `ch` chin · `d` day · `dh` this · `f` fan · `g` go · `hh` hat · `jh` joy ·
`k` key · `l` low · `m` me · `n` no · `p` pay · `r` red · `s` sea · `sh` she · `t` tea · `th` thin ·
`v` van · `w` we · `y` yes · `z` zoo · `ng` sing · `zh` beige
