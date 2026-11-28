"""Low-level math helpers shared by the projection implementations.

Direct port of ``net.buildtheearth.MathUtils``.
"""

from __future__ import annotations

import math
from typing import List, Sequence

ROOT3: float = math.sqrt(3)
"""Square root of 3."""

TAU: float = 2 * math.pi
"""Two times pi."""

Vector = List[float]
Matrix = List[List[float]]


def geo_to_spherical(geo: Sequence[float]) -> Vector:
    """Convert ``(longitude, latitude)`` in degrees to ``(longitude, colatitude)`` in radians."""
    lam = math.radians(geo[0])
    phi = math.radians(90 - geo[1])
    return [lam, phi]


def spherical_to_geo(spherical: Sequence[float]) -> Vector:
    """Convert ``(longitude, colatitude)`` in radians to ``(longitude, latitude)`` in degrees."""
    lon = math.degrees(spherical[0])
    lat = 90 - math.degrees(spherical[1])
    return [lon, lat]


def spherical_to_cartesian(spherical: Sequence[float]) -> Vector:
    """Convert spherical coordinates on the unit sphere to Cartesian ``(x, y, z)``."""
    sinphi = math.sin(spherical[1])
    x = sinphi * math.cos(spherical[0])
    y = sinphi * math.sin(spherical[0])
    z = math.cos(spherical[1])
    return [x, y, z]


def cartesian_to_spherical(cartesian: Sequence[float]) -> Vector:
    """Convert Cartesian coordinates to the spherical coordinates of the normalized vector."""
    lam = math.atan2(cartesian[1], cartesian[0])
    phi = math.atan2(
        math.sqrt(cartesian[0] * cartesian[0] + cartesian[1] * cartesian[1]),
        cartesian[2],
    )
    return [lam, phi]


def produce_zyz_rotation_matrix(a: float, b: float, c: float) -> Matrix:
    """Build a Z-Y-Z Euler rotation matrix."""
    sina = math.sin(a)
    cosa = math.cos(a)
    sinb = math.sin(b)
    cosb = math.cos(b)
    sinc = math.sin(c)
    cosc = math.cos(c)

    return [
        [
            cosa * cosb * cosc - sinc * sina,
            -sina * cosb * cosc - sinc * cosa,
            cosc * sinb,
        ],
        [
            sinc * cosb * cosa + cosc * sina,
            cosc * cosa - sinc * cosb * sina,
            sinc * sinb,
        ],
        [
            -sinb * cosa,
            sinb * sina,
            cosb,
        ],
    ]


def mat_vec_prod(matrix: Matrix, vector: Sequence[float]) -> Vector:
    """Multiply a square matrix with a vector of the same dimension."""
    result = []
    for row in matrix:
        acc = 0.0
        for j, m in enumerate(row):
            acc += m * vector[j]
        result.append(acc)
    return result
