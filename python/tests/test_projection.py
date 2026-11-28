"""Validates the Python implementation against util/coord-pairs/out/coord-pairs.json."""

from __future__ import annotations

import json
import math
from pathlib import Path

import pytest

from bte_projection import (
    GeographicalCoordinate,
    MinecraftCoordinate,
    OutOfProjectionBoundsError,
    to_geo,
    to_geo_batch,
    to_minecraft,
    to_minecraft_batch,
)

EPSILON = 1e-3
PAIRS_FILE = Path(__file__).resolve().parents[2] / "util" / "coord-pairs" / "out" / "coord-pairs.json"


@pytest.fixture(scope="module")
def pairs():
    if not PAIRS_FILE.exists():
        pytest.fail(f"Could not find coord-pairs JSON file at {PAIRS_FILE}")
    data = json.loads(PAIRS_FILE.read_text(encoding="utf-8"))
    assert data["count"] == len(data["pairs"])
    return data["pairs"]


def _lon_distance(a: float, b: float) -> float:
    d = abs(a - b)
    return min(d, 360 - d)


def test_to_minecraft_matches_reference(pairs):
    for i, p in enumerate(pairs):
        mc = to_minecraft(GeographicalCoordinate(p["lat"], p["lon"]))
        assert abs(mc.x - p["x"]) <= EPSILON, f"x mismatch at index {i}"
        assert abs(mc.z - p["z"]) <= EPSILON, f"z mismatch at index {i}"


def test_to_geo_matches_reference(pairs):
    for i, p in enumerate(pairs):
        geo = to_geo(MinecraftCoordinate(p["x"], p["z"]))
        assert abs(geo.latitude - p["lat"]) <= EPSILON, f"lat mismatch at index {i}"
        assert _lon_distance(geo.longitude, p["lon"]) <= EPSILON, f"lon mismatch at index {i}"


def test_batch_matches_single(pairs):
    sample = pairs[:1000]
    geos = [GeographicalCoordinate(p["lat"], p["lon"]) for p in sample]
    mcs = to_minecraft_batch(geos)
    assert mcs == [to_minecraft(g) for g in geos]
    assert to_geo_batch(mcs) == [to_geo(m) for m in mcs]


def test_accepts_plain_tuples(pairs):
    p = pairs[0]
    assert to_minecraft((p["lat"], p["lon"])) == to_minecraft(GeographicalCoordinate(p["lat"], p["lon"]))
    assert to_geo((p["x"], p["z"])) == to_geo(MinecraftCoordinate(p["x"], p["z"]))


def test_out_of_bounds_raises():
    with pytest.raises(OutOfProjectionBoundsError):
        to_geo(MinecraftCoordinate(1e9, 1e9))


@pytest.mark.parametrize("a,b", [(math.nan, 0), (0, math.nan), (math.inf, 0), (0, -math.inf)])
def test_non_finite_inputs_raise(a, b):
    with pytest.raises(OutOfProjectionBoundsError):
        to_minecraft(GeographicalCoordinate(a, b))
    with pytest.raises(OutOfProjectionBoundsError):
        to_geo(MinecraftCoordinate(a, b))
