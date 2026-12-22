# Clerestory and What the Sill Kept · third voicing for CVM 109

## What I heard

I listened to mono downmixes. I have not judged the stereo image on monitors.

- With the same moving pedal the first voicing left a high, rather exposed line behind the final chord. In this pass I can still follow a low A after the fingers leave. The brief break before A1 at 3.26 s matters to me as much as the longer ending.
- The single A3 hangs almost level in pitch. The group of three starts with a stronger edge, recedes and swells a little as it settles. The hard A1 has a rougher front. In Clerestory, the first soft E6 sounds rounder to me now. The firmer E6 over A1 still has a trace of chime. I would leave that contrast in for the listening pass.

## What I changed and why

### Treble

The earlier soft E6 still rang when I bypassed the case. I tried changing effective hammer mass, felt contact width, stiffness and additional high-mode losses. I kept only two changes. From E5 to E6 the effective mass tapers smoothly to 64% of the former value and the felt patch spans more of the speaking length. Only the two upper study keys, A5 and E6, use this taper. The unstruck wires, board, pedals and microphone paths are unchanged.

To compare, play the same `clerestory.toml` on fork commit `f098c65b7bbdaf17fe54d8a006bd84171da5cd0e` and here. For isolated E6, the octave relative to the fundamental changed from −2.74 to −18.51 dB soft and −8.36 to −12.43 dB hard. The test measures 15–175 ms after onset with a Hann window on the channel mean, reading spectral peaks within 15 Hz of 1319 and 2639 Hz. This balance is a clue to the glassy sound, not a direct measure of it. All five pedal takes, both A3 holds and the A1 and A3 strike pairs remained byte-identical to the previous listening pack in both raw and matched form.

### Body and pedal

The earlier full take began returning the pedal only 580 ms after the last key-up. Even with this removed, the lower partials fell away quickly. I reduced the bridge loading on low modes, narrowed the spread between wires and revised the low-frequency response. I also let a little energy pass into a second direction of vibration and back. These changes were voiced together. The comparison tests their combined effect.

The default gesture is a sequence of pedal positions in seconds. The score interpolates linearly at 48 kHz. A held key clears its own damper. Otherwise each key follows the pedal with different lift and return times. Lower dampers clear sooner on the way down with the foot. As the foot rises, the higher ones touch first. Partial contact darkens the sound because upper modes lose energy faster. A second press can spare the motion that remains. No sample is looped or restarted by the pedal.

Each wire uses up to 90 stiff-string modes below a nominal 11.5 kHz cutoff. Felt force depends on compression to the power 2.62 and relative speed, integrated at six substeps per sample for up to 12 ms. The voicing uses one wire at A1, two above A1 through MIDI 46 and three thereafter. Per partial, a rotation exchanges energy between the group's in-phase motion and a slower-decaying transverse mode. The 23 board modes and all wires share a dissipative bridge connection. Unplayed wires can respond sympathetically.

The seeded case response, three broad low-frequency resonances, short lid paths and diffuse return color the output only. The reflection kernel ends at 1.6 seconds. The transverse mode is shared per partial within a key. Geometry, losses and travel are approximations. No measured scale, stretch tuning, duplex strings or full key action. Only the listed 18 pitches are present. All are damped, even E6. No live pedal input or Studio changes.

## Measurements

What the Sill Kept uses seed 1909 and the same 18 attacks in all five gestures. Full begins its return at 11.60 s. Moving begins its last return at 8.93 s. The keys are all up by 6.38 s. Render through 14.38 s.

For an A/B, use this revision's absolute path to `sill.toml` as `--score` in both the earlier fork commit `141d2936d3d4087e87840342a1e8f9fc94a3a1fa` and this checkout. Use each version's own instrument. After matching stereo RMS through 6.38 s, the new take measures 3.67 dB higher overall and 14.45 dB higher in the 43–166 Hz band over 6.38–9.38 s. The band was measured by filtering each entire stereo file with a sixth-order SciPy Butterworth bandpass before taking the window. This measures a change in spectral balance, not a rating of realism.

| Gesture | Raw RMS at 6.7 s | 8.5 s | 10.3 s |
| --- | ---: | ---: | ---: |
| Dry | −58.8 | ≤−180 | ≤−180 |
| Half | −46.5 | −68.2 | −82.5 |
| Catch | −45.5 | −52.7 | −99.7 |
| Moving | −34.8 | −40.7 | −47.7 |
| Full | −31.9 | −36.2 | −42.2 |

Levels in dBFS over the following 200 ms. At 4.0 s the held A3 reads −36.3 single and −40.8 coupled. This pair changes both hammer load and unison motion.

| Key | Soft / hard fundamental in Hz | Attack centroid in Hz | First-second change in dB |
| --- | --- | --- | --- |
| A1 | 55.011 / 55.011 | 418 / 706 | −3.2 / −3.4 |
| A3 | 220.001 / 220.001 | 619 / 897 | −6.5 / −6.9 |
| E6 | 1318.507 / 1318.507 | 1104 / 1333 | −19.1 / −18.7 |

Pitch uses the interpolated Hann spectral peak within 3.5% of the target in the first second. Centroid uses spectral magnitude over the first 250 ms. Decay compares the first and last 200 ms of that second. These use the channel mean.

- 48 kHz stereo float WAV. One fixed raw gain. The matched files use one factor per take across both channels from start through the entire tail. All reach −26 dBFS pooled stereo RMS from sample zero to the last key-up. No limiting, trimming or tail fades. All samples finite. Maximum peak −7.89 dBFS raw and −5.62 dBFS matched. The JSON includes gains, levels and SHA-256 digests.
- Two independent processes reproduced 28 WAVs and the manifest byte for byte. 114.30 seconds of sound rendered in 53.41 and 53.58 seconds including kernel build and WAV writing on Linux arm64. No cross-platform bit identity claim.
- The 24 scoped tests include treble balance and touch, re-strikes, transfer to an unplayed octave, pedal timing, a long bass hold, partial return and re-press, malformed gestures, pitch, decay, headroom and repeatability. Run the explicit test path on the card.
