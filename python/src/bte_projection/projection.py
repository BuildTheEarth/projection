"""Public conversion API between Minecraft and WGS84 coordinates.

Port of ``net.buildtheearth.Projection``.
"""

from __future__ import annotations

import math
from typing import Iterable, List, Tuple, Union

from .airocean import ModifiedAirocean
from .exceptions import OutOfProjectionBoundsError
from .geographic_projection import (
    GeographicProjection,
    OffsetProjectionTransform,
    Orientation,
    ScaleProjectionTransform,
    orient_projection,
)
from .models import GeographicalCoordinate, MinecraftCoordinate

SCALE = 7318261.522857145


def _build_projection() -> GeographicProjection:
    projection: GeographicProjection = ModifiedAirocean()
    projection = orient_projection(projection, Orientation.UPRIGHT)
    projection = ScaleProjectionTransform(projection, SCALE, SCALE)
    projection = OffsetProjectionTransform(projection, 0, 0)
    return projection


PROJECTION: GeographicProjection = _build_projection()
"""The configured BTE projection pipeline. Works on ``(lon, lat)`` / ``(x, z)``."""

MinecraftLike = Union[MinecraftCoordinate, Tuple[float, float]]
GeographicalLike = Union[GeographicalCoordinate, Tuple[float, float]]


def _require_finite(a: float, b: float) -> None:
    if not (math.isfinite(a) and math.isfinite(b)):
        raise OutOfProjectionBoundsError("Coordinate components must be finite numbers")


def to_geo(coordinate: MinecraftLike) -> GeographicalCoordinate:
    """Convert a Minecraft coordinate ``(x, z)`` to a WGS84 coordinate ``(latitude, longitude)``.

    :raises OutOfProjectionBoundsError: if the coordinate is outside the projection.
    """
    x, z = coordinate
    _require_finite(x, z)
    lon, lat = PROJECTION.to_geo(x, z)
    return GeographicalCoordinate(lat, lon)


def to_minecraft(coordinate: GeographicalLike) -> MinecraftCoordinate:
    """Convert a WGS84 coordinate ``(latitude, longitude)`` to a Minecraft coordinate ``(x, z)``.

    :raises OutOfProjectionBoundsError: if the coordinate is outside the projection.
    """
    lat, lon = coordinate
    _require_finite(lat, lon)
    x, z = PROJECTION.from_geo(lon, lat)
    return MinecraftCoordinate(x, z)


def to_geo_batch(coordinates: Iterable[MinecraftLike]) -> List[GeographicalCoordinate]:
    """Convert many Minecraft coordinates. Raises on the first out-of-bounds coordinate."""
    return [to_geo(c) for c in coordinates]


def to_minecraft_batch(coordinates: Iterable[GeographicalLike]) -> List[MinecraftCoordinate]:
    """Convert many WGS84 coordinates. Raises on the first out-of-bounds coordinate."""
    return [to_minecraft(c) for c in coordinates]
