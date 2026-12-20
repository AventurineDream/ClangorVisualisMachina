# Lantern moth · #101

An invented insect for Astra’s isolated study. Listen on stereo with the volume low at first. The approach at 5.6 s gets louder. From the repository root with Python 3.11+, uv and FFmpeg, use fresh output folders outside Git.

```sh
for mode in body flight song
do
  uv run --frozen python tools/moth/lantern.py tools/moth/flight.toml "../moth-$mode" --scale "$mode"
done
uv run --frozen cvm mix docs/examples/lantern.toml --output ../paper-wing
uv run --frozen pytest tools/moth
```

Start the song and backing at the same sample. The dry files have individual headroom trims recorded in trace.json. Use one constant gain per file for comparisons. The flight takes ten seconds. Lift from the left, hover, pass the listener, land on the right. Each mode uses the same positions, seed and wing motion.

- In flight.toml each waypoint gives take fraction, sideways position in meters, height, depth, wing cycles/s and effort (0–1). The listener is at (0, 0.8, 0). Keep depth above 0.25 m. The position is choreographed and the model estimates loads along it. It does not solve self-sustaining flight.
- A sinusoidal hinge drives a tip 43 mm from the body. Its estimated speed squared, a 14.5 cm² reference area and stronger downstroke produce a load proxy. A periodic derivative supplies three tone components. Gated turbulence drives four damped body modes. Three short taps mark a landing. Each ear gets separate travel time, distance loss and panning. The 1.6 g mass, 86 mm wingspan, area, radiation levels and resonances are design choices. No species or calibrated acoustic claim.
- **body** keeps the wing rate. **flight** moves the periodic readout up three octaves. **song** replaces that readout with one line of [beat, beats, sounding MIDI, velocity], adds a small pitch ripple and brings up the fundamental. Rustle and body vibration stay at the physical stroke rate. Changing range adds a small pitch shift at the listener.
- Stereo output is 44.1 kHz from 2× synthesis with polyphase downsampling. trace.json samples the controls and derived motion at 300 Hz, including pre-gain peak and source frequencies before travel. Edit one row and rerender. Keep takes within 24 seconds and notes monophonic. Shared Studio registration awaits a listening decision.

## Porchlight Waltz

```sh
uv run --frozen python tools/moth/waltz.py ../waltz
```

The first four seconds of Lantern-Call-AB.wav play the bare call. At 4.5 seconds the same notes take the same path with gestures enabled. Both halves use one constant gain each, matched with FFmpeg. Porchlight-Waltz.wav plays the full 22 seconds. The gold voice asks from the left, blue replies at 4 seconds and they trade sides. Listen for the two landings. The duet uses only these two instances of Lantern.

Edit [gold](lantern-waltz.toml) or [blue](answer.toml) and run again into a new folder. For a single voice use the original CLI above with that file and `--scale song`. Remove the optional joins and play table for the original articulation. Neither affects the body or flight scales.

- Put `joins = [[1.5, 0.11]]` **before** `[play]` to slide into the note at beat 1.5 over its first 110 ms. The previous note must touch it. The two share a continuous pitch and velocity transition. Choose 10 to 350 ms within the arriving note.
- Each optional play curve takes 2–128 increasing [beat, value] points. Leave at least 0.001 beat between points. The first and last values hold beyond the curve. Center (0.5) is neutral on all three.
- **bend** sweeps from two semitones below to two above the sung pitch. Try flattening the curl at beat 2.3. Flight still adds Doppler.
- **glow** shifts power from the fundamental into the upper partials. Set the peak at beat 2.4 to 0.1 to round off the high note. Equal partial power can still sound louder or softer.
- **pulse** deepens the amplitude ripple in time with the wing. At zero only the pitch ripple and underlying wing sounds remain as flutter cues. Try raising beat 1.7 to 0.9 to make the tremble arrive earlier.
