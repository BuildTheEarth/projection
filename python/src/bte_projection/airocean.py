"""Airocean (Dymaxion) projection family.

Ports of ``Airocean``, ``ConformalEstimate`` and ``ModifiedAirocean`` from
``net.buildtheearth.airocean``.
"""

from __future__ import annotations

import math
from functools import lru_cache
from importlib import resources
from typing import List, Sequence, Tuple

from .exceptions import OutOfProjectionBoundsError
from .geographic_projection import GeographicProjection
from .math_utils import (
    ROOT3,
    cartesian_to_spherical,
    geo_to_spherical,
    mat_vec_prod,
    produce_zyz_rotation_matrix,
    spherical_to_cartesian,
    spherical_to_geo,
)
from .vector_field import InvertableVectorField

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

ARC = 2 * math.asin(math.sqrt(5 - math.sqrt(5)) / math.sqrt(10))
Z = math.sqrt(5 + 2 * math.sqrt(5)) / math.sqrt(15)
EL = math.sqrt(8) / math.sqrt(5 + math.sqrt(5))
EL6 = EL / 6
DVE = math.sqrt(3 + math.sqrt(5)) / math.sqrt(5 + math.sqrt(5))
R = -3 * EL6 / DVE

NEWTON = 5
"""Number of iterations for Newton's method."""

# Vertices of the icosahedron as (longitude, latitude) in degrees.
_VERTICES_GEO: Tuple[Tuple[float, float], ...] = (
    (10.536199, 64.700000),
    (-5.245390, 2.300882),
    (58.157706, 10.447378),
    (122.300000, 39.100000),
    (-143.478490, 50.103201),
    (-67.132330, 23.717925),
    (36.521510, -50.103200),
    (112.867673, -23.717930),
    (174.754610, -2.300882),
    (-121.842290, -10.447350),
    (-57.700000, -39.100000),
    (-169.463800, -64.700000),
)

# Vertices forming each face (indices into the vertex list).
ISO: Tuple[Tuple[int, int, int], ...] = (
    (2, 1, 6),
    (1, 0, 2),
    (0, 1, 5),
    (1, 5, 10),
    (1, 6, 10),
    (7, 2, 6),
    (2, 3, 7),
    (3, 0, 2),
    (0, 3, 4),
    (4, 0, 5),  # 9, quebec
    (5, 4, 9),
    (9, 5, 10),
    (10, 9, 11),
    (11, 6, 10),
    (6, 7, 11),
    (8, 3, 7),
    (8, 3, 4),
    (8, 4, 9),
    (9, 8, 11),
    (7, 8, 11),
    (11, 6, 7),  # child of 14
    (3, 7, 8),  # child of 15
)

_CENTER_MAP_RAW: Tuple[Tuple[int, int], ...] = (
    (-3, 7),
    (-2, 5),
    (-1, 7),
    (2, 5),
    (4, 5),
    (-4, 1),
    (-3, -1),
    (-2, 1),
    (-1, -1),
    (0, 1),
    (1, -1),
    (2, 1),
    (3, -1),
    (4, 1),
    (5, -1),  # 14, left side, right to be cut
    (-3, -5),
    (-1, -5),
    (1, -5),
    (2, -7),
    (-4, -7),
    (-5, -5),  # 20, pseudo triangle, child of 14
    (-2, -7),  # 21, pseudo triangle, child of 15
)

CENTER_MAP: Tuple[Tuple[float, float], ...] = tuple(
    (cx * 0.5 * ARC, cy * ARC * ROOT3 / 12) for cx, cy in _CENTER_MAP_RAW
)

# Whether each face needs to be flipped after projecting.
FLIP_TRIANGLE: Tuple[bool, ...] = (
    True, False, True, False, False,
    True, False, True, False, True, False, True, False, True, False,
    True, True, True, False, False,
    True, False,
)  # fmt: skip

FACE_ON_GRID: Tuple[int, ...] = (
    -1, -1, 0, 1, 2, -1, -1, 3, -1, 4, -1,
    -1, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14,
    20, 19, 15, 21, 16, -1, 17, 18, -1, -1, -1,
)  # fmt: skip


def _y_rot(spherical: Sequence[float], rot: float) -> List[float]:
    c = spherical_to_cartesian(spherical)

    x = c[0]
    c[0] = c[2] * math.sin(rot) + x * math.cos(rot)
    c[2] = c[2] * math.cos(rot) - x * math.sin(rot)

    mag = math.sqrt(c[0] * c[0] + c[1] * c[1] + c[2] * c[2])
    c[0] /= mag
    c[1] /= mag
    c[2] /= mag

    return [
        math.atan2(c[1], c[0]),
        math.atan2(math.sqrt(c[0] * c[0] + c[1] * c[1]), c[2]),
    ]


def _build_face_data():
    vertices_spherical = [geo_to_spherical(v) for v in _VERTICES_GEO]
    vertices_cartesian = [spherical_to_cartesian(v) for v in vertices_spherical]

    centroids = []
    rotation_matrices = []
    inverse_rotation_matrices = []

    for face in ISO:
        vec1 = vertices_cartesian[face[0]]
        vec2 = vertices_cartesian[face[1]]
        vec3 = vertices_cartesian[face[2]]

        # Find the centroid's projection onto the sphere
        xsum = vec1[0] + vec2[0] + vec3[0]
        ysum = vec1[1] + vec2[1] + vec3[1]
        zsum = vec1[2] + vec2[2] + vec3[2]
        mag = math.sqrt(xsum * xsum + ysum * ysum + zsum * zsum)
        centroid = (xsum / mag, ysum / mag, zsum / mag)
        centroids.append(centroid)

        centroid_lambda, centroid_phi = cartesian_to_spherical(centroid)

        vertex = vertices_spherical[face[0]]
        v = _y_rot([vertex[0] - centroid_lambda, vertex[1]], -centroid_phi)

        rotation_matrices.append(
            produce_zyz_rotation_matrix(-centroid_lambda, -centroid_phi, (math.pi / 2) - v[0])
        )
        inverse_rotation_matrices.append(
            produce_zyz_rotation_matrix(v[0] - (math.pi / 2), centroid_phi, centroid_lambda)
        )

    return tuple(centroids), tuple(rotation_matrices), tuple(inverse_rotation_matrices)


CENTROIDS, ROTATION_MATRICES, INVERSE_ROTATION_MATRICES = _build_face_data()


# ---------------------------------------------------------------------------
# Airocean
# ---------------------------------------------------------------------------


class Airocean(GeographicProjection):
    """Implementation of the Dymaxion projection, also known as Airocean or Fuller projection."""

    @staticmethod
    def find_triangle(vector: Sequence[float]) -> int:
        """Find the face whose centroid is closest to the given Cartesian vector."""
        minimum = float("inf")
        face = 0

        for i in range(20):
            c = CENTROIDS[i]
            xd = c[0] - vector[0]
            yd = c[1] - vector[1]
            zd = c[2] - vector[2]

            dissq = xd * xd + yd * yd + zd * zd
            if dissq < minimum:
                if dissq < 0.1:
                    return i
                face = i
                minimum = dissq

        return face

    @staticmethod
    def find_triangle_grid(x: float, y: float) -> int:
        """Find the face at a point on the projected plane, or ``-1`` if out of bounds."""
        # cast equilateral triangles to 45 degrees right triangles (side length of root2)
        xp = x / ARC
        yp = y / (ARC * ROOT3)

        if yp > -0.25:
            if yp < 0.25:  # middle
                row = 1
            elif yp <= 0.75:  # top
                row = 0
                yp = 0.5 - yp  # translate to middle and flip
            else:
                return -1
        elif yp >= -0.75:  # bottom
            row = 2
            yp = -yp - 0.5  # translate to middle and flip
        else:
            return -1

        yp += 0.25  # change origin to vertex 4, to allow grids to align

        # rotate coords 45 degrees so left and right sides of the triangle become the x/y axes
        xr = xp - yp
        yr = xp + yp

        if not (math.isfinite(xr) and math.isfinite(yr)):
            return -1

        # assign an order to what grid along the y=x line it is
        gx = math.floor(xr)
        gy = math.floor(yr)

        col = 2 * gx + (1 if gy != gx else 0) + 6

        # out of bounds
        if col < 0 or col >= 11:
            return -1

        return FACE_ON_GRID[row * 11 + col]

    def triangle_transform(self, vec: Sequence[float]) -> List[float]:
        s = Z / vec[2]

        xp = s * vec[0]
        yp = s * vec[1]

        a = math.atan((2 * yp / ROOT3 - EL6) / DVE)  # ARC/2 terms cancel
        b = math.atan((xp - yp / ROOT3 - EL6) / DVE)
        c = math.atan((-xp - yp / ROOT3 - EL6) / DVE)

        return [0.5 * (b - c), (2 * a - b - c) / (2 * ROOT3)]

    def inverse_triangle_transform_newton(self, xpp: float, ypp: float) -> List[float]:
        # a & b are linearly related to c, so using the tan of sum formula we know:
        # tan(c+off) = (tanc + tanoff)/(1-tanc*tanoff)
        tanaoff = math.tan(ROOT3 * ypp + xpp)  # a = c + root3*y'' + x''
        tanboff = math.tan(2 * xpp)  # b = c + 2x''

        anumer = tanaoff * tanaoff + 1
        bnumer = tanboff * tanboff + 1

        # we will be solving for tanc, starting at t=0, tan(0) = 0
        tana = tanaoff
        tanb = tanboff
        tanc = 0.0

        adenom = 1.0
        bdenom = 1.0

        for _ in range(NEWTON):
            f = tana + tanb + tanc - R  # R = tana + tanb + tanc
            fp = anumer * adenom * adenom + bnumer * bdenom * bdenom + 1  # derivative relative to tanc

            tanc -= f / fp

            adenom = 1 / (1 - tanc * tanaoff)
            bdenom = 1 / (1 - tanc * tanboff)

            tana = (tanc + tanaoff) * adenom
            tanb = (tanc + tanboff) * bdenom

        # simple reversal algebra based on tan values
        yp = ROOT3 * (DVE * tana + EL6) / 2
        xp = DVE * tanb + yp / ROOT3 + EL6

        # x = z*xp/Z, y = z*yp/Z, x^2 + y^2 + z^2 = 1
        xpo_z = xp / Z
        ypo_z = yp / Z

        z = 1 / math.sqrt(1 + xpo_z * xpo_z + ypo_z * ypo_z)

        return [z * xpo_z, z * ypo_z, z]

    def inverse_triangle_transform(self, x: float, y: float) -> List[float]:
        return self.inverse_triangle_transform_newton(x, y)

    def from_geo(self, longitude: float, latitude: float) -> List[float]:
        vector = spherical_to_cartesian(geo_to_spherical((longitude, latitude)))

        face = self.find_triangle(vector)

        # apply rotation matrix (move triangle onto template triangle)
        pvec = mat_vec_prod(ROTATION_MATRICES[face], vector)
        projected = self.triangle_transform(pvec)

        # flip triangle to correct orientation
        if FLIP_TRIANGLE[face]:
            projected[0] = -projected[0]
            projected[1] = -projected[1]

        vx = projected[0]
        # deal with special snowflakes (child faces 20, 21)
        if ((face == 15 and vx > projected[1] * ROOT3) or face == 14) and vx > 0:
            projected[0] = 0.5 * vx - 0.5 * ROOT3 * projected[1]
            projected[1] = 0.5 * ROOT3 * vx + 0.5 * projected[1]
            face += 6  # shift 14->20 & 15->21

        projected[0] += CENTER_MAP[face][0]
        projected[1] += CENTER_MAP[face][1]

        return projected

    def to_geo(self, x: float, y: float) -> List[float]:
        face = self.find_triangle_grid(x, y)

        if face == -1:
            raise OutOfProjectionBoundsError()

        x -= CENTER_MAP[face][0]
        y -= CENTER_MAP[face][1]

        # deal with bounds of special snowflakes
        if face == 14:
            if x > 0:
                raise OutOfProjectionBoundsError()
        elif face == 20:
            if -y * ROOT3 > x:
                raise OutOfProjectionBoundsError()
        elif face == 15:
            if x > 0 and x > y * ROOT3:
                raise OutOfProjectionBoundsError()
        elif face == 21:
            if x < 0 or -y * ROOT3 > x:
                raise OutOfProjectionBoundsError()

        # flip triangle to upright orientation (if not already)
        if FLIP_TRIANGLE[face]:
            x = -x
            y = -y

        # invert triangle transform
        vec = self.inverse_triangle_transform(x, y)

        # apply inverse rotation matrix (move triangle from template triangle to correct position on globe)
        vecp = mat_vec_prod(INVERSE_ROTATION_MATRICES[face], vec)

        # convert back to geo coordinates
        return spherical_to_geo(cartesian_to_spherical(vecp))

    def bounds(self) -> List[float]:
        return [-3 * ARC, -0.75 * ARC * ROOT3, 2.5 * ARC, 0.75 * ARC * ROOT3]

    def upright(self) -> bool:
        return False

    def meters_per_unit(self) -> float:
        return math.sqrt(510100000000000.0 / (20 * ROOT3 * ARC * ARC / 4))


# ---------------------------------------------------------------------------
# ConformalEstimate
# ---------------------------------------------------------------------------

VECTOR_SCALE_FACTOR = 1 / 1.1473979730192934
_CONFORMAL_SIDE_LENGTH = 256


@lru_cache(maxsize=1)
def _load_conformal_field() -> InvertableVectorField:
    """Load the bundled ``conformal.txt`` into an :class:`InvertableVectorField`."""
    size = _CONFORMAL_SIDE_LENGTH + 1
    xs: List[List[float]] = [[0.0] * (size - u) for u in range(size)]
    ys: List[List[float]] = [[0.0] * (size - u) for u in range(size)]

    text = resources.files(__package__).joinpath("conformal.txt").read_text(encoding="utf-8")
    lines = iter(text.splitlines())

    for v in range(size):
        for u in range(size - v):
            line = next(lines).strip().rstrip(",").strip("[] ")
            sx, sy = line.split(",")
            xs[u][v] = float(sx) * VECTOR_SCALE_FACTOR
            ys[u][v] = float(sy) * VECTOR_SCALE_FACTOR

    return InvertableVectorField(xs, ys)


class ConformalEstimate(Airocean):
    """Dymaxion-like conformal projection (slightly modified Dymaxion)."""

    def __init__(self) -> None:
        self.inverse = _load_conformal_field()

    def triangle_transform(self, vec: Sequence[float]) -> List[float]:
        x, y = super().triangle_transform(vec)

        cx = x / ARC + 0.5
        cy = y / ARC + ROOT3 / 6

        c = self.inverse.apply_newtons_method(x, y, cx, cy, 5)

        return [(c[0] - 0.5) * ARC, (c[1] - ROOT3 / 6) * ARC]

    def inverse_triangle_transform(self, x: float, y: float) -> List[float]:
        x /= ARC
        y /= ARC

        x += 0.5
        y += ROOT3 / 6

        c = self.inverse.get_interpolated_vector(x, y)
        return super().inverse_triangle_transform(c[0], c[1])

    def meters_per_unit(self) -> float:
        return (40075017 / (2 * math.pi)) / VECTOR_SCALE_FACTOR


# ---------------------------------------------------------------------------
# ModifiedAirocean (BTE)
# ---------------------------------------------------------------------------

THETA = math.radians(-150)
SIN_THETA = math.sin(THETA)
COS_THETA = math.cos(THETA)
BERING_X = -0.3420420960118339
BERING_Y = -0.322211064085279
ARCTIC_Y = -0.2
ARCTIC_M = (ARCTIC_Y - ROOT3 * ARC / 4) / (BERING_X - -0.5 * ARC)
ARCTIC_B = ARCTIC_Y - ARCTIC_M * BERING_X
ALEUTIAN_Y = -0.5000446805492526
ALEUTIAN_XL = -0.5149231279757507
ALEUTIAN_XR = -0.45
ALEUTIAN_M = (BERING_Y - ALEUTIAN_Y) / (BERING_X - ALEUTIAN_XR)
ALEUTIAN_B = BERING_Y - ALEUTIAN_M * BERING_X


class ModifiedAirocean(ConformalEstimate):
    """The BuildTheEarth modified Dymaxion projection."""

    def from_geo(self, longitude: float, latitude: float) -> List[float]:
        x, y = super().from_geo(longitude, latitude)

        easia = self.is_eurasian_part(x, y)

        y -= 0.75 * ARC * ROOT3

        if easia:
            x += ARC

            t = x
            x = COS_THETA * x - SIN_THETA * y
            y = SIN_THETA * t + COS_THETA * y
        else:
            x -= ARC

        return [y, -x]

    def to_geo(self, x: float, y: float) -> List[float]:
        if y < 0:
            easia = x > 0
        elif y > ARC / 2:
            easia = x > -ROOT3 * ARC / 2
        else:
            easia = y * -ROOT3 < x

        x, y = -y, x

        if easia:
            t = x
            x = COS_THETA * x + SIN_THETA * y
            y = COS_THETA * y - SIN_THETA * t
            x -= ARC
        else:
            x += ARC

        y += 0.75 * ARC * ROOT3

        # check to make sure still in right part
        if easia != self.is_eurasian_part(x, y):
            raise OutOfProjectionBoundsError()

        return super().to_geo(x, y)

    @staticmethod
    def is_eurasian_part(x: float, y: float) -> bool:
        # catch vast majority of cases in not near boundary
        if x > 0:
            return False
        if x < -0.5 * ARC:
            return True

        if y > ROOT3 * ARC / 4:  # above arctic ocean
            return x < 0

        if y < ALEUTIAN_Y:  # below bering sea
            return y < (ALEUTIAN_Y + ALEUTIAN_XL) - x

        if y > BERING_Y:  # boundary across arctic ocean
            if y < ARCTIC_Y:
                return x < BERING_X  # in strait
            return y < ARCTIC_M * x + ARCTIC_B  # above strait

        return y > ALEUTIAN_M * x + ALEUTIAN_B

    def bounds(self) -> List[float]:
        return [-1.5 * ARC * ROOT3, -1.5 * ARC, 3 * ARC, ROOT3 * ARC]
