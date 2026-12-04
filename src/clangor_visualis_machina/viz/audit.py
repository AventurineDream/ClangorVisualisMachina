"""Measure color and spatial-temporal variety in rendered visual previews."""

import numpy as np

from .color import to_oklab


class VisualAudit:
    """Accumulate compact image descriptors and geometry delta from frame samples."""

    def __init__(self):
        self._hues = np.zeros(24, dtype=np.int64)
        self._chroma = []
        self._coverage = []
        self._motion = []
        self._field_sum = np.zeros((20, 32, 3), dtype=np.float64)
        self._previous = None

    def push(self, rgb: np.ndarray) -> None:
        """Record an evenly spaced, stage-resolution-independent sample."""
        ys = np.linspace(0, rgb.shape[0] - 1, 20, dtype=int)
        xs = np.linspace(0, rgb.shape[1] - 1, 32, dtype=int)
        srgb = rgb[np.ix_(ys, xs)].astype(np.float32) / 255
        linear = np.where(srgb <= 0.04045, srgb / 12.92, ((srgb + 0.055) / 1.055) ** 2.4)
        lab = to_oklab(linear)
        chroma = np.hypot(lab[..., 1], lab[..., 2])
        self._chroma.append(float(chroma.mean()))
        hue = np.mod(np.arctan2(lab[..., 2], lab[..., 1]), 2 * np.pi)
        self._hues += np.histogram(hue[chroma > 0.025], bins=24, range=(0, 2 * np.pi))[0]
        luminance = lab[..., 0]
        background = np.percentile(luminance, 20)
        self._coverage.append(float(np.mean(np.abs(luminance - background) >= 0.06)))
        if self._previous is not None:
            self._motion.append(float(np.mean(np.abs(luminance - self._previous))))
        self._previous = luminance
        self._field_sum += lab

    def result(self) -> tuple[dict[str, float], np.ndarray]:
        """Return JSON-ready metrics and a descriptor for cross-track comparisons."""
        hist = self._hues / max(1, self._hues.sum())
        report = {
            "hue_spread": float(
                np.exp(-np.sum(hist[hist > 0] * np.log(hist[hist > 0]))) / len(hist)
            )
            if hist.any()
            else 0.0,
            "mean_oklch_chroma": float(np.mean(self._chroma)),
            "spatial_coverage": float(np.mean(self._coverage)),
            "mean_motion_delta": float(np.mean(self._motion)) if self._motion else 0.0,
        }
        return report, self._field_sum / len(self._chroma)
