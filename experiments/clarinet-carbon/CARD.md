# Clarinet (Carbon Sandbox Prototype · V2 #97)

- **Scope:** Standalone ordinary Bb soprano clarinet (`experiments/clarinet-carbon/`).
  Advisory sandbox only — touches no shared Studio code or band scores; requires an
  Astra performance and listening review (#96 / #89) before any production adoption.
- **Concert range:** Sounding `MIDI 50..91` (`D3` 146.8 Hz to `G6` 1568.0 Hz).
  - *Chalumeau & Throat (`50..68`):* fundamental quarter-wave cylinder (`m=1`, vent closed);
    hollow, dark odd-harmonic core (`H3/H1 ~ -9 dB`, `H2/H1 < -26 dB`).
  - *Clarion (`69..82`):* long bore overblown at the twelfth (`m=3`) via passive 3-port
    register vent at `x = L/3`; clear, singing woodwind focus (`<= 2.5c` steady error).
  - *Altissimo (`83..91`):* fifth-mode venting (`m=5`) at `x = L/5`; bright, pure upper line.

## Tiny Local TOML Score Input (`adapter.py`)

```toml
title = "Minimal phrase"
tempo = 84 # optional BPM when using beat/beats (default 96; 44100 Hz mono)
notes = [
  { midi = 53, beat = 0.0, beats = 2.0, velocity = 0.35 },
  { midi = 69, beat = 2.0, beats = 2.0, velocity = 0.72, legato = true, breath = [[0.0, 0.45], [0.7, 0.95], [1.0, 0.0]] },
]
```

- **Fields:** sounding `midi` (`50..91`), `time` (s) or `beat`, `duration` (s) or `beats`,
  `velocity` (`(0, 1]`), optional `articulation` (`"tongued"` | `"legato"` | `"staccato"`
  or `legato = true`), and optional `breath` (`[b0, b1, ...]` or `[[u, level], ...]` in `[0, 1]`).
- **Simple default:** Omit `breath` for a natural player arch scaled by `velocity`; tonguing
  damps the reed aperture briefly (~16 ms) while keeping lung pressure supported.

## Playable Envelope, Limits & Commands

- **Dynamics:** `velocity >= 0.10` speaks above Hopf threshold (`0.18` soft `p`, `0.54` `mf`,
  `0.94` `f`, peak `-5.1 dBFS`, `0` clips). Below `0.10`, sub-threshold breath air only.
- **Break note:** Ascending slurs (`68 -> 69`) lock in `4–8 ms`; loud descending slurs
  (`72 -> 68`) take `52–96 ms` for trapped `m=3` energy to clear the unvented throat bore.
- **Render 14 dry WAVs outside Git:** `uv run python experiments/clarinet-carbon/run.py --suite`
- **Verify tests:** `uv run pytest experiments/clarinet-carbon/tests/test_clarinet_carbon.py`
