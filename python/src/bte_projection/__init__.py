"""Python implementation of the BuildTheEarth projection.

Example::

    from bte_projection import to_geo, to_minecraft, GeographicalCoordinate

    mc = to_minecraft(GeographicalCoordinate(latitude=48.137, longitude=11.575))
    geo = to_geo(mc)
"""

from .exceptions import OutOfProjectionBoundsError
from .models import GeographicalCoordinate, MinecraftCoordinate
from .projection import (
    PROJECTION,
    to_geo,
    to_geo_batch,
    to_minecraft,
    to_minecraft_batch,
)

__all__ = [
    "GeographicalCoordinate",
    "MinecraftCoordinate",
    "OutOfProjectionBoundsError",
    "PROJECTION",
    "to_geo",
    "to_geo_batch",
    "to_minecraft",
    "to_minecraft_batch",
]

__version__ = "1.0.0"
