# One player across a wind part

Play [Carry the air](examples/wind-players.toml) with
`uv run --frozen cvm mix docs/examples/wind-players.toml --output ../river`.
The jet stops at 2.5 s. The same player draws breath and takes up bass clarinet
at 3.4 s. Try moving the second attack to 2.5 s and compare remaining air.

Add a table to the score using the exact member name, including spaces.
On a rig keep the assigned instrument. For example, try this on Velvet Acacia.

```toml
[players."Olin Reed"]
body = "tidal"
fill = 0.85
inhale_sound = 0.6
```

Each member has one continuous reserve. Use separate members for overlapping
parts. A new note spends the air left by the last attack. Leave actual gaps to
refill. Use legato on supported phrases for one continuous attack. Solo and
audition keep the lead-in to the requested window.

| Instrument | Sounding MIDI | Entry |
| --- | --- | --- |
| concert-flute | 59–96 | Carbon jet, automatic player |
| trumpet, trombone, tuba | 52–82, 40–72, 28–58 | Automatic player, C99 compiler `cc` required. Lower brass are preliminary lip and bore profiles. |
| sax | alto 49–81, tenor 42–74, baritone 36–69, bass 30–62 | Select `synth.model` and add the player table |
| blackthorn | See [Blackthorn](blackthorn.md) | Choose soprano or bass and add the player table |
| flute, tenor-sax, baritone-sax, clarinet, bass-clarinet | 59–96, 42–74, 36–69, 50–91, 34–79 | Add the player table to route the older part to the corresponding physical voice |

Existing scores without a player table retain their old sound. An empty table
opts in. Concert flute and brass accept `breath`, `tongue`, `embouchure`,
`air` and `bend` on synth or performance curves. Use the appropriate
[reed](nightjar.md) controls for saxes and clarinets.

## Direct the performance

Choose `body` or independently borrow a `habit` from rowan, mica, ember,
choirboy, deep-diver, last-set, thin-air or tidal. Default body is rowan.
Use 0–1 for initial `fill`, `motion`, `inhale`, `inhale_sound`, `throat`
and `cough`. The optional `vowel` is ah, oh, oo or ee. Muting the intake sound preserves the refill. Set `smoke`,
`rasp`, `tension` and `aperture` as levels or increasing absolute beat/value
pairs. These are fictional musical controls. Cough defaults off. It raises
the chance of a reflex on susceptible holds. A separate unsigned 32-bit
`cough_seed` changes that draw. Closure interrupts playing and expulsion
spends air. No pressure means no extra cough sample.

Forecast the exact score without running instrument audio. Pass its BandRig
as the second argument to load for a rigged score.

```sh
uv run python - <<'PY'
from pathlib import Path
from clangor_visualis_machina.studio.score import PerformanceScore
from clangor_visualis_machina.studio.winds.session import forecast
print(forecast(PerformanceScore.load(Path("docs/examples/wind-players.toml"))))
PY
```

The Studio package carries a pinned copy of the shared player and lip solver
from `experiments/brass-astra2` and the jet from `experiments/flute-carbon`.
The experiments retain their own standalone file formats and listening tests.


## Repeat the cough comparison

From the root with the development environment ready, run this on a held D4.
The two passes use the same air and fold clocks with different direct sound.
Seed 3 gives a single release and seed 17 a pair.

```sh
PYTHONPATH=experiments/flute-carbon:experiments/brass-astra2 uv run python - <<'PY'
from scipy.io import wavfile
from wind_pass import held
for seed in (3, 17):
    for version, args in [("03", dict(shaped_throat=True)), ("04", dict(studio=True))]:
        wave, report = held("ember", seed, **args)
        print(seed, version, report["reflex"])
        with open(f"../ember-{seed}-{version}.wav", "xb") as dest:
            wavfile.write(dest, 44100, wave.astype("float32"))
PY
```
