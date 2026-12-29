"""Sweep all 38 concert fingerings at three dynamics with the same noise seed."""

import json
import math

import numpy as np
from flute_carbon import parse_score_text, synthesize_score
from flute_carbon.qa import estimate_f0_hz


def measure():
    """Report settled pitch and level between 200 and 390 ms on half-second gates."""
    results = []
    for velocity, breath in [(0.36, 0.62), (0.68, 0.76), (0.9, 0.90)]:
        for key in range(59, 97):
            score = parse_score_text(
                f"notes=[{{midi={key},time=0.0,duration=0.50,velocity={velocity},"
                f"breath={breath},vibrato=0}}]\ntail_seconds=0.12"
            )
            y = synthesize_score(score)
            if not np.isfinite(y).all() or y[0] or y[-1]:
                raise ValueError(f"nonfinite output or open endpoint at {key}")
            sr = score.sample_rate
            target = 440 * 2 ** ((key - 69) / 12)
            segment = y[round(0.2 * sr) : round(0.39 * sr)]
            measured = estimate_f0_hz(segment, sr, target)
            results.append(
                dict(
                    midi=key,
                    velocity=velocity,
                    breath=breath,
                    cents=1200 * math.log2(measured / target) if measured else None,
                    rms_dbfs=20 * math.log10(max(1e-12, float(np.std(segment)))),
                    sample_peak=float(np.max(np.abs(y))),
                )
            )
    return results


if __name__ == "__main__":
    print(json.dumps(measure(), indent=2, allow_nan=False))
