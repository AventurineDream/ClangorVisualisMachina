"""Self-contained harmonic tables from a member's recipe or explicit WAV import."""

from __future__ import annotations

import struct
from functools import lru_cache
from pathlib import Path

import numpy as np
from scipy.io import wavfile

SIZE = 2048


def validate_table(patch: dict) -> None:
    """Require one to nine frames, each containing up to 64 signed partials."""
    rows = patch.get("harmonics")
    if not isinstance(rows, list) or not 1 <= len(rows) <= 9:
        raise ValueError("synth.harmonics requires 1 to 9 frames")
    cosine = patch.get("cosines", [[] for _ in rows])
    if not isinstance(cosine, list) or len(cosine) != len(rows):
        raise ValueError("synth.cosines must match synth.harmonics")
    for a, b in zip(rows, cosine, strict=True):
        if (
            not isinstance(a, list)
            or not isinstance(b, list)
            or not 1 <= len(a) <= 64
            or (b and len(b) != len(a))
        ):
            raise ValueError("each table frame needs 1 to 64 matching coefficients")
        if any(type(x) not in (int, float) or not -1 <= x <= 1 for x in a + b) or not any(a + b):
            raise ValueError(
                "use coefficients in [-1,1] with at least one nonzero partial per frame"
            )


def import_cycles(path: Path, cycles: int = 1) -> dict:
    """Convert consecutive cycles into portable sine and cosine coefficients."""
    if not 1 <= cycles <= 9 or not path.is_file() or path.stat().st_size > 1024**2:
        raise ValueError("choose a WAV up to 1 MiB and 1 to 9 cycles")
    try:
        _, data = wavfile.read(path)
    except (
        EOFError,
        IndexError,
        TypeError,
        ValueError,
        struct.error,
        ZeroDivisionError,
        UnboundLocalError,
    ) as exc:
        raise ValueError("cannot read cycle WAV") from exc
    if data.ndim not in (1, 2) or (data.ndim == 2 and data.shape[1] != 2):
        raise ValueError("cycle WAV must be mono or stereo")
    width, extra = divmod(len(data), cycles)
    if extra or not 32 <= width <= 8192:
        raise ValueError("each cycle needs 32 to 8192 samples of equal length")
    values = data.astype(float)
    if values.ndim == 2:
        values = values.mean(axis=1)
    # Ignore DC and Nyquist. Preserve harmonic phase and avoid retaining file paths.
    rows = values.reshape(cycles, width)
    rows -= rows.mean(axis=1, keepdims=True)
    coeff = np.fft.rfft(rows, axis=1)[:, 1 : min(65, (width + 1) // 2)]
    scale = np.max(abs(coeff), axis=1, keepdims=True)
    if not np.isfinite(scale).all() or np.any(scale < 1e-10):
        raise ValueError("the WAV contains a silent or unusable frame")
    coeff /= scale
    return dict(harmonics=(-coeff.imag).round(6).tolist(), cosines=coeff.real.round(6).tolist())


@lru_cache(maxsize=64)
def custom_frames(sines: tuple, cosines: tuple, limit: int) -> np.ndarray:
    """Construct band-limited cycles, keeping sparse upper-register frames finite."""
    out = []
    for i, sine in enumerate(sines):
        c = cosines[i] if cosines else ()
        spec = np.zeros(SIZE // 2 + 1, complex)
        spec[1 : len(sine) + 1] = -1j * np.asarray(sine)
        if c:
            spec[1 : len(c) + 1] += c
        spec[limit + 1 :] = 0
        wave = np.fft.irfft(spec, n=SIZE)
        out.append(0.58 * wave / max(np.std(wave), 1e-12))
    result = np.array(out)
    result.flags.writeable = False
    return result
