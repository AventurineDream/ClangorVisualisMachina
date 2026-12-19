# Strings listening notebook

Local review for issues #81–87, based on `v2/strings-and-guitars` at
`d5d582331c1221b0d9b251b8f82918176f84ffe8`. No album, external recording,
sample library or third-party instrument was used. The original Afterlight
study and the initial local setup, body, electric, performance and listening
drafts were the starting point. The editable material is in
[`tools/strings`](../tools/strings). See the [player guide](strings.md).

## At the Weir III · six notes in four strokes

The review film opens with the previous solo from `2cb1f70`. At 5.6 seconds
the violin repeats the same notes and onsets. C leads into E under one
up-bow. D and B share a down-bow. Listen for the last A to swell, steady
and recede. The high E still has a reedy edge in isolation.

Both solos measure −20 LUFS in the PCM comparison. This take changes
both the playing and the modeled instrument. On the solo, six bows,
split section and first violins, the plate thickness goes from 2.65 to
2.74 mm and damping from 0.93 to 1.14. On the last A, power at 780–5000 Hz
relative to 380–520 Hz rises from −13.7 to −8.5 dB. This measures how much
upper detail comes through, without attributing it to either change alone.
The estimate sums both channels of a Welch spectrum with 4096-sample windows
from 3.28 to 4.32 seconds in each 32 kHz solo.

Six violins enter at 11.2 seconds. At 16.8 seconds three of the six pluck
every note while the other three keep the slurs. The chamber answer
begins at 22.4 seconds. Only the first violin part changed in the answer.
All six other dry parts matched the previous render sample for sample,
including both bass lines. The 56-second command-line study keeps the
original two plucked examples in place of the film's earlier solo.

## At the Weir II · bow and bass revision

The first cut had a bright, almost brass-like onset. A slower bow catch
and lift, a moving contact point and a softer transfer of high partials
to the bridge give the sustain more space. An early trial added too much
hiss. The current stroke keeps more of the grain in the changing speed
of the hair. The solo violin can still sound a little flute-like.

The 32 kHz masters from `2432fb9` and this revision have identical opening
pizzicato PCM. With both solo bow excerpts at −20 LUFS, the energy ratio
of 1.5–5 kHz to 400 Hz–1.5 kHz fell from −11.5 to −16.3 dB. The same ratio
for six bows fell from −10.0 to −16.2 dB. These measurements use Welch
spectra over the full 5.6 seconds with 4096-sample windows and summed
channel power. They describe a change in brightness, not acoustic accuracy.

In the isolated low strings, listen for the held A in the cellos after
the first bass attack. The central 80% of the estimated cello pitch spans
about 65 cents, up from 35 cents in the original. That estimate uses
the left channel of the two dry cellos at 3.76–4.91 seconds in the chamber
score, a 100–120 Hz bandpass and the phase change over 10 ms intervals.
The two performances interfere, so the span differs from the depth set
on each individual player.

### Listening guide

The first five readings share a melody and room. Each measures −20 LUFS.
Listen to the release of the last A in the plucked pair and the width
of the high E in the bowed pair. The dry solo sound can still be reedy.
The section gets its spread from separate performances with small differences
in attack, tuning and resonance. In the mixed reading a short fingertip
attack sits on the front of the slower bow stroke.

At 28 seconds the harp and two cellos open a new phrase. One double bass
and three violas pluck while the other bass sustains the roots with a bow.
Three second violins arrive before
four first violins take the tune. The final C sharp in the second violins
turns A minor toward A major. The arrangement measures −17.00 LUFS with
a peak estimate of −2.24 dBFS in the 32 kHz mix. The harp and violin are
synthesized estimates. No acoustic reference was used for calibration.

## Earlier studies

1. **Serein** has three independent parts, each recalled by name. The cello
   arrives between two guitar attacks. The steel answers at 3.62 seconds and
   bends against a sustained cello note. Listen for the final harmonic at
   16.22 seconds. The stereo mix has a short seeded room. The raw stems and
   dry study folders have no room effect.
2. **Afterlight** repeats the same seven notes and D string at two contact
   points for both gestures. The original bow was very regular. The first
   friction experiment hissed and played a pitched note only on release.
   Making load follow speed and string impedance restored sustained motion.
   On the viola, a high partial could take over during D–F. A small starting
   deflection and extra damping above the fundamental helped. Sustained bows
   can still sound reedy, especially when playing close to the bridge.
3. **Undertone** uses one overlapping register for viola, cello and bass. Violin plays an octave higher.
   In `arco`, listen to the reversal halfway through the long E. In `range`,
   compare attacks, tremolo and the lowest course. The bass and cello still
   sound close at the same pitch. Short spiccato and slap are approximations.
4. **Hinge** uses an upstroke, two muted notes and a connected slide. Listen
   to a single edit against the OM, then the cavity edit against the DI
   Telecaster. The stock electrics include the player's default pickup.
   The DI group holds the mini pickup fixed. The C6 lap steel uses **Tide**
   in both sets, so compare it only with itself. All pickup comparisons use
   the same Telecaster and score.

## Reproduce

Run at the checkout root in a new destination. The studies command double
renders every dry stem and stops on a sample mismatch. The private key
changes on each new session. The music, unlike the trial ordering, is seeded.

```sh
uv sync --frozen --group dev
uv run python tools/strings/studies.py ../studies --jobs 4
uv run python tools/strings/serein.py ../Serein.wav
uv run python tools/strings/serein.py ../repeat.wav
cmp ../Serein.wav ../repeat.wav
uv run python tools/strings/listening.py qa ../Serein.wav
uv run python tools/strings/listening.py report ../studies/session
uv run python -m clangor_visualis_machina.registry
uv run pytest tests/test_studio_strings.py tests/test_string_family.py tests/test_studio.py tests/test_studio_rigs.py tests/test_tin_pail_hepcats_sound.py tests/test_velvet_acacia_sound.py
uv run ruff format --check && uv run ruff check && uv run pytest
```

`report.json` gives per-take measurements. `raw` contains native-level float
WAVs. Start with `dry` and `mix`, which have been matched separately by gated
K-weighted loudness with a constant gain per file. A fourfold resampling
peak estimate can lower the common target. Mixes add the same two quiet
panned parts within a comparison group. These are listening aids.

## Measurements

At 44.1 kHz on Linux arm64, 61 dry double renders agreed exactly and
57 stereo excerpts were generated. All samples were finite. The two
Serein WAVs were byte-identical.

| Check | Result |
|---|---|
| Raw levels | −45.63 to −21.80 LUFS, highest estimated peak −1.97 dBFS |
| Matched dry | −23.356 LUFS, ≥1.00 dB estimated headroom |
| Matched stereo | −23.000 LUFS, ≥3.74 dB estimated headroom |
| Stereo channel correlation | 0.946–0.972, predominantly centered, mono fold retained the lead |
| Serein | −19.36 LUFS, peak estimate −2.00 dBFS, L/R correlation 0.781, mono RMS −23.17 dBFS |
| Transients | Dry crest factor 15.0–25.9 dB. Largest adjacent sample step 0.173 or less |
| Afterlight open D3 | First pitch estimates 146.83–146.91 Hz, expected 146.83 |
| Afterlight release | Bridge bow raw RMS about −62, −86, −104 dBFS in 250 ms windows at 5.94, 6.94 and 7.94 s |
| First-render CPU | 1.02–2.09 s per dry file, 90.61 s total excluding repeats, mix and analysis |
| Memory | Peak observed worker RSS 105.55 MiB. Parent and other workers excluded |
| High-frequency screen | Raw power above 0.45 times sample rate below 9 × 10⁻¹² of total in this set |

The high-frequency screen does not catch all folded energy. A separate
16/44.1/96 kHz check of A5 on viola, D3 on cello, E1 on bass and E5 on
OM and Telecaster found no nonfinite samples. The viola's second harmonic
was stronger than the fundamental by up to 14.7 dB at 96 kHz. Bow friction
remains sample-rate sensitive. Pitch hints are for single tones and may
be missing or misleading for chords, impacts and weak fundamentals.

The focused Studio and legacy selection passed 68 tests. Registry checked
22 documents and album folders with no problems. The full strings checkout
passed formatting and lint. Pytest reported 1,872 passed, 9 skipped, 1 failed.
The pre-existing menubar tray test's private D-Bus daemon could not bind a
socket in the sandbox. The suite used the existing locked Python environment
and a temporary home with DejaVu Sans Mono. The final trio script was
checked separately by lint, formatting, listening and double rendering.

## Method and open questions

The standing-wave model shares string physics with the initial study.
A bounded velocity impulse attempts to stick hair to the string. Sliding
friction falls with relative speed. The attack assist favors the lowest
available mode and is omitted for explicit force curves. Pitch and spatial
parameters update about every 3 ms, while bow speed and force are sampled
at audio rate. Pitch travel preserves modal state, with energy removed from
modes that leave the passband. The body and strings share a dissipative
rank-one load. Separate radiation filters add plate color and contact noise.
Dimensions, stock and transducer coefficients are engineering estimates.
No empirical instrument calibration or guarantee of alias-free output.

For an unlabelled comparison, give the listener only `session/blind`.
Keep `session/private` separate until ratings are saved. Rate realism and
expression from 1 to 5 or leave blank. Give A, B, tie, or leave preference
blank. Save conditions, counterexamples and uncertainty. Use the report
command with one or more completed CSV paths after the session path.

A model listening pass used six-second excerpts downmixed to mono at
24 kHz with labels hidden. The listener had already heard some sources.
The first three judgments favored the fingerboard bow's fuller opening,
the cello's turn into the sustained note, and a tie between cedar and
spruce. The bridge position separated short notes better. These are
internal observations, with no independent listener or professional
reference. The seven other trials remain unrated.

For external comparisons, keep licensed files outside the checkout.
Prepare matched performances at the same register, length, sample rate,
channel layout and signal chain. Copy the structure of `pairs.json` in a
private directory, recording source path, provenance and usage rights.
Use `uv run python tools/strings/listening.py pack ../pairs.json ../comparison`.
No external comparison or claim of superiority has been made.

The one-line guide test is scripted. A fresh performer has yet to try
the guide without help. Record their name or chosen credit, intended
phrase, time to first playback, corrections and points of confusion.
Shared preset integration and human listening remain open before sign-off.
