"""Vectorized spatial fields and bounded motion for scene painters."""

from __future__ import annotations

import math

import numpy as np


def _hash(x, y):
    """Map lattice sites to repeatable values without mutable RNG state."""
    value = np.sin(127.1 * x + 311.7 * y) * 43758.5453123
    return value - np.floor(value)


def _noise(x, y):
    ix, iy = np.floor(x), np.floor(y)
    dx, dy = x - ix, y - iy
    u, v = dx * dx * (3 - 2 * dx), dy * dy * (3 - 2 * dy)
    top = _hash(ix, iy) * (1 - u) + _hash(ix + 1, iy) * u
    bottom = _hash(ix, iy + 1) * (1 - u) + _hash(ix + 1, iy + 1) * u
    return top * (1 - v) + bottom * v


def warped_fbm(x, y, t: float, *, octaves: int = 5) -> np.ndarray:
    """Sample a smoothly advecting, domain-warped fractal Brownian motion field."""
    if not 1 <= octaves <= 10:
        raise ValueError("octaves must be between 1 and 10")
    x, y = np.broadcast_arrays(x, y)
    u = x + 1.1 * _noise(x * 0.65 + t * 0.13, y * 0.65)
    v = y + 1.1 * _noise(x * 0.65, y * 0.65 - t * 0.11)
    field = np.zeros_like(u, dtype=np.float32)
    for octave in range(octaves):
        frequency = 2**octave
        field += _noise(u * frequency + octave * 23, v * frequency) / frequency
    return field / (2 - 2 ** (1 - octaves))


def escape_contours(x, y, *, julia: complex | None = None, iterations: int = 28) -> np.ndarray:
    """Return an exterior distance estimate for a Julia or Mandelbrot field."""
    if not 1 <= iterations <= 256:
        raise ValueError("iterations must be between 1 and 256")
    points = np.asarray(x) + 1j * np.asarray(y)
    z = points.copy() if julia is not None else np.zeros_like(points)
    c = julia if julia is not None else points
    dz = np.ones_like(z) if julia is not None else np.zeros_like(z)
    active = np.ones_like(z, dtype=bool)
    for _ in range(iterations):
        dz = np.where(active, 2 * z * dz + (julia is None), dz)
        z = np.where(active, z * z + c, z)
        active &= np.abs(z) <= 4
        if not np.any(active):
            break
    radius = np.maximum(np.abs(z), 1)
    distance = radius * np.log(radius) / np.maximum(np.abs(dz), 1e-12)
    return np.where(active, 0, distance).astype(np.float32)


def voronoi_faults(x, y, t: float) -> np.ndarray:
    """Return the distance gap between the nearest two moving cellular sites."""
    x, y = np.broadcast_arrays(x, y)
    ix, iy = np.floor(x), np.floor(y)
    first = np.full(x.shape, np.inf)
    second = first.copy()
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            px, py = ix + dx, iy + dy
            phase = 2 * np.pi * _hash(px, py)
            fx = px + 0.5 + 0.32 * np.sin(phase + t * 0.33)
            fy = py + 0.5 + 0.32 * np.cos(phase - t * 0.24)
            distance = (x - fx) ** 2 + (y - fy) ** 2
            second = np.minimum(second, np.maximum(first, distance))
            first = np.minimum(first, distance)
    return (np.sqrt(second) - np.sqrt(first)).astype(np.float32)


def branch_segments(depth: int, *, angle: float = 0.45, shrink: float = 0.68) -> np.ndarray:
    """Expand the binary branching L-system into start/end line segments."""
    if not 0 <= depth <= 10 or not 0 < shrink < 1:
        raise ValueError("expected depth 0..10 and shrink between zero and one")
    start = np.zeros((1, 2))
    heading = np.array([math.pi / 2])
    rows = []
    for level in range(depth + 1):
        end = start + shrink**level * np.column_stack((np.cos(heading), np.sin(heading)))
        rows.append(np.stack((start, end), axis=1))
        start = np.repeat(end, 2, axis=0)
        heading = (heading[:, None] + np.array([-angle, angle])).ravel()
    return np.concatenate(rows)


def superformula(theta, *, symmetry: int, n1: float = 1.0, n2: float = 1.0, n3: float = 1.0):
    """Return radial distances for a closed superformula orbit."""
    if symmetry < 1 or min(n1, n2, n3) <= 0:
        raise ValueError("superformula symmetry and exponents must be positive")
    angle = symmetry * np.asarray(theta) / 4
    return (np.abs(np.cos(angle)) ** n2 + np.abs(np.sin(angle)) ** n3) ** (-1 / n1)


def elastic_travel(t, *, period: float, damping: float = 4.0) -> np.ndarray:
    """Move repeatedly from zero to one and back with spring-damped settling."""
    if period <= 0 or damping <= 0:
        raise ValueError("period and damping must be positive")
    cycle = np.asarray(t) * 2 / period
    phase = np.mod(cycle, 1)
    settle = 1 - np.exp(-damping * phase**2) * np.cos(2.5 * np.pi * phase) * (1 - phase) ** 2 * (
        1 + 2 * phase
    )
    return np.where(np.mod(np.floor(cycle), 2) == 0, settle, 1 - settle)
