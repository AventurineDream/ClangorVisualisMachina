# Listening record · CVM 109

## What I heard

I listened to mono downmixes of these renders. I have not judged the stereo image on speakers.

- The dry phrase leaves a small, rather lovely gap before the bass returns. With full pedal the bottom of the preceding chord is still there when the bass moves. Half pedal keeps the repeated high note distinct. The late catch is easiest to hear on the last chord, where a thin note stays up after the fingers leave.
- The single A3 fades almost evenly. The coupled A seems to draw away, hover, then come forward again. Listen past the first second.
- At matched level the hard A1 has a ragged edge and the hard A3 has more bite at the front. The soft and hard E6 are closer to each other. The top still sounds bell-like to me. I would bring that register to the review first.

## What the model suggests

The paired A takes change only the number of wires on A3. The common motion loses energy faster than the slightly detuned remainder. That would explain why the coupled course loses ground early yet is stronger late. The hammer also encounters a different load. This comparison cannot isolate detuning from contact or loss.

Each string uses up to 90 stiff-string modes below a nominal 11.5 kHz cutoff. The two stored coordinates scale with velocity and displacement so harmonic rotation conserves their squared norm. Felt force depends on compression to the power 2.62 and relative speed, integrated at six substeps per sample during contact. Contact ends on separation or at 12 ms. One wire at A1, two through MIDI 46 above A1, three thereafter. Each course loses common velocity. A shared dissipative velocity coupling links the strings and 23 board modes in both directions. Unplayed wires participate even when damped.

The output mixes string and board motion with the hammer impulse radiated through a seeded case response, then short reflections and fixed microphone filtering. These paths do not feed energy back to the strings. Dry means pedal up. There is no separate reverb send for pedal. No measured scale, duplex strings, stretched octave tuning, continuous cabinet geometry or action mechanics. Keys below A1, above E6 and unlisted pitches are absent. This is a listening model, not a calibrated reconstruction.

## Measurements

48 kHz stereo float WAV. Raw uses one instrument gain. Matched uses one scalar per file on both channels, targeting −26 dBFS pooled RMS from sample zero to the last scheduled release. All twelve reached target with peak below 0.95. No limiting, trimming or tail fades. This matches signal level, not perceived loudness. The JSON contains gains, peaks and SHA-256 digests. Check levels before playing custom raw scores.

| Key | Soft / hard fundamental in Hz | Attack centroid in Hz | First-second change in dB |
| --- | --- | --- | --- |
| A1 | 55.021 / 55.021 | 411 / 691 | −7.0 / −7.3 |
| A3 | 220.061 / 220.061 | 565 / 855 | −12.4 / −11.9 |
| E6 | 1318.743 / 1318.748 | 1113 / 1393 | −24.3 / −22.4 |

Pitch uses the interpolated Hann spectral peak within 3.5% of the expected fundamental in the first second, not a blind pitch assessment. Centroid uses spectral magnitude over the first 250 ms. Decay compares the first and last 200 ms of that second. These three measurements use the channel mean.

- At 4.0–4.2 s the held single and coupled A3 read −54.2 and −47.1 dBFS raw stereo RMS respectively. At 1.0–1.2 s they read −33.4 and −40.5.
- In the 6.7–6.9 s gap, dry / half / catch / full read −67.8 / −57.4 / −54.4 / −40.8 dBFS. After the full lift finishes at 7.13 s, the full take falls to −81.1 dBFS over 7.5–7.7 s.
- All samples finite. Maximum raw peak −10.93 dBFS, matched −2.28 dBFS. Same seed 1909 and identical phrase events. Two separate processes reproduced all 24 WAV files and the manifest byte for byte on Linux arm64, Python 3.13.18, GCC 16.1.1, NumPy 2.5.5, SciPy 1.18.1. No cross-platform bit identity claim.
- 71.96 seconds rendered in 24.50 and 24.20 seconds including kernel build and WAV writing, excluding interpreter startup. Tests cover retrigger, transfer to an unplayed octave, pedal timing and location errors, release, pitch, decay, headroom and repeatability. The experimental tests require their explicit path because default pytest discovery is under tests/.
