"""Base projection type and projection transforms.

Ports of ``GeographicProjection``, ``ProjectionTransform``, ``ScaleProjectionTransform``,
``OffsetProjectionTransform`` and ``UprightOrientationProjectionTransform``.

All geographic coordinates are ``(longitude, latitude)`` in degrees at this level.
"""

from __future__ import annotations

import math
from abc import ABC, abstractmethod
from enum import Enum
from typing import List

from .exceptions import OutOfProjectionBoundsError


class Orientation(Enum):
    NONE = "none"
    UPRIGHT = "upright"
    SWAPPED = "swapped"


class GeographicProjection(ABC):
    """Projects points between the geographic space and a 2D projected space."""

    @abstractmethod
    def to_geo(self, x: float, y: float) -> List[float]:
        """Convert map coordinates to ``[longitude, latitude]`` in degrees.

        :raises OutOfProjectionBoundsError: if the point cannot be mapped.
        """

    @abstractmethod
    def from_geo(self, longitude: float, latitude: float) -> List[float]:
        """Convert geographic coordinates (degrees) to ``[x, y]`` map coordinates.

        :raises OutOfProjectionBoundsError: if the point cannot be mapped.
        """

    @abstractmethod
    def meters_per_unit(self) -> float:
        """Rough estimate of the scale of this projection."""

    def bounds(self) -> List[float]:
        """Return ``[min x, min y, max x, max y]`` on the projected space."""
        try:
            b = [
                self.from_geo(-180, 0)[0],
                self.from_geo(0, -90)[1],
                self.from_geo(180, 0)[0],
                self.from_geo(0, 90)[1],
            ]
        except OutOfProjectionBoundsError:
            return [0.0, 0.0, 1.0, 1.0]

        if b[0] > b[2]:
            b[0], b[2] = b[2], b[0]
        if b[1] > b[3]:
            b[1], b[3] = b[3], b[1]
        return b

    def upright(self) -> bool:
        """Whether the north pole is projected north of the south pole (north is negative Z)."""
        try:
            return self.from_geo(0, 90)[1] <= self.from_geo(0, -90)[1]
        except OutOfProjectionBoundsError:
            return False


def orient_projection(base: GeographicProjection, orientation: Orientation) -> GeographicProjection:
    """Wrap ``base`` so that it has the requested orientation.

    Mirrors ``GeographicProjection.orientProjection`` from the Java implementation.
    """
    if base.upright():
        if orientation is Orientation.UPRIGHT:
            return base
        base = UprightOrientationProjectionTransform(base)

    if orientation is Orientation.SWAPPED:
        raise NotImplementedError("Swapped orientation is not supported")
    if orientation is Orientation.UPRIGHT:
        base = UprightOrientationProjectionTransform(base)

    return base


class ProjectionTransform(GeographicProjection, ABC):
    """A projection that wraps and modifies another projection."""

    def __init__(self, input_projection: GeographicProjection) -> None:
        self.input = input_projection

    def upright(self) -> bool:
        return self.input.upright()

    def bounds(self) -> List[float]:
        return self.input.bounds()

    def meters_per_unit(self) -> float:
        return self.input.meters_per_unit()


class ScaleProjectionTransform(ProjectionTransform):
    """Multiplies x and y of the projected space by their respective scale factors."""

    def __init__(self, input_projection: GeographicProjection, scale_x: float, scale_y: float) -> None:
        super().__init__(input_projection)
        if not (math.isfinite(scale_x) and math.isfinite(scale_y)):
            raise ValueError("Projection scales should be finite")
        if scale_x == 0 or scale_y == 0:
            raise ValueError("Projection scale cannot be 0!")
        self.scale_x = scale_x
        self.scale_y = scale_y

    def to_geo(self, x: float, y: float) -> List[float]:
        return self.input.to_geo(x / self.scale_x, y / self.scale_y)

    def from_geo(self, longitude: float, latitude: float) -> List[float]:
        p = self.input.from_geo(longitude, latitude)
        p[0] *= self.scale_x
        p[1] *= self.scale_y
        return p

    def upright(self) -> bool:
        return (self.scale_y < 0) ^ self.input.upright()

    def bounds(self) -> List[float]:
        b = self.input.bounds()
        return [b[0] * self.scale_x, b[1] * self.scale_y, b[2] * self.scale_x, b[3] * self.scale_y]

    def meters_per_unit(self) -> float:
        return self.input.meters_per_unit() / math.sqrt(
            (self.scale_x * self.scale_x + self.scale_y * self.scale_y) / 2
        )


class OffsetProjectionTransform(ProjectionTransform):
    """Translates the projected space: ``x' = x + dx`` and ``y' = y + dy``."""

    def __init__(self, input_projection: GeographicProjection, delta_x: float, delta_y: float) -> None:
        super().__init__(input_projection)
        if not (math.isfinite(delta_x) and math.isfinite(delta_y)):
            raise ValueError("Projection offsets have to be finite doubles")
        self.delta_x = delta_x
        self.delta_y = delta_y

    def bounds(self) -> List[float]:
        b = self.input.bounds()
        b[0] += self.delta_x
        b[1] += self.delta_y
        return b

    def to_geo(self, x: float, y: float) -> List[float]:
        return self.input.to_geo(x - self.delta_x, y - self.delta_y)

    def from_geo(self, longitude: float, latitude: float) -> List[float]:
        p = self.input.from_geo(longitude, latitude)
        p[0] += self.delta_x
        p[1] += self.delta_y
        return p


class UprightOrientationProjectionTransform(ProjectionTransform):
    """Mirrors the wrapped projection vertically: ``x' = x`` and ``y' = -y``."""

    def to_geo(self, x: float, y: float) -> List[float]:
        return self.input.to_geo(x, -y)

    def from_geo(self, longitude: float, latitude: float) -> List[float]:
        p = self.input.from_geo(longitude, latitude)
        p[1] = -p[1]
        return p

    def upright(self) -> bool:
        return not self.input.upright()

    def bounds(self) -> List[float]:
        b = self.input.bounds()
        return [b[0], -b[3], b[2], -b[1]]
