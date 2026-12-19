"""Topological charge of a magnetic texture (workstream W14).

The skyrmion number counts how many times a unit-vector field wraps the sphere. It is an
invariant in the plain sense I(T(x)) = I(x): smooth deformations of the texture cannot
change it. On a grid it is computed from signed spherical triangles (Berg and Luscher) and
comes out as a whole number when the border of the grid is uniform. It says nothing about
forces or gravity: it classifies configurations.
"""
import numpy as np


def _angle(a, b, c):
    """Signed solid angle of the spherical triangle a, b, c."""
    triple = np.einsum("...i,...i->...", a, np.cross(b, c))
    return 2 * np.arctan2(triple, 1 + (a * b).sum(-1) + (b * c).sum(-1) + (c * a).sum(-1))


def charge(field):
    """Skyrmion number of a field of shape (nx, ny, 3)."""
    m = np.asarray(field, float)
    m = m / np.linalg.norm(m, axis=-1, keepdims=True)
    a, b, c, d = m[:-1, :-1], m[1:, :-1], m[1:, 1:], m[:-1, 1:]
    return float((_angle(a, b, c) + _angle(a, c, d)).sum() / (4 * np.pi))


def skyrmion(size=64, radius=24.0, winding=1, helicity=0.0, polarity=-1):
    """A texture whose core points along `polarity` and whose surroundings point the other way.

    helicity 0 gives a Neel texture, pi/2 a Bloch one. Its charge is polarity * winding."""
    axis = np.arange(size) - (size - 1) / 2
    x, y = np.meshgrid(axis, axis, indexing="ij")
    r, phi = np.hypot(x, y), np.arctan2(y, x)
    theta = np.where(r < radius, np.pi * (1 - r / radius), 0.0)
    angle = winding * phi + helicity
    return np.stack([np.sin(theta) * np.cos(angle), np.sin(theta) * np.sin(angle), -polarity * np.cos(theta)], axis=-1)


def rotate(field, angle):
    """Turn every spin about the z axis: a smooth deformation."""
    c, s = np.cos(angle), np.sin(angle)
    return np.stack([c * field[..., 0] - s * field[..., 1], s * field[..., 0] + c * field[..., 1], field[..., 2]], -1)


def ripple(field, amount=0.2, seed=0):
    """Add a smooth, small disturbance inside the grid and renormalize."""
    rng = np.random.default_rng(seed)
    n = field.shape[0]
    grid = np.linspace(0, np.pi, n)
    envelope = np.sin(grid)[:, None] * np.sin(grid)[None, :]            # zero on the border
    wave = sum(rng.standard_normal(3) * np.sin((k + 1) * grid)[:, None, None] * np.cos(k * grid)[None, :, None]
               for k in range(3))
    out = field + amount * envelope[..., None] * wave
    return out / np.linalg.norm(out, axis=-1, keepdims=True)


def winding_number(angles):
    """How many times planar spins turn around a closed loop."""
    steps = np.diff(np.concatenate([angles, angles[:1]]))
    return float(((steps + np.pi) % (2 * np.pi) - np.pi).sum() / (2 * np.pi))
