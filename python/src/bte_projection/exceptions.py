"""Exceptions raised by the projection."""


class OutOfProjectionBoundsError(ValueError):
    """Raised when a coordinate cannot be mapped by the projection.

    Equivalent of ``net.buildtheearth.OutOfProjectionBoundsException``.
    """

    def __init__(self, message: str = "Coordinate is out of projection bounds") -> None:
        super().__init__(message)
