"""Provisional consumer example for a third wind adapter. No flute changes or tuning."""

import numpy as np
from bank import read_body
from player import Load
from respiration import deliver


def jet_inputs(line, player_name, demand, *, load: Load, tempo, smoke=0):
    """Pass one already-articulated request. Let the jet adapter choose its load."""
    body = read_body(player_name)
    clock, air, gesture, _, _ = deliver(
        line, player_name, body, demand, [load] * len(line.notes), tempo, lanes={"smoke": smoke}
    )
    jaw, interruption, throat = gesture.couple(air)
    kpa = air.sample(air.pressure, line.frames)
    # Example jet speed from pressure drop in Pa and air density in kg/m³.
    # The instrument chooses how jaw changes aim, how to mix the throat source,
    # its pitch reference and its gate. Do not multiply by velocity a second time.
    return dict(
        pressure_kpa=kpa,
        jet_m_s=np.sqrt(2 * 1000 * kpa / 1.2),
        jaw_cents=jaw,
        interruption=interruption,
        throat=throat,
        clock=clock,
    )
