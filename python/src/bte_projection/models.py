"""Coordinate data models."""

from __future__ import annotations

from typing import NamedTuple


class GeographicalCoordinate(NamedTuple):
    """WGS84 coordinate in degrees. Latitude is always the first component."""

    latitude: float
    longitude: float


class MinecraftCoordinate(NamedTuple):
    """Minecraft world coordinate."""

    x: float
    z: float

    @property
    def block_x(self) -> int:
        """Block X coordinate (truncated toward zero, like Java's ``(int)`` cast)."""
        return int(self.x)

    @property
    def block_z(self) -> int:
        """Block Z coordinate (truncated toward zero, like Java's ``(int)`` cast)."""
        return int(self.z)
