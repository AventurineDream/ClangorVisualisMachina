# Boehm Concert Flute · Physical Jet–Bore Study (`experiments/flute-carbon`, V2 #99)

See the [Astra review](REVIEW.md) for the current adapter, crossover handling and actual CVM reed comparison. The original play.py backing is a separate harmonic sketch.

Self-contained physical modeling prototype for **CVM V2 #99** on branch `v2/carbon-flute` (branched from `origin/v2/integration` at `d5d582331c1221b0d9b251b8f82918176f84ffe8`). Keeps all code, tests, and editable TOML studies isolated under `experiments/flute-carbon/` with zero shared `src/` edits so Primary Astra can audition, adjust, and integrate into `src/clangor_visualis_machina/studio/` alongside `#90` and `#95`.

---

## 1. Quick Replay & Verification

Render all seven acceptance studies plus three constant-gain matched variations (solo and mixed against the three-voice woodwind bed) into a fresh folder **outside** Git:

```sh
uv run python experiments/flute-carbon/play.py /tmp/flute99
```

Render a single edited TOML score:

```sh
uv run python experiments/flute-carbon/play.py /tmp/flute-custom --score experiments/flute-carbon/scores/01_low_breathy_entry.toml
```

Run tests and lint checks from the repository root:

```sh
uv run pytest experiments/flute-carbon
uv run ruff format --check experiments/flute-carbon && uv run ruff check experiments/flute-carbon
```

Outputs written to `/tmp/flute99/`:
- `raw/*.wav` — unscaled 32-bit float mono stems (`44.1 kHz`), preserving absolute physical dynamics.
- `matched/*.wav` — constant-gain loudness-matched float32 WAVs targeting `-22.0 LUFS` (capped for `>= 2.1 dBTP` true-peak headroom, with zero dynamic compression or limiting).
- `report.json` — float32 PCM SHA-256 hashes (verified across two independent reloads per take), render timings, EBU R128 LUFS / `dBTP`, and per-note pitch, harmonic, attack, seam, and tail metrics.

---

## 2. Physical Architecture (`flute_carbon/model.py`)

1. **Open-open bidirectional cylindrical waveguide bore** (Coltman 1968; Benade 1976; Fletcher & Rossing ch. 16):
   - The flute is an **open-open** pressure-release resonator terminated by inverting lowpass reflections (`-r_bore * H_lp(z)`) at both the embouchure chimney (`x = 0`) and the first open tone-hole lattice (`x = L`), supporting the complete harmonic series (`f_m = m * f_0`).
   - Uses two delay segments with centered 4-tap cubic Lagrange fractional interpolation (compensated for both filter and Lagrange phase dispersion) separated by a zero-delay 3-port shunt vent junction:
     - *First octave (`MIDI 59..73`, `B3..C#5`):* unvented fundamental mode `m = 1`.
     - *Second octave (`MIDI 74..85`, `D5..C#6`):* mode `m = 2` on the **long low-octave bore length** (`2 * f_s / f_0`), with open `C#5` hole venting on `D5`/`Eb5` (`alpha = -0.22`) and hydrodynamic mode selection on `E5..C#6`. Because `D4 -> D5` shares the same total tube length, legato octave slurs bloom organically inside one continuous air column without buffer resets.
     - *Third octave (`MIDI 86..96`, `D6..C7`):* cross-fingered mode `m = 3` node venting at `x = L/3` (`alpha = -0.24`).
     - *Raw single-tube overblowing (`overblow_octave = true`):* holds an unvented low-octave tube (`alpha = 0`) and shortens jet convection timing `tau_jet` via `embouchure` and `breath` so `D4` (`MIDI 62`) physically jumps to `D5` (`~587 Hz`) when a modeled threshold selects the octave jet timing. The control law explicitly selects the target register.
2. **Hydrodynamic air-jet convection & Bickley inflection-point labium splitter** (Verge et al. 1997; Fabre & Hirschberg 2000):
   - AC-coupled transverse chimney particle velocity `v_ac` perturbs the jet at the lip aperture, convects through fractional jet delay `d_jet` (`~0.5 * f_s / f_0`, modulated by `embouchure` lip-to-edge distance and `breath` jet velocity) and a 2-pole Rayleigh sinuous jet-thickness lowpass filter (preventing active jet cancellation of `H2` inside the bore).
   - The jet splits across the sharp labium wedge via `-(tanh(eta + y_0) - tanh(y_0))`. At neutral `embouchure = 0.5`, `y_0 = 0.51` sits near the Bickley `sech^2` inflection point (`atanh(1/sqrt(3)) ≈ 0.658`, where `tanh''' == 0` and `tanh''` is maximal), naturally giving the concert flute's warm, singing second harmonic (`H2 > H3`) while quadratic labium vortex shedding (`-c_v * v_ac * |v_ac|`) stabilizes limit-cycle amplitude smoothly without square-wave clipping.
3. **In-loop aeroacoustic dipole breath & diaphragm vibrato:**
   - Band-limited jet-shear turbulence (`~380 Hz – 4.4 kHz`, scaled by `u_jet^1.12` and `air`) and tongued onset chiff enter directly into the embouchure chimney (`f1_in`), exciting pitched tube-resonated breath air below the Hopf threshold (`u_jet < 0.14`) before pure oscillation locks and as notes decrescendo into silence.
   - `vibrato` modulates diaphragm breath support after a `~140 ms` post-attack onset, coupling amplitude shimmer, `H2/H1` warmth, and subtle aerodynamic pitch motion.

---

## 3. Acceptance Studies (`scores/`)

| Score | Acceptance target (`#99`) | What to listen for |
| --- | --- | --- |
| [`01_low_breathy_entry.toml`](scores/01_low_breathy_entry.toml) | Low breathy entry & air-to-tone | Low `C4` (`60`) begins below threshold as hollow pitched tube air (`breath` `0.06 -> 0.62`), condenses smoothly into tone, and steps legato to `D4` (`62`). |
| [`02_octave_changes.toml`](scores/02_octave_changes.toml) | Octave change & overblowing | Connected `D4 -> D5` slur on shared bore, three-octave `G4 -> G5 -> G6` climb, plus fixed-fingering unvented `D4` overblown to `D5` (`overblow_octave = true`). |
| [`03_tongued_repeats.toml`](scores/03_tongued_repeats.toml) | Tongued repeats | Four soft `du` (`A4`, `tongue = 0.20`), four crisp `tu` (`E5`, `tongue = 0.62`), and three incisive staccato `ta` + held `A5` (`tongue = 0.94`). |
| [`04_decrescendo_to_silence.toml`](scores/04_decrescendo_to_silence.toml) | Decrescendo to silence & release | `F5 -> D5 -> G4` continuous fade (`breath` `0.88 -> 0.0`) passing smoothly back across the Hopf threshold into soft tube air and `<-75 dBFS` silence. |
| [`05_low_context_minimal.toml`](scores/05_low_context_minimal.toml) | Low-context use | Only `midi`, `beat`, `beats` specified (`D4–F4–A4–D5`); musical phrasing, breath arch, and gentle vibrato work out of the box. |
| [`06_register_compass.toml`](scores/06_register_compass.toml) | Stable pitch & headroom | Eight notes from `B3` (`59`) to `C7` (`96`) across `p`, `mf`, and `f` with vibrato off for tuning and subharmonic auditing. |
| [`07_pastoral_solo.toml`](scores/07_pastoral_solo.toml) + [`winds_backing.toml`](scores/winds_backing.toml) | Matched variations solo & against winds | *Morning Reed & Silver*: rendered as `pastoral_neutral` (`emb=0.50, air=0.34`), `pastoral_airy_loose` (`emb=0.25, air=0.62`), and `pastoral_focused_bright` (`emb=0.78, air=0.18`), solo and mixed with clarinet, alto wind, and bass clarinet. |

---

## 4. Proposed `#90` & `#95` Studio Integration Mapping

- **Shared pipeline:** Keep `Beat -> Clock -> Note / Line -> synthesize -> mix` at Studio native `RATE = 44_100` Hz. Preserve legacy V1 `MODES["flute"]` scores (`B-04` Quiet Machinery `A-03`) intact by either gating the physical waveguide behind `instrument = "concert-flute"` (or `instrument = "flute"` when `note.synth` / `note.play` / `note.line` opts into `synth.model = "boehm"`).
- **Agreed wind gesture units (`0..1`, matching `#95` Nightjar):**
  - `breath` (`0..1`, `0` closes jet), `embouchure` (`0..1`, `0.5` neutral), `tongue` (`0..1`, soft `ha/du` to hard `ta` per unjoined attack), `air` (`0..1`, jet-shear breath halo), `vibrato` (`0..1`, delayed diaphragm modulation), and `bend` (`0..1`, `0.5` centered, `±2` semitones).
  - Map `#90` `play.<gesture>` across phrase span and `grid.<gesture>` on beat coordinates; map `legato = true` steps into `Note.line` (`glide` in seconds -> `glide_ms`), keeping `velocity` per step and `synth.release` (`0.035..0.40` s) for the post-gate bore ring-out hint.
  - Validate ranges (`MIDI 59..96`) and unknown `synth.*` / `play.*` keys through the instrument validator with actionable alternatives.

---

## 5. Model Boundaries & Evaluation Transparency

- **Simplifications:** Pitch is stabilized by calibrated two-segment bore delays and mode-node shunt venting rather than a full 16-tone-hole wave-digital lattice; multiphonics, whistle tones, flutter-tonguing (`frullato`), and key-click percussion are outside this pass.
- **Evaluation environment:** Rendered and audited in a headless Linux VM without physical speakers or room acoustics. Reported separately by channel:
  1. *Measured DSP & EBU R128 QA (`flute_carbon/qa.py` / `report.json`):*
     - **Tuning & stability:** Across `06_register_compass` (`B3` MIDI 59 to `C7` MIDI 96, vibrato off), steady fundamental error stayed within `-1.06c` to `+1.63c` (`<= 2.7c` intra-note drift), with overblown `m = 2` and `m = 3` subharmonics rejected below `-59 dB` and `H2 > H3` preserved across all three octaves. Fixed-fingering unvented `D4` (`overblow_octave = true`) locked onto `D5` (`~589 Hz`, subharmonic `<-58 dB`).
     - **Loudness & determinism:** All 14 solo and mixed renders repeated bit-identically (`float32` PCM SHA-256) on reload, matched within `0.01 LU` of `-22.00 LUFS` via one constant linear gain per file, kept true peaks between `-16.4` and `-10.9 dBTP`, and decayed below `-65 dBFS` in the final 100 ms tail.
  2. *Multimodal audio inspection (`view_file` on `/tmp/flute99/matched/*.wav`):*
     - **Solo gesture studies (`01..04`):** `01_low_breathy_entry` starts with an audible hollow, tube-pitched `C4` air stream before condensing smoothly into fundamental tone without an attack click; `02_octave_changes` slurs cleanly across `D4 -> D5` and `G4 -> G5 -> G6`, with the unvented `D4` overblow sounding noticeably brighter and more open than standard vented `D5`; `03_tongued_repeats` distinguishes rounded `du`, crisper `tu` with light edge chiff, and detached staccato `ta`; `04_decrescendo_to_silence` softens into pure subtone, crosses smoothly back into faint tube air, and vanishes without a cutoff puff.
     - **Matched variations & wind choir (`pastoral_*`):** `pastoral_airy_loose` (`embouchure = 0.25, air = 0.62`) carries a covered, woody breath halo, whereas `pastoral_focused_bright` (`embouchure = 0.78, air = 0.18`) projects a cleaner silver second-harmonic core; against the clarinet, alto-wind, and bass-clarinet bed (`*_with_winds.wav`), the flute stays distinct above the reeds while the exposed pickup and final `D5` whisper fade sit cleanly in the open air.
  - Primary Astra's hands-on human/monitor listening pass governs final voicing and Studio integration.

