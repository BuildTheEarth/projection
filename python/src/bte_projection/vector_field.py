"""Port of ``net.buildtheearth.InvertableVectorField``."""

from __future__ import annotations

from typing import List, Tuple

from .math_utils import ROOT3


class InvertableVectorField:
    """A vector field over a triangular grid that can be inverted with Newton's method."""

    __slots__ = ("vector_x", "vector_y", "side_length")

    def __init__(self, vx: List[List[float]], vy: List[List[float]]) -> None:
        self.side_length = len(vx) - 1
        self.vector_x = vx
        self.vector_y = vy

    def get_interpolated_vector(
        self, x: float, y: float
    ) -> Tuple[float, float, float, float, float, float]:
        """Return ``(fx, fy, dfx/dx, dfx/dy, dfy/dx, dfy/dy)`` at ``(x, y)``."""
        side = self.side_length
        vx = self.vector_x
        vy = self.vector_y

        # scale up triangle to be triangleSize across
        x *= side
        y *= side

        # convert to triangle units
        v = 2 * y / ROOT3
        u = x - v * 0.5

        # int() truncates toward zero, matching Java's (int) cast
        u1 = int(u)
        v1 = int(v)

        if u1 < 0:
            u1 = 0
        elif u1 >= side:
            u1 = side - 1

        if v1 < 0:
            v1 = 0
        elif v1 >= side - u1:
            v1 = side - u1 - 1

        flip = 1.0

        if y < -ROOT3 * (x - u1 - v1 - 1) or v1 == side - u1 - 1:
            valx1 = vx[u1][v1]
            valy1 = vy[u1][v1]
            valx2 = vx[u1][v1 + 1]
            valy2 = vy[u1][v1 + 1]
            valx3 = vx[u1 + 1][v1]
            valy3 = vy[u1 + 1][v1]

            y3 = 0.5 * ROOT3 * v1
            x3 = (u1 + 1) + 0.5 * v1
        else:
            valx1 = vx[u1][v1 + 1]
            valy1 = vy[u1][v1 + 1]
            valx2 = vx[u1 + 1][v1]
            valy2 = vy[u1 + 1][v1]
            valx3 = vx[u1 + 1][v1 + 1]
            valy3 = vy[u1 + 1][v1 + 1]

            flip = -1.0
            y = -y

            y3 = -(0.5 * ROOT3 * (v1 + 1))
            x3 = (u1 + 1) + 0.5 * (v1 + 1)

        w1 = -(y - y3) / ROOT3 - (x - x3)
        w2 = 2 * (y - y3) / ROOT3
        w3 = 1 - w1 - w2

        return (
            valx1 * w1 + valx2 * w2 + valx3 * w3,
            valy1 * w1 + valy2 * w2 + valy3 * w3,
            (valx3 - valx1) * side,
            side * flip * (2 * valx2 - valx1 - valx3) / ROOT3,
            (valy3 - valy1) * side,
            side * flip * (2 * valy2 - valy1 - valy3) / ROOT3,
        )

    def apply_newtons_method(
        self, expectedf: float, expectedg: float, xest: float, yest: float, iterations: int
    ) -> List[float]:
        """Find ``(x, y)`` such that the field evaluates to ``(expectedf, expectedg)``."""
        for _ in range(iterations):
            f, g, dfdx, dfdy, dgdx, dgdy = self.get_interpolated_vector(xest, yest)
            f -= expectedf
            g -= expectedg

            determinant = 1 / (dfdx * dgdy - dfdy * dgdx)

            xest -= determinant * (dgdy * f - dfdy * g)
            yest -= determinant * (-dgdx * f + dfdx * g)

        return [xest, yest]
