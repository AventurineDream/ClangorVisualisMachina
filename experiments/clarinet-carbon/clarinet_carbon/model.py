"""Cylindrical digital-waveguide single-reed clarinet synthesizer.

Physical basis:
- Mouthpiece & single reed: curved-lay reed opening coupled to Bernoulli orifice
  flow (Dalmont, Gilbert & Ollivier 2003; Guillemain, Kergomard & Voinier 2005),
  solved via monotonic inversion of ``G(dp) = dp + u(dp) = gamma - 2 * p_in``
  with a reed/mouthpiece compliance lowpass filter.
- Cylindrical bore: two-segment bidirectional delay line with centered 3rd-order
  Lagrange fractional delay taps and a passive 3-port resistive shunt vent
  junction. In chalumeau/throat (MIDI 50..68) the vent is closed (mode m=1).
  In clarion (MIDI 69..82) the register vent opens at x = L/3, damping m=1 while
  sitting at a pressure node of m=3 (overblowing at the twelfth). In altissimo
  (MIDI 83..91) venting moves to x = L/5 to favor m=5.
- Tone-hole lattice & radiation: 1-pole lowpass open-end reflection with exact
  phase-delay compensation at the target pitch, paired with high-shelving external
  radiation, subtle wooden bell/body filtering, and a 20 Hz DC blocker.
"""

from __future__ import annotations

import math
from array import array
from dataclasses import dataclass

import numpy as np
from scipy import signal

from .adapter import ClarinetNote, ClarinetScore


@dataclass(frozen=True, slots=True)
class ClarinetParams:
    """Physical constants for an ordinary Bb soprano clarinet waveguide."""

    # Dimensionless embouchure / reed-aperture factor zeta in (0.25, 0.75).
    embouchure_zeta: float = 0.50
    # Mouthpiece facing curvature smoothness and exponent near reed closure.
    lay_softness: float = 0.050
    lay_exponent: float = 0.18
    # Dimensionless mouth pressure mapping across speaking range [speak, max].
    # Positioned right above the physical Hopf threshold (~0.338) so pp stays dark
    # and quiet while f-ff blooms across a >14 dB physical dynamic range.
    gamma_speak: float = 0.341
    gamma_max: float = 1.00
    # Bore wall thermoviscous reflection factor per round trip.
    bore_loss: float = 0.991
    # Open-hole lattice reflection lowpass cutoff (Hz) in chalumeau/clarion.
    tonehole_cutoff_hz: float = 1750.0
    # Reed/mouthpiece dynamic compliance lowpass cutoff (Hz).
    reed_cutoff_hz: float = 3900.0
    # Passive 3-port shunt scattering coefficient alpha_v in (-1, 0) when vented.
    clarion_vent_alpha: float = -0.30
    altissimo_vent_alpha: float = -0.34
    # Turbulent reed-channel jet noise level.
    breath_noise_gain: float = 0.024
    # Fixed linear output calibration so ff peaks safely below 0 dBFS without AGC.
    output_gain: float = 1.45


def _build_reed_lut(
    params: ClarinetParams,
    rhs_min: float = -3.5,
    rhs_max: float = 3.5,
    size: int = 4096,
) -> tuple[float, float, array]:
    """Precompute monotonic inverse of ``G(dp) = dp + u(dp)`` for O(1) reed solve.

    Because ``1 + u'(dp) >= 1 - zeta > 0`` everywhere for ``zeta < 1``, ``G`` is
    strictly increasing and globally bijective. Storing ``u(dp)`` indexed by
    ``rhs = gamma - 2 * p_minus`` avoids inner-loop transcendental calls.
    """
    zeta = params.embouchure_zeta
    eps2 = params.lay_softness * params.lay_softness
    power = 1.0 + params.lay_exponent

    def flow(dp: float) -> float:
        # Smooth curved-lay tip height rolls onto the rails without a C0 kink.
        one_minus = 1.0 - dp
        h = (0.5 * (one_minus + math.sqrt(one_minus * one_minus + eps2))) ** power
        sign = 1.0 if dp >= 0.0 else -1.0
        return zeta * h * sign * math.sqrt(abs(dp) + 1e-12)

    inv_step = (size - 1) / (rhs_max - rhs_min)
    u_table = array("d", [0.0]) * size
    dp_guess = rhs_min
    for idx in range(size):
        rhs = rhs_min + idx / inv_step
        lo, hi = -4.5, 4.5
        dp = dp_guess
        # Bisection-guarded Newton solve converges to machine precision in ~10 steps.
        for _ in range(24):
            u_val = flow(dp)
            err = dp + u_val - rhs
            if abs(err) < 1e-13:
                break
            if err < 0.0:
                lo = dp
            else:
                hi = dp
            eps = 1e-6
            du = (flow(dp + eps) - flow(dp - eps)) / (2.0 * eps)
            cand = dp - err / max(1.0 + du, 0.05)
            dp = cand if lo < cand < hi else 0.5 * (lo + hi)
        dp_guess = dp
        u_table[idx] = flow(dp)

    return rhs_min, inv_step, u_table


def _one_pole_delay_samples(a_pole: float, omega: float) -> float:
    """Return phase delay (in samples) of ``(1 - a) / (1 - a z^-1)`` at ``omega``."""
    if omega <= 1e-9 or a_pole <= 0.0:
        return 0.0
    if omega >= math.pi:
        omega = 0.98 * math.pi
    phase_lag = math.atan2(a_pole * math.sin(omega), 1.0 - a_pole * math.cos(omega))
    return phase_lag / omega


def _one_pole_mag_sq(a_pole: float, omega: float) -> float:
    """Return squared magnitude of ``(1 - a) / (1 - a z^-1)`` at ``omega``."""
    num = (1.0 - a_pole) * (1.0 - a_pole)
    den = 1.0 - 2.0 * a_pole * math.cos(omega) + a_pole * a_pole
    return num / max(den, 1e-12)


def _mode_locked_delay(a_pole: float, omega: float) -> float:
    """Reflection-weighted odd-harmonic phase delay for Benade mode locking."""
    d1 = _one_pole_delay_samples(a_pole, omega)
    w1 = 1.0
    w3 = 0.0
    w5 = 0.0
    d3 = d1
    d5 = d1
    if 3.0 * omega < 0.92 * math.pi:
        d3 = _one_pole_delay_samples(a_pole, 3.0 * omega)
        w3 = 0.85 * (_one_pole_mag_sq(a_pole, 3.0 * omega) ** 2)
    if 5.0 * omega < 0.92 * math.pi:
        d5 = _one_pole_delay_samples(a_pole, 5.0 * omega)
        w5 = 0.55 * (_one_pole_mag_sq(a_pole, 5.0 * omega) ** 2)
    total = w1 + w3 + w5
    return (w1 * d1 + w3 * d3 + w5 * d5) / total


def _lagrange3_delay_error(delay: float, omega: float) -> float:
    """Return small phase-delay deviation of centered 4-tap Lagrange interpolation."""
    k = int(delay)
    delta = delay - k
    c0 = -(delta * (delta - 1.0) * (delta - 2.0)) / 6.0
    c1 = ((delta + 1.0) * (delta - 1.0) * (delta - 2.0)) / 2.0
    c2 = -((delta + 1.0) * delta * (delta - 2.0)) / 2.0
    c3 = ((delta + 1.0) * delta * (delta - 1.0)) / 6.0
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
    actual_phase = -math.atan2(im, re)
    ideal_phase = delay * omega
    diff = math.remainder(actual_phase - ideal_phase, 2.0 * math.pi)
    return diff / omega if omega > 1e-9 else 0.0


def _bore_state_for_midi(
    midi: float, sample_rate: int, params: ClarinetParams
) -> tuple[float, float, float, float, float]:
    """Compute segment delays ``(d1, d2)``, ``a_lp``, ``a_reed``, and ``alpha_v``.

    Splitting phase compensation puts reed-filter delay on upper segment ``d1``
    and open-end reflection delay on lower segment ``d2``, keeping the register
    vent at a pressure node ``p_J = 0`` for clarion (m=3) and altissimo (m=5).
    """
    freq = 440.0 * (2.0 ** ((midi - 69.0) / 12.0))
    omega = 2.0 * math.pi * freq / sample_rate

    if midi < 68.5:
        mode = 1
        eta = 1.0 / 3.0
        alpha_v = 0.0
    elif midi < 82.5:
        mode = 3
        eta = 1.0 / 3.0
        alpha_v = params.clarion_vent_alpha
    else:
        mode = 5
        eta = 1.0 / 5.0
        alpha_v = params.altissimo_vent_alpha

    cutoff_lp = min(0.40 * sample_rate, max(params.tonehole_cutoff_hz, 2.35 * freq))
    a_lp = math.exp(-2.0 * math.pi * cutoff_lp / sample_rate)

    cutoff_reed = min(0.44 * sample_rate, max(params.reed_cutoff_hz, 3.2 * freq))
    a_reed = math.exp(-2.0 * math.pi * cutoff_reed / sample_rate)

    tau_eff = (mode * sample_rate) / (4.0 * freq)
    d_reed = _mode_locked_delay(a_reed, omega)
    d_lp = _mode_locked_delay(a_lp, omega)

    d1 = max(2.2, eta * tau_eff - 0.5 * d_reed)
    d2 = max(2.2, (1.0 - eta) * tau_eff - 0.5 * d_lp)

    d1 -= _lagrange3_delay_error(d1, omega)
    d2 -= _lagrange3_delay_error(d2, omega)
    return max(2.2, d1), max(2.2, d2), a_lp, a_reed, alpha_v


def _eval_note_breath(note: ClarinetNote, progress: float) -> float:
    """Evaluate normalized [0, 1] breath curve at note progress in [0, 1]."""
    if note.breath_curve is None:
        # Simple default: gentle player arch peaking slightly past the first third.
        arch = 0.94 + 0.06 * math.sin(math.pi * min(max(progress, 0.0), 1.0))
        return min(1.0, note.velocity * arch)

    pts = note.breath_curve
    if progress <= pts[0][0]:
        raw = pts[0][1]
    elif progress >= pts[-1][0]:
        raw = pts[-1][1]
    else:
        raw = pts[-1][1]
        for idx in range(len(pts) - 1):
            u0, y0 = pts[idx]
            u1, y1 = pts[idx + 1]
            if u0 <= progress <= u1:
                span = u1 - u0
                frac = 0.0 if span <= 1e-12 else (progress - u0) / span
                raw = y0 + frac * (y1 - y0)
                break
    return min(1.0, max(0.0, note.velocity * raw))


def _effort_to_gamma(effort: float, midi: float, params: ClarinetParams) -> float:
    """Convert normalized player breath effort [0, 1] to dimensionless mouth pressure."""
    if effort <= 0.0:
        return 0.0
    sub_knee = 0.10
    # Higher registers experience greater open-hole cutoff loss at f0, raising threshold.
    freq = 440.0 * (2.0 ** ((midi - 69.0) / 12.0))
    cutoff_lp = max(params.tonehole_cutoff_hz, 2.35 * freq)
    r_lp = 1.0 / math.sqrt(1.0 + (freq / cutoff_lp) ** 2)
    r_bore = params.bore_loss * r_lp
    # Analytical small-signal Hopf threshold delta above lossless 1/3 (~0.3333).
    hopf_shift = max(0.0, (1.0 - r_bore) / max(params.embouchure_zeta, 0.2) * 0.72)
    speak = params.gamma_speak + hopf_shift
    g_max = min(1.06, params.gamma_max + 0.45 * hopf_shift)
    if effort < sub_knee:
        return (effort / sub_knee) * (0.95 * speak)
    norm = (effort - sub_knee) / (1.0 - sub_knee)
    return speak + (g_max - speak) * (norm**1.65)


def _build_trajectories(
    score: ClarinetScore, params: ClarinetParams
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Compile note events into continuous sample-rate physical control trajectories."""
    sr = score.sample_rate
    total_frames = round(score.total_seconds * sr)

    gamma_arr = np.zeros(total_frames, dtype=np.float64)
    tongue_arr = np.ones(total_frames, dtype=np.float64)
    d1_arr = np.zeros(total_frames, dtype=np.float64)
    d2_arr = np.zeros(total_frames, dtype=np.float64)
    alp_arr = np.zeros(total_frames, dtype=np.float64)
    areed_arr = np.zeros(total_frames, dtype=np.float64)
    vent_arr = np.zeros(total_frames, dtype=np.float64)

    # Pre-fill bore geometry with the first note so pre-attack air resonates in tune.
    init_d1, init_d2, init_alp, init_areed, init_vent = _bore_state_for_midi(
        score.notes[0].midi, sr, params
    )
    d1_arr.fill(init_d1)
    d2_arr.fill(init_d2)
    alp_arr.fill(init_alp)
    areed_arr.fill(init_areed)
    vent_arr.fill(init_vent)

    notes = score.notes
    for idx, note in enumerate(notes):
        start = round(note.onset_seconds * sr)
        gate_end = min(total_frames, round((note.onset_seconds + note.gate_seconds) * sr))
        slot_end = min(total_frames, round((note.onset_seconds + note.duration_seconds) * sr))
        if gate_end <= start:
            continue

        next_note = notes[idx + 1] if idx + 1 < len(notes) else None
        next_contiguous = (
            next_note is not None
            and abs(next_note.onset_seconds - (note.onset_seconds + note.duration_seconds)) < 0.015
        )
        slur_into_this = (
            idx > 0
            and note.articulation == "legato"
            and abs(
                note.onset_seconds
                - (notes[idx - 1].onset_seconds + notes[idx - 1].duration_seconds)
            )
            < 0.015
        )
        slur_out = (
            next_contiguous
            and next_note is not None
            and next_note.articulation == "legato"
            and note.articulation != "staccato"
        )
        re_tongue_next = (
            next_contiguous
            and next_note is not None
            and next_note.articulation != "legato"
            and note.articulation != "staccato"
        )

        # Hold fingerings through the note slot and into post-note decay until the next note.
        hold_end = round(next_note.onset_seconds * sr) if next_note is not None else total_frames
        hold_end = min(total_frames, max(slot_end, hold_end))
        nd1, nd2, nalp, nareed, nvent = _bore_state_for_midi(note.midi, sr, params)

        if slur_into_this:
            # Smooth finger/register-key transition across ~15 ms during legato slurs.
            glide = min(round(0.015 * sr), max(1, gate_end - start))
            prev_idx = max(0, start - 1)
            pd1, pd2 = d1_arr[prev_idx], d2_arr[prev_idx]
            palp, pareed, pvent = alp_arr[prev_idx], areed_arr[prev_idx], vent_arr[prev_idx]
            ramp = 0.5 - 0.5 * np.cos(np.pi * np.linspace(0.0, 1.0, glide))
            d1_arr[start : start + glide] = pd1 + (nd1 - pd1) * ramp
            d2_arr[start : start + glide] = pd2 + (nd2 - pd2) * ramp
            alp_arr[start : start + glide] = palp + (nalp - palp) * ramp
            areed_arr[start : start + glide] = pareed + (nareed - pareed) * ramp
            vent_arr[start : start + glide] = pvent + (nvent - pvent) * ramp
            fill_from = start + glide
        else:
            fill_from = start

        d1_arr[fill_from:hold_end] = nd1
        d2_arr[fill_from:hold_end] = nd2
        alp_arr[fill_from:hold_end] = nalp
        areed_arr[fill_from:hold_end] = nareed
        vent_arr[fill_from:hold_end] = nvent

        # Breath pressure trajectory across the active gate.
        gate_len = gate_end - start
        attack_s = 0.008 if slur_into_this else 0.022
        release_s = 0.006 if slur_out else (0.014 if re_tongue_next else 0.038)
        att_frames = min(max(1, round(attack_s * sr)), gate_len // 2 + 1)
        rel_frames = min(max(1, round(release_s * sr)), max(1, gate_len - att_frames))

        prev_gamma = gamma_arr[start - 1] if (slur_into_this and start > 0) else 0.0
        for k in range(gate_len):
            prog = k / max(1, gate_len - 1)
            effort = _eval_note_breath(note, prog)
            target_g = _effort_to_gamma(effort, note.midi, params)
            if k < att_frames and (note.breath_curve is None or slur_into_this):
                w = 0.5 - 0.5 * math.cos(math.pi * (k + 1) / att_frames)
                g_val = prev_gamma + (target_g - prev_gamma) * w
            else:
                g_val = target_g

            rem = gate_len - 1 - k
            if not slur_out and rem < rel_frames:
                floor_g = 0.45 * target_g if re_tongue_next else 0.0
                w_rel = 0.5 - 0.5 * math.cos(math.pi * rem / max(1, rel_frames))
                g_val = floor_g + (g_val - floor_g) * w_rel
            gamma_arr[start + k] = g_val

        # Post-gate breath taper into silence when not immediately followed by another note.
        if not slur_out and not re_tongue_next and note.breath_curve is None:
            taper_len = min(round(0.025 * sr), total_frames - gate_end)
            if taper_len > 0:
                end_g = gamma_arr[gate_end - 1]
                for k in range(taper_len):
                    w = 0.5 * (1.0 + math.cos(math.pi * (k + 1) / taper_len))
                    gamma_arr[gate_end + k] = max(gamma_arr[gate_end + k], end_g * w)

        # Tongue-reed articulation: touching the reed damps aperture briefly between attacks
        # while lung pressure stays supported, producing a crisp wooden 'du'/'tu' onset.
        if not slur_into_this:
            pre_damp = min(round(0.016 * sr), start)
            if pre_damp > 0:
                for k in range(pre_damp):
                    w = 0.5 * (1.0 + math.cos(math.pi * (k + 1) / pre_damp))
                    idx_p = start - pre_damp + k
                    tongue_arr[idx_p] = min(tongue_arr[idx_p], 0.08 + 0.92 * w)
            rel_tongue = min(round(0.009 * sr), gate_len)
            for k in range(rel_tongue):
                w = 0.5 - 0.5 * math.cos(math.pi * (k + 1) / rel_tongue)
                tongue_arr[start + k] = 0.08 + 0.92 * w

    return gamma_arr, tongue_arr, d1_arr, d2_arr, alp_arr, areed_arr, vent_arr


def synthesize_score(score: ClarinetScore, params: ClarinetParams | None = None) -> np.ndarray:
    """Render a validated ``ClarinetScore`` to a deterministic float64 mono waveform."""
    cfg = ClarinetParams() if params is None else params
    sr = score.sample_rate
    gamma_arr, tongue_arr, d1_arr, d2_arr, alp_arr, areed_arr, vent_arr = _build_trajectories(
        score, cfg
    )
    total_frames = len(gamma_arr)

    # Band-limited jet turbulence noise seeded deterministically from the score.
    rng = np.random.default_rng(score.seed)
    raw_noise = rng.standard_normal(total_frames)
    nyq = 0.5 * sr
    turb_sos = signal.butter(
        2, [min(700.0, 0.3 * nyq), min(5400.0, 0.85 * nyq)], btype="bandpass", fs=sr, output="sos"
    )
    turb_noise = signal.sosfilt(turb_sos, raw_noise)

    rhs_min, inv_step, u_table = _build_reed_lut(cfg)
    lut_last = len(u_table) - 2

    # Power-of-two circular waveguide buffers avoid modulo division inside the sample loop.
    buf_size = 2048
    mask = buf_size - 1
    fwd1 = array("d", [0.0]) * buf_size
    rev1 = array("d", [0.0]) * buf_size
    fwd2 = array("d", [0.0]) * buf_size
    rev2 = array("d", [0.0]) * buf_size

    gamma_list = gamma_arr.tolist()
    tongue_list = tongue_arr.tolist()
    d1_list = d1_arr.tolist()
    d2_list = d2_arr.tolist()
    alp_list = alp_arr.tolist()
    areed_list = areed_arr.tolist()
    vent_list = vent_arr.tolist()
    noise_list = turb_noise.tolist()

    out_bore = array("d", [0.0]) * total_frames
    bore_loss = cfg.bore_loss
    noise_gain = cfg.breath_noise_gain

    lp_state = 0.0
    reed_state = 0.0
    w = 0

    for n in range(total_frames):
        d1 = d1_list[n]
        k1 = int(d1)
        f1 = d1 - k1
        f1_m1 = f1 - 1.0
        f1_m2 = f1 - 2.0
        f1_p1 = f1 + 1.0
        c1_0 = -(f1 * f1_m1 * f1_m2) * (1.0 / 6.0)
        c1_1 = (f1_p1 * f1_m1 * f1_m2) * 0.5
        c1_2 = -(f1_p1 * f1 * f1_m2) * 0.5
        c1_3 = (f1_p1 * f1 * f1_m1) * (1.0 / 6.0)

        d2 = d2_list[n]
        k2 = int(d2)
        f2 = d2 - k2
        f2_m1 = f2 - 1.0
        f2_m2 = f2 - 2.0
        f2_p1 = f2 + 1.0
        c2_0 = -(f2 * f2_m1 * f2_m2) * (1.0 / 6.0)
        c2_1 = (f2_p1 * f2_m1 * f2_m2) * 0.5
        c2_2 = -(f2_p1 * f2 * f2_m2) * 0.5
        c2_3 = (f2_p1 * f2 * f2_m1) * (1.0 / 6.0)

        i1_0 = (w - k1 + 1) & mask
        i1_1 = (w - k1) & mask
        i1_2 = (w - k1 - 1) & mask
        i1_3 = (w - k1 - 2) & mask

        i2_0 = (w - k2 + 1) & mask
        i2_1 = (w - k2) & mask
        i2_2 = (w - k2 - 1) & mask
        i2_3 = (w - k2 - 2) & mask

        # Waves arriving at the reed, vent junction, and open tone-hole/bell boundary.
        p_reed_in = c1_0 * rev1[i1_0] + c1_1 * rev1[i1_1] + c1_2 * rev1[i1_2] + c1_3 * rev1[i1_3]
        p1_vent_in = c1_0 * fwd1[i1_0] + c1_1 * fwd1[i1_1] + c1_2 * fwd1[i1_2] + c1_3 * fwd1[i1_3]
        p2_bell_in = c2_0 * fwd2[i2_0] + c2_1 * fwd2[i2_1] + c2_2 * fwd2[i2_2] + c2_3 * fwd2[i2_3]
        p2_vent_in = c2_0 * rev2[i2_0] + c2_1 * rev2[i2_1] + c2_2 * rev2[i2_2] + c2_3 * rev2[i2_3]

        # 3-port passive shunt vent junction (closed in chalumeau, open in clarion/altissimo).
        alpha_v = vent_list[n]
        p_j = (1.0 + alpha_v) * (p1_vent_in + p2_vent_in)
        p1_back_out = p_j - p1_vent_in
        p2_fwd_out = p_j - p2_vent_in

        # Open tone-hole lattice reflection (sign-inverting 1-pole lowpass).
        a_lp = alp_list[n]
        lp_state = (1.0 - a_lp) * p2_bell_in + a_lp * lp_state
        p2_refl = -bore_loss * lp_state

        # Reed-channel excitation with tongue damping and flow-modulated jet turbulence.
        gamma = gamma_list[n]
        tongue = tongue_list[n]
        p_in_eff = p_reed_in * (0.35 + 0.65 * tongue)
        rhs = gamma - 2.0 * p_in_eff
        pos = (rhs - rhs_min) * inv_step
        if pos <= 0.0:
            u_flow = u_table[0]
        elif pos >= lut_last:
            u_flow = u_table[lut_last + 1]
        else:
            idx = int(pos)
            frac = pos - idx
            u_flow = u_table[idx] + frac * (u_table[idx + 1] - u_table[idx])

        u_flow *= tongue
        jet_turb = noise_gain * noise_list[n] * (abs(u_flow) ** 1.35)
        p_reed_raw = p_in_eff + u_flow + jet_turb

        a_reed = areed_list[n]
        reed_state = (1.0 - a_reed) * p_reed_raw + a_reed * reed_state

        fwd1[w] = reed_state
        rev1[w] = p1_back_out
        fwd2[w] = p2_fwd_out
        rev2[w] = p2_refl

        # External pickup blends open-end monopole radiation (p2_bell_in + p2_refl),
        # lower-bore fundamental warmth, and radiated flow from the open register vent.
        rad_end = p2_bell_in + p2_refl
        rad_vent = -2.0 * alpha_v * (p1_vent_in + p2_vent_in)
        out_bore[n] = 0.42 * rad_end + 0.50 * p2_bell_in + 0.18 * rad_vent

        w = (w + 1) & mask

    signal_np = np.frombuffer(out_bore, dtype=np.float64).copy()

    # Gentle wooden body/bell resonances and 20 Hz DC removal without dynamic compression.
    dc_sos = signal.butter(2, 20.0, btype="highpass", fs=sr, output="sos")
    air_sos = signal.butter(2, min(7200.0, 0.44 * sr), btype="lowpass", fs=sr, output="sos")
    b_wood, a_wood = signal.iirpeak(1280.0, Q=2.4, fs=sr)
    shaped = signal.sosfilt(dc_sos, signal_np)
    shaped = shaped + 0.16 * signal.lfilter(b_wood, a_wood, shaped)
    shaped = signal.sosfilt(air_sos, shaped)

    return cfg.output_gain * shaped
