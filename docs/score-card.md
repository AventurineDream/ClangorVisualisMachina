# Studio score card

Copy the whole lab before editing. A rig named `lab/rigs/probe.toml` reads its musicians’ presets from the TOML fence in `lab/probe.md`. Each member owns their sounds. The rig fixes instruments and permitted direct controls. Use `cvm preset list lab/probe.md --playable` to see the named controls. The [complete example](examples/tide.toml) uses the accompanying lab rig.

| Task | TOML |
| --- | --- |
| Start | Set `title`, `duration` in seconds including tails, `tempo` in BPM and optional integer `seed` before any tables. |
| Choose sounds | Under `[presets]` set `Bass = "Maw"`, `Keys = "Gill"`, `Player = "Live room"`. Override with `preset` on an individual table. |
| Write a line | `[[phrases]]` with `member = "Bass"`, `beat = 0`, `pitches = [38, 45, 38]`, `beats = [1, 0.5, 2.5]` and `velocity = [0.9, 0.5, 0.8]`. MIDI numbers, beat lengths and velocity in (0, 1]. A single length or velocity repeats. |
| Play chords | `pitches = [[57,60,64], [55,59,62]]`. Each group is one step. Use equal voice counts for `legato = true`. Optional `glide = 0.08` is in seconds. |
| Play the [grand](studio.md#vesper-grand-piano) | Use `instrument = "grand-piano"` with MIDI keys 21–108. Both hands share a member. Under `[pedals]` write `Keys = [[0,1],[1.6,0.5],[2,0]]` for that member's lift in seconds. |
| Place drums | `[[drums]]` with `member = "Player"`, `beat = 4`, `at = [0,1,2,3]`, `midi = [36,38,36,38]`. Offsets are beats from the lane start. Gate length `beats` defaults to 0.25. Use one velocity or articulation per hit or one for the lane. |
| Shape time | Add `timing = [0,12,-5]` for three steps or `humanize = 8` for seeded variation in milliseconds. A top-level `tempo_curve = [[8,104],[16,92]]` ramps from the starting tempo. |
| Shape sound | `play.hunger = [0,0.8,0.1]` interpolates over the phrase. For a change inside a held key use `grid.hunger = [[0,0.1],[0.5,1],[0.75,0]]` instead. |
| Answer | Give an earlier Bass phrase `id = "call"`. Put `answer.breath = "call.hunger"` on a later Gill phrase. Its own start and length set when it answers. |
| Place a voice | `play.pan = [0.2,0.8]` moves left to right. Center is 0.5. `play.width = 0` folds to mono, 1 preserves the stereo patch. A musician's named mapping takes precedence. |
| Keep exact time | `[[notes]]` uses `time` and `duration` in seconds and one `midi` value. It can coexist with both beat formats. |

Use straight quotes and leading zeros on decimals. A wavetable or [subtractive](perihelion.md) phrase accepts 128 steps with 16 simultaneous keys each. A connected line lasts up to 32 seconds. Use separate tables to leave rests. Shorthand has the same preset and rig checks as ordinary notes.

```sh
cvm audition lab/tide.toml --rig lab/rigs/probe.toml --member Keys --mode mix --seconds 6 --output listen
cvm mix lab/tide.toml --rig lab/rigs/probe.toml --output take
```

Choose fresh output folders. Auditions last 0.5–30 seconds. For the entire song use `mix`, or add `--seconds 6` for a prefix. Open `listen/audition.json` for member RMS and LUFS. A silent or unmeasurably quiet member can have null LUFS. Only a listener can judge the musical result.
