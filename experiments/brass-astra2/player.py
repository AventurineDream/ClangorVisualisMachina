"""Prototype of a single wind player's air supply and mouth geometry, independent of horn."""

from dataclasses import dataclass, fields
from math import exp, sqrt
from weakref import proxy

import numpy as np

# Ranges are authoring limits for a synthetic performer, not population norms.
BOUNDS = {
    "vital_l": (1, 9),
    "inhale_lps": (0, 6),
    "compliance_l_kpa": (0.35, 3),
    "max_pressure_kpa": (1, 22),
    "airway_kpa_per_lps": (0.04, 2.5),
    "mass_kg": (35, 160),
    "vo2_max": (12, 95),
    "smoke_response": (0, 1),
    "fatigue_response": (0, 1),
    "years": (0, 90),
    "cigarettes_day": (0, 100),
    "years_since": (0, 90),
    "response_ms": (1, 65),
    "tongue_ms": (3, 80),
    "fold_mm": (8, 26),
    "fold_stress_kpa": (5, 60),
    "glottis_mm": (1, 9),
    "tract_mm": (120, 210),
    "throat_mm2": (50, 600),
    "palate_mm": (12, 35),
    "tongue_mm": (50, 115),
    "tongue_width_mm": (20, 60),
    "arch_mm": (3, 26),
    "tongue_front": (0, 1),
    "jaw_mm": (1, 16),
    "cheek_ml_kpa": (0, 9),
    "lip_mm": (3, 16),
    "lip_width_mm": (6, 24),
    "lip_gap_mm": (0.1, 1.5),
    "leak_mm2": (0, 3),
}


def bounded(name, value, low, high):
    """Validate a finite scalar without accepting Python booleans."""
    if type(value) not in (int, float) or not low <= value <= high:
        raise ValueError(f"{name} must be in [{low}, {high}]")


@dataclass(frozen=True)
class Player:
    """Air supply and face geometry with two opt-in speculative response curves."""

    vital_l: float = 4.5
    inhale_lps: float = 2.4
    compliance_l_kpa: float = 1.05
    max_pressure_kpa: float = 11
    airway_kpa_per_lps: float = 0.18
    mass_kg: float = 70
    vo2_max: float = 42
    smoke_response: float = 0
    fatigue_response: float = 0
    smoking: str = "never"
    years: float = 0
    cigarettes_day: float = 0
    years_since: float = 0
    response_ms: float = 7
    tongue_ms: float = 12
    fold_mm: float = 16
    fold_stress_kpa: float = 21
    glottis_mm: float = 4.2
    tract_mm: float = 171
    throat_mm2: float = 240
    palate_mm: float = 21
    tongue_mm: float = 84
    tongue_width_mm: float = 38
    arch_mm: float = 15
    tongue_front: float = 0.5
    tongue_shape: str = "arched"
    jaw_mm: float = 7
    cheek_ml_kpa: float = 0.85
    lip_mm: float = 8
    lip_width_mm: float = 13
    lip_gap_mm: float = 0.38
    leak_mm2: float = 0.08

    def __post_init__(self):
        for name, bounds in BOUNDS.items():
            bounded(name, getattr(self, name), *bounds)
        if self.tongue_shape not in ("arched", "flat", "pointed"):
            raise ValueError("tongue_shape must be arched, flat or pointed")
        if self.smoking not in ("never", "current", "former"):
            raise ValueError("smoking must be never, current or former")
        if self.smoking == "never" and (self.years or self.cigarettes_day):
            raise ValueError("use current or former with a smoking history")
        if self.smoking != "never" and not (self.years and self.cigarettes_day):
            raise ValueError("provide years and cigarettes_day for the history")
        if self.years_since and self.smoking != "former":
            raise ValueError("years_since requires former smoking status")

    @property
    def pack_years(self):
        """Exposure index, assuming 20 cigarettes per pack."""
        return self.years * self.cigarettes_day / 20

    @property
    def obstruction(self):
        """Fictional response to cumulative exposure plus a reversible recent component."""
        if not self.smoke_response or self.smoking == "never":
            return 0.0
        cumulative = self.pack_years / (self.pack_years + 15)
        recent = self.cigarettes_day / (self.cigarettes_day + 10)
        if self.smoking == "former":
            recent *= exp(-self.years_since / 2)
        return self.smoke_response * (0.68 * cumulative + 0.32 * recent)

    @property
    def work_scale(self):
        """Artist calibration in watts, not a measured respiratory efficiency."""
        return self.vo2_max * self.mass_kg / 1000 * 20000 / 60 * 0.002

    @property
    def voice_hz(self):
        """Ideal string approximation for deliberate voicing, using tissue density 1040 kg/m3."""
        return sqrt(self.fold_stress_kpa * 1000 / 1040) / (2 * self.fold_mm * 0.001)


def profile(data):
    """Resolve a sparse TOML table, rejecting misspellings before synthesis."""
    if not isinstance(data, dict):
        raise ValueError("player must be a table")
    valid = {f.name for f in fields(Player)}
    if unknown := data.keys() - valid:
        raise ValueError(f"unknown player setting {sorted(unknown)}, choose from {sorted(valid)}")
    return Player(**data)


# Approximate vocal tract gestures, each a dorsal lift, front shift and jaw offset in mm.
VOWELS = {
    "ah": (0.61, -0.12, 3),
    "oh": (0.78, -0.14, 0),
    "oo": (0.98, -0.20, -2),
    "ee": (1.22, 0.21, -3),
}


@dataclass(frozen=True)
class Gesture:
    """A local player command on a timed step."""

    vowel: str = "oh"
    throat: float = 0.75
    voice: float = 0
    inhale: float = 1

    def __post_init__(self):
        if not isinstance(self.vowel, str) or self.vowel not in VOWELS:
            raise ValueError("vowel must be ah, oh, oo or ee")
        for name in ("throat", "voice", "inhale"):
            bounded(name, getattr(self, name), 0, 1)


@dataclass(frozen=True)
class Step:
    """Half-open interval in the host's sample clock."""

    start: int
    end: int
    gesture: Gesture


@dataclass(frozen=True)
class Load:
    """A horn's pressure scale and effective steady flow area at its inlet."""

    pressure_kpa: float
    area_mm2: float

    def __post_init__(self):
        bounded("pressure_kpa", self.pressure_kpa, 0.1, 25)
        bounded("area_mm2", self.area_mm2, 0.1, 50)


def geometry(p, g):
    """Four piecewise cylindrical areas from throat to teeth, plus glottis and lips."""
    lift, front, jaw = VOWELS[g.vowel]
    center = np.clip(p.tongue_front + front, 0, 1)
    x = np.array([0.15, 0.52, 0.86])
    power = {"flat": 4, "arched": 2, "pointed": 1.1}[p.tongue_shape]
    height = (
        p.arch_mm * lift * np.exp(-((abs(x - center) * 0.92 * p.tract_mm / p.tongue_mm) ** power))
    )
    gap = p.palate_mm + (p.jaw_mm + jaw) * x - height
    # Keep a small passage even for extreme stylized settings.
    oral = np.maximum(9, gap * np.clip(49 - 0.58 * p.tongue_width_mm, 10, 40))
    throat = p.throat_mm2 * (0.35 + 0.85 * g.throat)
    folds = p.fold_mm * p.glottis_mm * (0.18 + 1.08 * g.throat) * (1 - 0.62 * g.voice)
    opening = p.lip_width_mm * p.lip_gap_mm * np.clip(1 + 0.032 * (p.jaw_mm + jaw - 7), 0.4, 1.6)
    return np.array([throat, *oral, folds, opening])


def flow(source, resistance, loss):
    """Invert pressure = R q + K q² for positive pressure, kPa and L/s."""
    if source <= 0:
        return 0.0
    return 2 * source / (resistance + sqrt(resistance**2 + 4 * loss * source))


@dataclass
class Performance:
    """Low-rate pressure, flow and geometry available to instrument-specific adapters."""

    frame: np.ndarray
    pressure: np.ndarray
    flow: np.ndarray
    air: np.ndarray
    effort: np.ndarray
    strain: np.ndarray
    intake: np.ndarray
    areas: np.ndarray
    voice: np.ndarray
    start_l: float
    inhaled_l: float
    exhaled_l: float
    starved_s: float

    def summary(self, player, rate, *, coughing=False):
        """Return a compact set of playing diagnostics, including inactive modifiers."""
        warnings = []
        if self.starved_s > 0:
            warnings.append("Low air. Leave a longer rest or shorten this line.")
        if player.smoke_response and not player.pack_years:
            warnings.append("No exposure history. smoke_response is inactive.")
        if player.pack_years and not player.smoke_response:
            warnings.append("Exposure recorded only. Set airway resistance independently.")
        if not coughing and not np.any(self.voice):
            warnings.append("No voiced notes. Fold stress is inactive.")
        return dict(
            start_l=self.start_l,
            remaining_l=float(self.air[-1]),
            minimum_l=float(min(self.air)),
            inhaled_l=self.inhaled_l,
            exhaled_l=self.exhaled_l,
            low_air_s=self.starved_s,
            peak_mouth_kpa=float(max(self.pressure)),
            peak_flow_lps=float(max(self.flow)),
            peak_expiratory_w=float(max(self.effort)),
            oxygen_ceiling_l_min=player.mass_kg * player.vo2_max / 1000,
            pack_years=player.pack_years,
            speculative=dict(
                smoke_response=player.smoke_response,
                fatigue_response=player.fatigue_response,
                obstruction=player.obstruction,
                work_scale_w=player.work_scale,
                peak_strain=float(max(self.strain)),
                peak_inhale_lps=float(max(self.intake)),
            ),
            voiced_hz=player.voice_hz if np.any(self.voice) else None,
            warnings=warnings,
            history=[
                dict(
                    seconds=round(float(self.frame[i] / rate), 3),
                    strain=round(float(self.strain[i]), 4),
                    remaining_l=round(float(self.air[i]), 3),
                    mouth_kpa=round(float(self.pressure[i]), 3),
                )
                for i in range(0, len(self.frame), round(rate / (4 * round(rate / 1000))))
            ],
        )

    def sample(self, values, count):
        """Interpolate control-rate data on the audio sample clock."""
        return np.interp(np.arange(count), self.frame, values)


@dataclass
class Reserve:
    """Transient state at a control boundary. Never serialized into a body."""

    litres: float
    command: float = 0
    mouth: float = 0
    debt: float = 0
    elapsed_s: float = 0
    forced_at: int | None = None


class Timeline:
    """Session input lanes and air ledger. Loads belong to the instrument adapters."""

    def __init__(self, rate, count, load, smoke, attacks, splits=()):
        if any(not 0 < k < count for k in splits):
            raise ValueError("use interior control boundaries")
        self.hop = round(rate / 1000)
        self.frame = np.arange(0, count, self.hop)
        self.scale = np.full(len(self.frame), load.pressure_kpa, dtype=float)
        self.area = np.full(len(self.frame), load.area_mm2, dtype=float)
        self.smoke = np.broadcast_to(smoke, self.scale.shape)
        if not np.all((self.smoke >= 0) & (self.smoke <= 1)):
            raise ValueError("smoke must be in [0,1]")
        self.attacks = set(np.searchsorted(self.frame, attacks))
        self.splits = np.unique(np.searchsorted(self.frame, [*splits, count]))

    def begin(self, p, fill):
        """Allocate one continuous control clock with a single declared fill."""
        self.capacity = p.vital_l * (1 - 0.42 * self.smoke)
        self.start = fill * self.capacity[0]
        self.snapshots = {}
        self.leak, self.spill, self.forced = np.zeros((3, len(self.frame)))


def perform(p, load, rate, demand, steps, *, fill=0.82, motion=None, timeline=None):
    """Solve a lung reservoir feeding a compliant mouth and a passive inlet load.

    Demand is a normalized pressure target on the audio clock. Load is the
    instrument's effective mean aperture in series with the player's lip gap.
    Returned pressure is in kPa, flow in L/s, remaining usable volume in L.
    """
    if (
        rate < 4000
        or demand.ndim != 1
        or not len(demand)
        or not np.all((demand >= 0) & (demand <= 1))
    ):
        raise ValueError("supply mono pressure demand in [0,1] at >=4000 Hz")
    bounded("fill", fill, 0, 1)
    hop = round(rate / 1000)
    frame = np.arange(0, len(demand), hop)
    dt = hop / rate
    paths = np.zeros((7, len(frame)))
    refill = np.zeros(len(frame))
    last = 0
    for step in steps:
        if not last <= step.start < step.end <= len(demand):
            raise ValueError("use ordered non-overlapping steps in range")
        a, b, c = np.searchsorted(frame, [last, step.start, step.end])
        g = step.gesture
        if step.start - last >= 0.12 * rate and last:
            # A brief pause for opening and closing the mouth during a catch breath.
            opening = a + round(0.035 / dt)
            closing = b - round(0.025 / dt)
            # Ease into the draw and relax toward the next attack. The
            # peak remains the player's ceiling even on a long rest.
            phase = (np.arange(closing - opening) + 0.5) / (closing - opening)
            window = np.minimum(phase / 0.18, (1 - phase) / 0.32)
            refill[opening:closing] = g.inhale * np.sin(0.5 * np.pi * np.minimum(1, window)) ** 2
        paths[:, a:c] = np.r_[geometry(p, g), g.voice][:, None]
        last = step.end
    if last == 0:
        raise ValueError("supply at least one step")
    paths[:, c:] = paths[:, c - 1, None]
    # Smooth tongue and larynx motion. Never reset volume at a note boundary.
    for k in range(1, len(frame)):
        paths[:, k] = paths[:, k - 1] + (1 - exp(-dt * 1000 / p.tongue_ms)) * (
            paths[:, k] - paths[:, k - 1]
        )
    area = paths[:6]
    targets = demand[frame]
    if motion is not None:
        targets = motion.drive(targets, area)
    # Bernoulli flow coefficient for air at 1.2 kg/m³, discharge coefficient 0.7.
    coeff = 0.7 * sqrt(2000 / 1.2) * 0.001
    loss = np.sum(1 / (coeff * area[:5]) ** 2, axis=0)
    n = len(frame)
    live = timeline is not None
    if live:
        timeline.begin(p, fill)
        timeline = proxy(timeline)
        scale, aperture, smoke = timeline.scale, timeline.area, timeline.smoke
        capacity = timeline.capacity
    else:
        scale = np.full(n, load.pressure_kpa)
        aperture = np.full(n, load.area_mm2)
        smoke = np.zeros(n)
        capacity = np.full(n, p.vital_l, dtype=float)
    effective = 1 / np.sqrt(1 / aperture**2 + 1 / area[5] ** 2)
    outlet = coeff * (effective + p.leak_mm2)
    pressure, volume, stream, effort, strain, intake = np.zeros((6, n))
    inhaled = exhaled = starved = 0.0
    # Extra exposure occupies the remaining range of the saved history response.
    obstruction = p.obstruction + (1 - p.obstruction) * smoke
    resistance = p.airway_kpa_per_lps * (1 + 6 * obstruction)
    loss += 18 * obstruction**2
    refill_rate = p.inhale_lps * (1 - 0.82 * obstruction)
    fatigue = p.fatigue_response + (1 - p.fatigue_response) * smoke
    budget = p.work_scale
    recovery_time = 5 * sqrt(2.94 / (p.vo2_max * p.mass_kg / 1000))
    response = 1 - exp(-1000 * dt / p.response_ms)
    storage = (p.cheek_ml_kpa + 0.5) * 0.001 / dt

    commands = np.zeros(n)

    def advance(state, first, stop, *, project=False, dt=dt, response=response, storage=storage):
        """Advance exactly the owned ticks. Keep cheek storage and debt across blocks."""
        nonlocal inhaled, exhaled, starved
        air, command, mouth, debt, forced = (
            state.litres,
            state.command,
            state.mouth,
            state.debt,
            state.forced_at,
        )
        for offset in range(first, stop):
            k = first if project else offset
            limit = capacity[k]
            target = targets[k] * scale[k]
            draw = refill[k]
            if live and not project:
                # Capacity reductions dump excess to ambient. Expanding creates no air.
                timeline.spill[k] = max(0.0, air - limit)
                air = min(air, limit)
                if k in timeline.attacks:
                    forced = None
                if forced is not None and target:
                    # A failed slur stays broken until a fresh articulation.
                    t = (k - forced) * dt
                    draw = min(1.0, max(0.0, (t - 0.045) / 0.07), max(0.0, (0.55 - t) / 0.1))
                    timeline.forced[k] = draw
                    target = 0.0
            incoming = min(limit - air, refill_rate[k] * draw * dt) if target == 0 else 0.0
            if not project:
                intake[k] = incoming / dt
                inhaled += incoming
            air += incoming
            fraction = air / limit
            recoil = (air - 0.4 * limit) / p.compliance_l_kpa
            ceiling = max(0.0, p.max_pressure_kpa + recoil)
            command += response * (target - command)
            command = min(target, command)
            exit_area = outlet[k] if target else coeff * 55
            drive = min(command, ceiling) * min(1.0, fraction / 0.12)
            drive *= 1 - 0.64 * debt
            if not project and target > 0.1 and fraction < 0.12:
                starved += dt
            # Backward Euler on compliant mouth pressure with bounded reservoir supply.
            lo, hi = 0.0, max(mouth, drive)
            for _ in range(17):
                mid = (lo + hi) / 2
                supply = min(air / dt, flow(drive - mid, resistance[k], loss[k]))
                if supply - exit_area * sqrt(mid) > storage * (mid - mouth):
                    lo = mid
                else:
                    hi = mid
            mouth = (lo + hi) / 2
            if mouth < 1e-12:
                mouth = 0.0
            q = min(air / dt, flow(drive - mouth, resistance[k], loss[k]))
            if live:
                # As the seal fails, part of the player's leak vents upstream of
                # the weakened mouth. A sealed player can approach zero forever.
                bypass = (
                    coeff * p.leak_mm2 * sqrt(min(command, ceiling)) * max(0.0, 1 - fraction / 0.12)
                )
                lost = min(air, dt * (q + bypass))
                normal = q * dt * effective[k] / (effective[k] + p.leak_mm2)
                if not project:
                    timeline.leak[k] = max(0.0, lost - normal)
                if lost == air and air > 0 and target:
                    forced = k
                air -= lost
                q = lost / dt
                if not project:
                    exhaled += lost
            else:
                air -= dt * q
                exhaled += dt * q
            work = max(0.0, drive - recoil) * q
            if fatigue[k]:
                build = fatigue[k] * (work / budget) ** 1.4 / 3
                recovery = (1 if target == 0 else 0.35) / recovery_time
                debt = (debt + dt * build) / (1 + dt * (build + recovery))
            elif debt:
                debt /= 1 + dt * (1 if target == 0 else 0.35) / recovery_time
            if project:
                if air == 0:
                    return (offset - first + 1) * dt, "crossing"
                if ceiling == 0:
                    return None, "pressure ceiling"
                continue
            commands[k] = command
            strain[k] = debt
            pressure[k], volume[k], stream[k], effort[k] = mouth, air, q, work
        if project:
            return None, "beyond 60 s"
        return Reserve(air, command, mouth, debt, min(stop * hop, len(demand)) / rate, forced)

    state = Reserve(fill * capacity[0])
    first = 0
    for stop in timeline.splits if live else [n]:
        state = advance(state, first, stop)
        if live:
            timeline.snapshots[int(stop)] = state
        first = stop
    if live:

        def hold(k):
            """Freeze the load, target, geometry and automation, letting effort evolve."""
            if volume[k] == 0:
                return 0.0, "empty"
            if not targets[k] or not commands[k]:
                return None, "no drain"
            if not p.leak_mm2:
                return None, "sealed low-air limit"
            # A 10 ms projection step keeps long holds cheap. Written automation
            # always uses the original control clock above.
            start = Reserve(volume[k], commands[k], pressure[k], strain[k])
            return advance(
                start,
                k,
                k + 6000,
                project=True,
                dt=0.01,
                response=1 - exp(-10 / p.response_ms),
                storage=(p.cheek_ml_kpa + 0.5) * 0.1,
            )

        timeline.hold = hold
    return Performance(
        frame,
        pressure,
        stream,
        volume,
        effort,
        strain,
        intake,
        area,
        paths[6],
        fill * capacity[0],
        inhaled,
        exhaled,
        starved,
    )


def inhalation(air, rate, count, seed, amount):
    """Off-axis intake sound from actual refill flow, on its own deterministic stream."""
    from scipy import signal

    bounded("inhale_sound", amount, 0, 1)
    q = air.sample(air.intake, count)
    # Smooth the edges of a catch breath before applying a turbulence law.
    width = 2 * round(0.022 * rate) + 1
    window = np.hanning(width)
    q = signal.fftconvolve(q, window / window.sum(), mode="same")
    q = np.maximum(0, q - 1e-10)
    rng = np.random.default_rng([seed, 118, 1])
    noise = signal.sosfilt(
        signal.butter(2, [450, 3300], fs=rate, btype="bandpass", output="sos"),
        rng.standard_normal(count),
    )
    return 0.008 * amount * (q / 2.2) ** 1.5 * noise
