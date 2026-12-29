"""Open-open digital-waveguide Boehm concert flute with hydrodynamic jet-labium drive.

Physical basis:
- Bidirectional open-open cylindrical bore (Coltman 1968; Benade 1976; Fletcher &
  Rossing ch. 16): two delay-line segments separated by a zero-delay 3-port register /
  cross-fingering vent shunt junction, terminated at both the embouchure chimney and
  the open tone-hole lattice by inverting lowpass pressure-release reflections.
  First-octave notes (MIDI 59..73) oscillate on fundamental mode m=1; second-octave
  notes (MIDI 74..85) overblow mode m=2 on the long low-octave tube length; third-octave
  notes (MIDI 86..96) use cross-fingered mode m=3 venting at x = L/3.
- Hydrodynamic sinuous air jet & asymmetric labium splitter (Verge, Fabre, Hirschberg &
  Wijnands 1997; Fabre & Hirschberg 2000): AC-coupled transverse chimney particle
  velocity perturbs the emerging jet sheet, convects across the lip-to-labium distance
  through a fractional jet delay and 2-pole Rayleigh sheet-thickness filter, and splits
  across the labium wedge with a Bickley jet offset (y0 = 0.51 at neutral
  embouchure, favoring H2 over H3). Quadratic vortex-shedding
  loss (-c_v * v_ac * |v_ac|) at the labium edge stabilizes the limit cycle smoothly.
- In-loop aeroacoustic dipole turbulence & cycle-locked edge hiss: jet shear noise enters
  at the embouchure chimney so sub-threshold breath (below the Hopf bifurcation) excites
  pitched, hollow tube-resonated flute air before pure tone locks and during fade-outs.
"""

from __future__ import annotations

import math
from array import array
from dataclasses import dataclass

import numpy as np

from .adapter import FluteNote, FluteScore, eval_curve


@dataclass(frozen=True, slots=True)
class FluteParams:
    """Physical constants for the Boehm concert flute waveguide."""

    # Passive round-trip reflection target at low and high ends of the compass.
    rt_gain_low: float = 0.936
    rt_gain_high: float = 0.924
    # Hydrodynamic boundary reactance trim (samples per round trip at 44.1 kHz).
    reactance_trim_low: float = 0.20
    reactance_trim_high: float = 0.05
    # Labium quadratic vortex-shedding damping coefficient.
    vortex_damping: float = 0.22
    # Jet pressure drive scale and output calibration (headroom >= 3 dB at ff).
    jet_drive_scale: float = 0.32
    output_gain: float = 0.56
    # Opt in to slightly unsettled upper-register jet transit and escaping air.
    upper_air: float = 0.0
    vent_switch: bool = False


def _smoothstep(x: float) -> float:
    """Cubic Hermite ease curve clamped to ``[0, 1]``."""
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    return x * x * (3.0 - 2.0 * x)


def _one_pole_phase_delay(a_pole: float, omega: float) -> float:
    """Phase delay in samples of ``(1 - a) / (1 - a z^-1)`` at ``omega``."""
    if omega <= 1e-9 or a_pole <= 0.0:
        return 0.0
    if omega >= 0.98 * math.pi:
        omega = 0.98 * math.pi
    return math.atan2(a_pole * math.sin(omega), 1.0 - a_pole * math.cos(omega)) / omega


def _one_pole_mag(a_pole: float, omega: float) -> float:
    """Magnitude response of ``(1 - a) / (1 - a z^-1)`` at ``omega``."""
    return (1.0 - a_pole) / math.sqrt(
        max(1e-12, 1.0 - 2.0 * a_pole * math.cos(omega) + a_pole * a_pole)
    )


def _lagrange3_response(delay: float, omega: float) -> tuple[float, float]:
    """Return ``(magnitude, phase_delay_error_samples)`` of 4-tap cubic Lagrange."""
    k = int(delay)
    d = delay - k
    c0 = -(d * (d - 1.0) * (d - 2.0)) / 6.0
    c1 = ((d + 1.0) * (d - 1.0) * (d - 2.0)) / 2.0
    c2 = -((d + 1.0) * d * (d - 2.0)) / 2.0
    c3 = ((d + 1.0) * d * (d - 1.0)) / 6.0
    re = (
        c0 * math.cos(omega * (k - 1))
        + c1 * math.cos(omega * k)
        + c2 * math.cos(omega * (k + 1))
        + c3 * math.cos(omega * (k + 2))
    )
    im = -(
        c0 * math.sin(omega * (k - 1))
        + c1 * math.sin(omega * k)
        + c2 * math.sin(omega * (k + 1))
        + c3 * math.sin(omega * (k + 2))
    )
    mag = math.hypot(re, im)
    phase = -math.atan2(im, re)
    while phase < delay * omega - math.pi:
        phase += 2.0 * math.pi
    while phase > delay * omega + math.pi:
        phase -= 2.0 * math.pi
    return mag, phase / omega - delay


@dataclass(frozen=True, slots=True)
class _BoreSetup:
    """Calibrated waveguide delays and filter poles for an instantaneous state."""

    d_seg1: float
    d_seg2: float
    d_jet: float
    a_end: float
    a_emb: float
    a_jet: float
    r_bore: float
    vent_alpha: float
    jet_comp: float
    air_delay: float
    reg_norm: float


def _calibrate_state(
    midi: float,
    embouchure: float,
    u_jet: float,
    bend: float,
    overblow_octave: bool,
    sr: int,
    params: FluteParams,
) -> _BoreSetup:
    """Solve exact bore and jet delays for sounding MIDI, embouchure, and jet speed."""
    # Bend covers ±2 semitones around 0.5; embouchure roll/cover shades ±8 cents.
    effective_midi = midi + 4.0 * (bend - 0.5) + (16.0 / 100.0) * (embouchure - 0.5)
    f_tube_base = 440.0 * (2.0 ** ((effective_midi - 69.0) / 12.0))

    if overblow_octave:
        # Hold the unvented first-octave physical tube length (vent_alpha = 0);
        # when embouchure + jet speed cross the Strouhal octave threshold, jet
        # convection timing targets 2 * f_tube_base and overblows m=1 -> m=2!
        overblow_drive = 0.55 * embouchure + 0.45 * u_jet
        sounding_hz = (2.0 * f_tube_base) if overblow_drive >= 0.62 else f_tube_base
        mode_for_tube = 2.0 if overblow_drive >= 0.62 else 1.0
        vent_ratio = 0.5
        vent_alpha = 0.0
    elif midi < 73.5:
        sounding_hz = f_tube_base
        mode_for_tube = 1.0
        vent_ratio = 0.5
        vent_alpha = 0.0
    elif midi < 85.5:
        sounding_hz = f_tube_base
        mode_for_tube = 2.0
        vent_ratio = 0.5
        # Open C#5 vent hole on D5/Eb5; lighter hydrodynamic mode assist on E5..C#6.
        vent_alpha = -0.22 if midi < 75.5 else -0.15
    else:
        sounding_hz = f_tube_base
        mode_for_tube = 3.0
        vent_ratio = 1.0 / 3.0
        vent_alpha = -0.24

    omega_s = 2.0 * math.pi * sounding_hz / sr

    fc_end = min(0.43 * sr, 1950.0 + 1.95 * sounding_hz)
    a_end = math.exp(-2.0 * math.pi * fc_end / sr)
    fc_emb = min(0.44 * sr, 2500.0 + 2.15 * sounding_hz)
    a_emb = math.exp(-2.0 * math.pi * fc_emb / sr)

    fc_jet = min(0.41 * sr, max(240.0, 0.96 * sounding_hz * (0.86 + 0.28 * embouchure)))
    a_jet = math.exp(-2.0 * math.pi * fc_jet / sr)

    d_end = _one_pole_phase_delay(a_end, omega_s)
    d_emb = _one_pole_phase_delay(a_emb, omega_s)
    d_jet_lp = 2.0 * _one_pole_phase_delay(a_jet, omega_s)
    jet_lp_mag = _one_pole_mag(a_jet, omega_s) ** 2

    compass_pos = min(1.0, max(0.0, (midi - 59.0) / 37.0))
    trim_samples = (
        params.reactance_trim_low
        + (params.reactance_trim_high - params.reactance_trim_low) * compass_pos
    )
    trim = trim_samples * (sr / 44_100.0)
    full_period = mode_for_tube * (sr / sounding_hz) + trim
    half_rt = 0.5 * full_period

    d_seg1 = max(2.05, vent_ratio * half_rt - 0.5 * d_emb - 1.0)
    d_seg2 = max(2.05, (1.0 - vent_ratio) * half_rt - 0.5 * d_end)
    _, err1 = _lagrange3_response(d_seg1, omega_s)
    _, err2 = _lagrange3_response(d_seg2, omega_s)
    d_seg1 = max(2.05, d_seg1 - err1)
    d_seg2 = max(2.05, d_seg2 - err2)
    mag1, _ = _lagrange3_response(d_seg1, omega_s)
    mag2, _ = _lagrange3_response(d_seg2, omega_s)

    end_mag = _one_pole_mag(a_end, omega_s)
    emb_mag = _one_pole_mag(a_emb, omega_s)
    passive_mag = (mag1 * mag2) ** 2 * end_mag * emb_mag
    target_rt = params.rt_gain_low + (params.rt_gain_high - params.rt_gain_low) * compass_pos
    r_bore = min(0.996, math.sqrt(target_rt / max(passive_mag, 0.30)))
    actual_rt = (r_bore * r_bore) * passive_mag

    half_mode_period = 0.5 * (sr / sounding_hz)
    jet_scale = (1.0 + 0.045 * (0.5 - embouchure)) * (1.0 + 0.035 * (0.68 - u_jet))
    if half_mode_period * jet_scale - d_jet_lp < 2.05:
        fc_jet = min(0.45 * sr, 1.85 * sounding_hz)
        a_jet = math.exp(-2.0 * math.pi * fc_jet / sr)
        d_jet_lp = 2.0 * _one_pole_phase_delay(a_jet, omega_s)
        jet_lp_mag = _one_pole_mag(a_jet, omega_s) ** 2

    d_jet = max(2.05, half_mode_period * jet_scale - d_jet_lp)
    _, err_j = _lagrange3_response(d_jet, omega_s)
    d_jet = max(2.05, d_jet - err_j)
    mag_j, _ = _lagrange3_response(d_jet, omega_s)

    y0 = 0.12 + 0.78 * embouchure
    bias = math.tanh(y0)
    slope0 = 1.0 - bias * bias
    return_gain = max(0.25, (mag1 * mag2) ** 2 * r_bore * end_mag)
    delta_r_crit = max(0.030, 1.0 - actual_rt) / return_gain
    v_coupling = 0.5 * (1.0 + r_bore * emb_mag)
    jet_path_mag = max(0.12, v_coupling * jet_lp_mag * mag_j * slope0)
    jet_comp = (delta_r_crit / jet_path_mag) / 0.048

    # Listener path difference (~26% of physical fingered half-wavelength) avoids
    # comb cancellation at H2 of m=2 while keeping m=1, m=2, m=3 levels matched.
    fingered_oneway = 0.5 * (sr / sounding_hz)
    air_delay = max(1, min(512, 0.26 * fingered_oneway))
    reg_norm = 0.88 + 0.22 * compass_pos + (0.28 if 73.5 <= midi < 85.5 else 0.0)

    return _BoreSetup(
        d_seg1=d_seg1,
        d_seg2=d_seg2,
        d_jet=d_jet,
        a_end=a_end,
        a_emb=a_emb,
        a_jet=a_jet,
        r_bore=r_bore,
        vent_alpha=vent_alpha,
        jet_comp=jet_comp,
        air_delay=air_delay,
        reg_norm=reg_norm,
    )


def _find_active_note(notes: tuple[FluteNote, ...], t: float) -> tuple[int, FluteNote | None]:
    """Locate the active or most recently completed note at timestamp ``t``."""
    last_completed_idx = -1
    for idx, note in enumerate(notes):
        if note.onset_seconds <= t < note.end_seconds:
            return idx, note
        if t >= note.end_seconds:
            last_completed_idx = idx
        else:
            break
    if last_completed_idx >= 0:
        return last_completed_idx, None
    return 0, None


def synthesize_score(
    score: FluteScore,
    params: FluteParams = FluteParams(),
    *,
    delivered: np.ndarray | None = None,
    jaw_cents: np.ndarray | None = None,
) -> np.ndarray:
    """Render a ``FluteScore`` into deterministic 1-D float64 mono audio."""
    sr = score.sample_rate
    total_frames = max(1, round(score.total_seconds * sr))
    notes = score.notes
    if not 0 <= params.upper_air <= 1:
        raise ValueError("upper_air must be in [0, 1]")
    if jaw_cents is not None and (
        jaw_cents.shape != (total_frames,) or not np.all(np.abs(jaw_cents) <= 100)
    ):
        raise ValueError("jaw_cents needs one value per frame within ±100 cents")
    # The player has already applied velocity, articulation and its own envelope.
    # Use mouth pressure divided by the declared reference pressure, once.
    if delivered is not None and (
        delivered.shape != (total_frames,) or not np.all((delivered >= 0) & (delivered <= 1))
    ):
        raise ValueError("delivered needs one normalized pressure per frame")

    # Control-rate grid (~1.38 kHz at 44.1 kHz, 32-sample block) keeps smooth
    # continuous parameter interpolation fast and deterministic.
    hop = max(8, sr // 1378)
    tick_frames = list(range(0, total_frames, hop))
    if tick_frames[-1] != total_frames - 1:
        tick_frames.append(total_frames - 1)
    n_ticks = len(tick_frames)

    rng = np.random.default_rng([score.seed, 9901])
    # Subtle player breath micro-motion (~5.5 Hz & ~1.7 Hz band-limited drift).
    drift_anchors = np.arange(0.0, score.total_seconds + 0.5, 0.09)
    drift_vals = rng.standard_normal(len(drift_anchors))

    # Pre-allocate control-tick parameter arrays.
    tk_u_jet = array("d", [0.0]) * n_ticks
    tk_emb = array("d", [0.5]) * n_ticks
    tk_air = array("d", [0.34]) * n_ticks
    tk_chiff = array("d", [0.0]) * n_ticks
    tk_d1 = array("d", [20.0]) * n_ticks
    tk_d2 = array("d", [20.0]) * n_ticks
    tk_dj = array("d", [10.0]) * n_ticks
    tk_a_end = array("d", [0.5]) * n_ticks
    tk_a_emb = array("d", [0.5]) * n_ticks
    tk_a_jet = array("d", [0.5]) * n_ticks
    tk_r_bore = array("d", [0.96]) * n_ticks
    tk_vent = array("d", [0.0]) * n_ticks
    tk_jcomp = array("d", [1.0]) * n_ticks
    tk_reg = array("d", [1.0]) * n_ticks
    tk_air_del = array("d", [12.0]) * n_ticks

    # Independent, time-based knots keep the original jet noise and player intact.
    tk_edge = array("d", [0.0]) * n_ticks
    if params.upper_air:
        eddies = np.random.default_rng([score.seed, 9903]).uniform(
            -1.0, 1.0, 2 + math.ceil(score.total_seconds * 31)
        )

    vib_phase = 0.0
    prev_t = 0.0
    phrase_start = 0.0

    # Keep a single turbulent stream across a joined phrase.
    for ti, frame in enumerate(tick_frames):
        t = frame / sr
        dt = max(0.0, t - prev_t)
        prev_t = t
        drift = float(np.interp(t, drift_anchors, drift_vals))
        occ_damp = 1.0

        bridge = None
        idx, active = _find_active_note(notes, t)
        if active is not None:
            note = active
            elapsed = t - note.onset_seconds
            eff_dur = (
                max(0.045, 0.58 * note.duration_seconds)
                if note.articulation == "staccato"
                else note.duration_seconds
            )
            u_gate = min(1.0, max(0.0, elapsed / max(1e-6, eff_dur)))

            raw_breath = eval_curve(note.breath, u_gate)
            emb = eval_curve(note.embouchure, u_gate)
            air = eval_curve(note.air, u_gate)
            vib_depth = eval_curve(note.vibrato, u_gate)
            bend = eval_curve(note.bend, u_gate)

            # Pitch & embouchure glide across legato joins.
            midi_now = note.midi
            if note.joined and idx > 0:
                prev_note = notes[idx - 1]
                glide_s = min(eff_dur, max(0.005, note.glide_ms / 1000.0))
                g = _smoothstep(elapsed / glide_s)
                midi_now = prev_note.midi + (note.midi - prev_note.midi) * g
                # A slurred D4 to D5 uses essentially the same tube. Interpolating
                # MIDI through C#5 would halve its length and jump back in one tick.
                if g < 1 and any(
                    min(note.midi, prev_note.midi) < boundary <= max(note.midi, prev_note.midi)
                    for boundary in (73.5, 75.5, 85.5)
                ):
                    bridge = (prev_note, g)
                    midi_now = note.midi
                prev_emb = eval_curve(prev_note.embouchure, 1.0)
                emb = prev_emb + (emb - prev_emb) * g
                prev_br = eval_curve(prev_note.breath, 1.0) * (0.28 + 0.72 * prev_note.velocity)
                curr_br = raw_breath * (0.28 + 0.72 * note.velocity)
                base_drive = prev_br + (curr_br - prev_br) * _smoothstep(elapsed / 0.016)
                attack_env = 1.0
                chiff = 0.0
                # Transient fingering turbulence during cross-register slurs.
                if abs(note.midi - prev_note.midi) >= 0.5:
                    key_bump = math.exp(-(((elapsed - 0.010) / 0.011) ** 2))
                    base_drive *= 1.0 - 0.14 * key_bump
                    chiff = 0.18 * key_bump * base_drive
            else:
                base_drive = raw_breath * (0.28 + 0.72 * note.velocity)
                # Tongue controls pressure rise slope (60 ms breath 'ha' -> 7 ms crisp 'ta').
                rise_s = (0.060 - 0.053 * (note.tongue**0.85)) * (1.15 - 0.25 * note.velocity)
                rise_s = min(max(0.006, rise_s), 0.65 * eff_dur)
                attack_env = _smoothstep(elapsed / rise_s)
                # Brief labium edge-vortex chiff pulse on tongued release.
                chiff_peak = (0.06 + 0.42 * note.tongue) * note.velocity * raw_breath
                chiff = chiff_peak * _smoothstep(elapsed / 0.0025) * math.exp(-elapsed / 0.0095)

            # End-of-gate articulatory release or tongue occlusion before next attack.
            next_is_joined = (idx + 1 < len(notes)) and notes[idx + 1].joined
            next_touches = (
                (idx + 1 < len(notes))
                and not next_is_joined
                and abs(notes[idx + 1].onset_seconds - note.end_seconds) <= 0.008
            )
            if elapsed > eff_dur:
                # Staccato silence between shortened gate and nominal note end.
                stac_rel = 0.028
                rel_env = 1.0 - _smoothstep((elapsed - eff_dur) / stac_rel)
                occ_damp = 0.85
            elif next_is_joined:
                rel_env = 1.0
            elif next_touches:
                # Tongue interrupts the jet and damps embouchure reflection before re-attack.
                next_tongue = notes[idx + 1].tongue
                occ_s = min(0.45 * eff_dur, 0.030 + 0.022 * next_tongue)
                rem = eff_dur - elapsed
                if rem < occ_s:
                    occ_curve = _smoothstep(rem / occ_s)
                    rel_env = occ_curve
                    occ_damp = 1.0 - 0.18 * (1.0 - occ_curve)
                else:
                    rel_env = 1.0
            else:
                rel_s = min(0.48 * eff_dur, max(0.015, note.release_ms / 1000.0))
                rem = eff_dur - elapsed
                rel_env = _smoothstep(rem / rel_s) if rem < rel_s else 1.0

            # Diaphragm vibrato blooms naturally after each fresh attack.
            if not note.joined:
                phrase_start = note.onset_seconds
            vib_onset_age = t - phrase_start
            vib_gate = _smoothstep((vib_onset_age - 0.14) / 0.22)
            vib_phase += 2.0 * math.pi * note.vibrato_rate_hz * dt
            vib_mod = math.sin(vib_phase) * vib_depth * vib_gate

            u_jet = base_drive * attack_env * rel_env
            if delivered is None and u_jet > 1e-4:
                u_jet = min(
                    1.0,
                    max(0.0, u_jet * (1.0 + 0.095 * vib_mod + 0.011 * drift)),
                )
                # Subtle aerodynamic pitch/embouchure coupling with diaphragm vibrato.
                emb = min(1.0, max(0.0, emb + 0.045 * vib_mod))

            if delivered is not None:
                u_jet = float(delivered[frame])
                # Retain local edge articulation without reapplying the score's breath.
                chiff = (
                    (0.06 + 0.42 * note.tongue) * u_jet * math.exp(-elapsed / 0.0095)
                    if not note.joined
                    else 0
                )
            if jaw_cents is not None:
                bend = min(1.0, max(0.0, bend + float(jaw_cents[frame]) / 400))
            setup = _calibrate_state(
                midi=midi_now,
                embouchure=emb,
                u_jet=u_jet,
                bend=bend,
                overblow_octave=note.overblow_octave,
                sr=sr,
                params=params,
            )
            if bridge:
                prev, g = bridge
                old = _calibrate_state(
                    prev.midi, emb, u_jet, bend, prev.overblow_octave, sr, params
                )
                # On a descending E5 -> C5, the lower mode actually uses a
                # shorter effective tube. Sweeping that length bends the old
                # mode UP before the new one speaks. Open the vent briefly and
                # switch taps near maximum loss. Preserve all delay histories.
                if params.vent_switch and not (note.overblow_octave or prev.overblow_octave):
                    old_len = old.d_seg1 + old.d_seg2
                    new_len = setup.d_seg1 + setup.d_seg2
                    wrong_way = (new_len - old_len) * (note.midi - prev.midi) > 0
                    if wrong_way and abs(new_len / old_len - 1) > 0.045:
                        vent = _smoothstep(g / 0.31) * _smoothstep((1 - g) / 0.35)
                        occ_damp *= 1 - 0.59 * vent
                        g = 0.0 if g < 0.60 else 1.0
                setup = _BoreSetup(
                    **{
                        k: (1 - g) * getattr(old, k) + g * getattr(setup, k)
                        for k in _BoreSetup.__slots__
                    }
                )
                # A brief opening at the transition lets the old mode decay.
                occ_damp *= 1 - 0.024 * 4 * g * (1 - g)
        else:
            # In a rest or post-phrase tail: hold last fingered tube so the air column
            # rings out naturally at the released pitch without retuning glitches!
            ref_note = notes[idx]
            last_emb = eval_curve(ref_note.embouchure, 1.0)
            last_air = eval_curve(ref_note.air, 1.0)
            last_bend = eval_curve(ref_note.bend, 1.0)
            since_end = t - ref_note.end_seconds
            # Gentle residual breath tail over first 35 ms after unjoined release if breath > 0.
            end_br = eval_curve(ref_note.breath, 1.0) * (0.28 + 0.72 * ref_note.velocity)
            if (
                delivered is None
                and ref_note.articulation != "staccato"
                and 0.0 <= since_end < 0.038
                and end_br > 0.02
            ):
                u_jet = 0.08 * end_br * (1.0 - _smoothstep(since_end / 0.038))
            else:
                u_jet = 0.0
                occ_damp = 0.94
            emb = last_emb
            air = last_air
            chiff = 0.0
            setup = _calibrate_state(
                midi=ref_note.midi,
                embouchure=emb,
                u_jet=u_jet,
                bend=last_bend,
                overblow_octave=ref_note.overblow_octave,
                sr=sr,
                params=params,
            )

        tk_u_jet[ti] = u_jet
        tk_emb[ti] = emb
        tk_air[ti] = air
        tk_chiff[ti] = chiff
        tk_d1[ti] = setup.d_seg1
        tk_d2[ti] = setup.d_seg2
        tk_dj[ti] = setup.d_jet
        if params.upper_air and active is not None:
            # Smoothly introduce the effect between F5 and C6, including slurs.
            key = midi_now
            if bridge:
                key = (1 - g) * prev.midi + g * key
            upper = params.upper_air * _smoothstep((key - 77) / 7)
            phase = t * 31
            knot = int(phase)
            w = _smoothstep(phase - knot)
            eddy = (1 - w) * eddies[knot] + w * eddies[knot + 1]
            tk_edge[ti] = upper * (1 + 0.33 * eddy)
            # Vary transit without moving the tube tuning or applying pressure twice.
            tk_dj[ti] *= 1 + 0.040 * upper * u_jet * eddy
        tk_a_end[ti] = setup.a_end
        tk_a_emb[ti] = setup.a_emb
        tk_a_jet[ti] = setup.a_jet
        tk_r_bore[ti] = setup.r_bore * occ_damp
        tk_vent[ti] = setup.vent_alpha
        tk_jcomp[ti] = setup.jet_comp
        tk_reg[ti] = setup.reg_norm
        tk_air_del[ti] = setup.air_delay

    # Power-of-two circular waveguide buffers (sized for >= 22..96 kHz down to B3).
    buf_len = 4096 if sr <= 50_000 else 8192
    mask = buf_len - 1
    f1 = array("d", [0.0]) * buf_len
    f2 = array("d", [0.0]) * buf_len
    b1 = array("d", [0.0]) * buf_len
    b2 = array("d", [0.0]) * buf_len
    jbuf = array("d", [0.0]) * buf_len
    foot_air = array("d", [0.0]) * buf_len

    noise_rng = np.random.default_rng([score.seed, 9902])
    raw_noise = noise_rng.standard_normal(total_frames)

    out = array("d", [0.0]) * total_frames
    lp_end = 0.0
    lp_emb = 0.0
    lp_jet1 = 0.0
    lp_jet2 = 0.0
    vac_dc = 0.0
    nz_lp = 0.0
    nz_hp_prev = 0.0
    rad_prev = 0.0
    foot_rad_lp = 0.0
    body_lp = 0.0
    dc_x = 0.0
    dc_y = 0.0

    # 1-pole DC blocker cutoff at ~20 Hz scaled to sample rate.
    dc_pole = math.exp(-2.0 * math.pi * 20.0 / sr)
    # Above the tone-hole lattice cutoff (~880 Hz), upper harmonics radiate mainly from embouchure.
    foot_rad_pole = math.exp(-2.0 * math.pi * 880.0 / sr)
    # Warm headjoint/body resonance around ~920 Hz adds subtle silver flute presence.
    body_pole = math.exp(-2.0 * math.pi * 920.0 / sr)
    vortex_c = params.vortex_damping
    drive_scale = params.jet_drive_scale
    out_gain = params.output_gain

    for ti in range(n_ticks - 1):
        f_start = tick_frames[ti]
        f_end = tick_frames[ti + 1]
        if ti == n_ticks - 2:
            f_end += 1
        span = max(1, f_end - f_start)
        inv_span = 1.0 / span

        u0, du = tk_u_jet[ti], (tk_u_jet[ti + 1] - tk_u_jet[ti]) * inv_span
        e0, de = tk_emb[ti], (tk_emb[ti + 1] - tk_emb[ti]) * inv_span
        air0, dair = tk_air[ti], (tk_air[ti + 1] - tk_air[ti]) * inv_span
        ch0, dch = tk_chiff[ti], (tk_chiff[ti + 1] - tk_chiff[ti]) * inv_span
        d1_0, dd1 = tk_d1[ti], (tk_d1[ti + 1] - tk_d1[ti]) * inv_span
        d2_0, dd2 = tk_d2[ti], (tk_d2[ti + 1] - tk_d2[ti]) * inv_span
        dj_0, ddj = tk_dj[ti], (tk_dj[ti + 1] - tk_dj[ti]) * inv_span
        ae0, dae = tk_a_end[ti], (tk_a_end[ti + 1] - tk_a_end[ti]) * inv_span
        am0, dam = tk_a_emb[ti], (tk_a_emb[ti + 1] - tk_a_emb[ti]) * inv_span
        aj0, daj = tk_a_jet[ti], (tk_a_jet[ti + 1] - tk_a_jet[ti]) * inv_span
        rb0, drb = tk_r_bore[ti], (tk_r_bore[ti + 1] - tk_r_bore[ti]) * inv_span
        va0, dva = tk_vent[ti], (tk_vent[ti + 1] - tk_vent[ti]) * inv_span
        jc0, djc = tk_jcomp[ti], (tk_jcomp[ti + 1] - tk_jcomp[ti]) * inv_span
        rg0, drg = tk_reg[ti], (tk_reg[ti + 1] - tk_reg[ti]) * inv_span
        edge0 = tk_edge[ti]
        dedge = (tk_edge[ti + 1] - edge0) * inv_span
        ad0 = tk_air_del[ti]
        dad = (tk_air_del[ti + 1] - ad0) * inv_span

        for step in range(f_end - f_start):
            i = f_start + step
            u_jet = u0 + du * step
            emb = e0 + de * step
            air = air0 + dair * step
            chiff = ch0 + dch * step
            d_seg1 = d1_0 + dd1 * step
            d_seg2 = d2_0 + dd2 * step
            d_jet = dj_0 + ddj * step
            a_end = ae0 + dae * step
            a_emb = am0 + dam * step
            a_jet = aj0 + daj * step
            r_bore = rb0 + drb * step
            vent_alpha = va0 + dva * step
            jet_comp = jc0 + djc * step
            reg_norm = rg0 + drg * step

            # Band-limited jet-shear turbulence (~380 Hz .. 4.4 kHz).
            wn = float(raw_noise[i])
            nz_diff = wn - nz_hp_prev
            nz_hp_prev = 0.93 * nz_hp_prev + 0.07 * wn
            nz_lp = 0.50 * nz_lp + 0.50 * nz_diff

            w = i & mask

            # 4-tap cubic Lagrange interpolation for segment 1 & segment 2.
            k1 = int(d_seg1)
            f_1 = d_seg1 - k1
            c1_0 = -(f_1 * (f_1 - 1.0) * (f_1 - 2.0)) / 6.0
            c1_1 = ((f_1 + 1.0) * (f_1 - 1.0) * (f_1 - 2.0)) / 2.0
            c1_2 = -((f_1 + 1.0) * f_1 * (f_1 - 2.0)) / 2.0
            c1_3 = ((f_1 + 1.0) * f_1 * (f_1 - 1.0)) / 6.0

            k2 = int(d_seg2)
            f_2 = d_seg2 - k2
            c2_0 = -(f_2 * (f_2 - 1.0) * (f_2 - 2.0)) / 6.0
            c2_1 = ((f_2 + 1.0) * (f_2 - 1.0) * (f_2 - 2.0)) / 2.0
            c2_2 = -((f_2 + 1.0) * f_2 * (f_2 - 2.0)) / 2.0
            c2_3 = ((f_2 + 1.0) * f_2 * (f_2 - 1.0)) / 6.0

            p_f1_end = (
                c1_0 * f1[(w - k1 + 1) & mask]
                + c1_1 * f1[(w - k1) & mask]
                + c1_2 * f1[(w - k1 - 1) & mask]
                + c1_3 * f1[(w - k1 - 2) & mask]
            )
            p_b1_end = (
                c2_0 * b1[(w - k2 + 1) & mask]
                + c2_1 * b1[(w - k2) & mask]
                + c2_2 * b1[(w - k2 - 1) & mask]
                + c2_3 * b1[(w - k2 - 2) & mask]
            )

            # Passive 3-port mode-node vent junction.
            scat = vent_alpha * (p_f1_end + p_b1_end)
            f2[w] = p_f1_end + scat
            b2[w] = p_b1_end + scat

            p_f2_end = (
                c2_0 * f2[(w - k2 + 1) & mask]
                + c2_1 * f2[(w - k2) & mask]
                + c2_2 * f2[(w - k2 - 1) & mask]
                + c2_3 * f2[(w - k2 - 2) & mask]
            )
            p_ret = (
                c1_0 * b2[(w - k1 + 1) & mask]
                + c1_1 * b2[(w - k1) & mask]
                + c1_2 * b2[(w - k1 - 1) & mask]
                + c1_3 * b2[(w - k1 - 2) & mask]
            )

            # Open tone-hole lattice reflection and outward acoustic flow.
            lp_end = (1.0 - a_end) * p_f2_end + a_end * lp_end
            b1_in = -r_bore * lp_end
            foot_air[w] = 0.5 * (p_f2_end - b1_in)

            # Embouchure chimney reflection and AC-coupled transverse flow.
            lp_emb = (1.0 - a_emb) * p_ret + a_emb * lp_emb
            p_refl = -r_bore * lp_emb
            v_raw = 0.5 * (p_refl - p_ret)
            vac_dc = 0.995 * vac_dc + 0.005 * v_raw
            v_ac = v_raw - vac_dc

            jbuf[w] = v_ac
            kj = int(d_jet)
            f_j = d_jet - kj
            cj_0 = -(f_j * (f_j - 1.0) * (f_j - 2.0)) / 6.0
            cj_1 = ((f_j + 1.0) * (f_j - 1.0) * (f_j - 2.0)) / 2.0
            cj_2 = -((f_j + 1.0) * f_j * (f_j - 2.0)) / 2.0
            cj_3 = ((f_j + 1.0) * f_j * (f_j - 1.0)) / 6.0
            v_delayed = (
                cj_0 * jbuf[(w - kj + 1) & mask]
                + cj_1 * jbuf[(w - kj) & mask]
                + cj_2 * jbuf[(w - kj - 1) & mask]
                + cj_3 * jbuf[(w - kj - 2) & mask]
            )

            b_jet = 1.0 - a_jet
            lp_jet1 = b_jet * v_delayed + a_jet * lp_jet1
            lp_jet2 = b_jet * lp_jet1 + a_jet * lp_jet2

            if u_jet > 1e-6:
                y0 = 0.12 + 0.78 * emb
                bias = math.tanh(y0)
                # Hopf threshold sits right near u_jet ~ 0.15: below ~0.13 the bore carries
                # pitched hollow flute breath; above ~0.16 tonal oscillation blooms.
                jet_gain = (1.28 + 0.36 * emb) * jet_comp
                eta = jet_gain * lp_jet2 + (0.040 + 0.14 * air) * (u_jet**0.80) * nz_lp
                shifted = eta + y0
                split = -(math.tanh(shifted) - bias)

                drive_gain = drive_scale * (max(0.0, u_jet - 0.04) ** 1.05)
                clamped = -8.0 if shifted < -8.0 else (8.0 if shifted > 8.0 else shifted)
                sech = 1.0 / math.cosh(clamped)
                # In-loop dipole breath air + tongued chiff burst excite the fingered bore.
                turb_amp = (0.028 + 0.115 * air) * (u_jet**1.12) + 0.065 * chiff
                edge_turb = turb_amp * nz_lp * (0.42 + 0.58 * sech)
                v_bias = -(0.05 + 0.26 * emb) * u_jet
                v_sh = v_ac + v_bias
                vortex_loss = vortex_c * (v_sh * abs(v_sh) - v_bias * v_bias)
                p_jet = drive_gain * split + edge_turb - vortex_loss
            else:
                p_jet = -vortex_c * v_ac * abs(v_ac)

            f1_in = p_refl + p_jet
            u_emb = 0.5 * (f1_in - p_ret)

            wnext = (w + 1) & mask
            f1[wnext] = f1_in
            b1[wnext] = b1_in

            # Fractional radiation path avoids single-sample jumps as a finger moves.
            distance = ad0 + dad * step
            whole = int(distance)
            fraction = distance - whole
            foot_delayed = (1 - fraction) * foot_air[(w - whole) & mask] + fraction * foot_air[
                (w - whole - 1) & mask
            ]
            foot_rad_lp = (1.0 - foot_rad_pole) * foot_delayed + foot_rad_pole * foot_rad_lp
            u_sum = -0.68 * u_emb + 0.44 * foot_rad_lp
            rad_shelf = reg_norm * (0.80 * u_sum + 0.90 * (u_sum - rad_prev))
            rad_prev = u_sum

            body_lp = (1.0 - body_pole) * rad_shelf + body_pole * body_lp
            # A little direct labium air escapes the bore, following the
            # local jet and tongue rather than an independent hiss track.
            direct = nz_lp * (0.019 + 0.064 * air) * u_jet**0.78
            if params.upper_air:
                # The existing cycle-dependent jet turbulence radiates at the edge.
                direct += (
                    (edge0 + step * dedge)
                    * (0.021 + 0.098 * air)
                    * u_jet
                    * nz_lp
                    * (0.55 + 0.85 * min(1.0, abs(v_ac)))
                )
            voiced = rad_shelf + 0.16 * body_lp + direct

            dc_y = voiced - dc_x + dc_pole * dc_y
            dc_x = voiced
            out[i] = out_gain * dc_y

    result = np.asarray(out, dtype=np.float64)
    # Declick exact buffer endpoints cleanly.
    fade = min(32, len(result) // 4)
    if fade > 1:
        ramp = np.linspace(0.0, 1.0, fade)
        result[:fade] *= ramp
        result[-fade:] *= ramp[::-1]
    return result
