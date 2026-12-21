"""Save a body's physical settings from a small set of optional unit controls."""

import argparse
from dataclasses import replace

from bank import BODIES, read_body, save_body
from player import BOUNDS, bounded

MAPPING = {
    "capacity": "vital_l",
    "pressure": "max_pressure_kpa",
    "refill": "inhale_lps",
    "leak": "leak_mm2",
    "resistance": "airway_kpa_per_lps",
}


def design(template, name, folder=BODIES, **controls):
    """Change only explicit fields. Keep the original and reject collisions."""
    if controls.keys() - MAPPING.keys():
        raise ValueError(f"choose from {sorted(MAPPING)}")
    physical = {}
    for key, value in controls.items():
        bounded(key, value, 0, 1)
        field = MAPPING[key]
        low, high = BOUNDS[field]
        physical[field] = low + value * (high - low)
    return save_body(name, replace(read_body(template, folder), **physical), folder)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("template")
    parser.add_argument("name")
    for key in MAPPING:
        parser.add_argument("--" + key, type=float, default=argparse.SUPPRESS)
    print(design(**vars(parser.parse_args())))
