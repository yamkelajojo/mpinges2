"""Tests for the pep_distance C shared library (with pure-Python fallback)."""

from __future__ import annotations

from math import radians, sin, cos, asin, sqrt

import pytest

from app.services import pep_distance
from app.data.pep_stores import PEP_STORES


def _haversine_km_py(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    lat1, lng1, lat2, lng2 = map(radians, (lat1, lng1, lat2, lng2))
    dlat = lat2 - lat1
    dlng = lng2 - lng1
    a = sin(dlat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(dlng / 2) ** 2
    c = 2 * asin(sqrt(a))
    return c * 6371.0


def test_haversine_mthwalume_to_port_shepstone():
    """Mthwalume HQ to Port Shepstone is roughly 41.7 km."""
    dist = pep_distance.haversine_km(-30.4167, 30.6667, -30.7415, 30.4491)
    assert dist == pytest.approx(41.69, abs=0.5)
    assert dist == pytest.approx(_haversine_km_py(-30.4167, 30.6667, -30.7415, 30.4491), abs=1e-6)


def test_haversine_same_point_is_zero():
    assert pep_distance.haversine_km(-30.4167, 30.6667, -30.4167, 30.6667) == pytest.approx(0.0, abs=1e-9)


def test_find_nearest_store_index_returns_self():
    # Customer at Mthwalume HQ: nearest store is PEP_STORES[0] (Mthwalume).
    idx = pep_distance.find_nearest_store_index(-30.4167, 30.6667, PEP_STORES)
    assert idx == 0


def test_find_nearest_store_index_port_shepstone():
    # Customer near Port Shepstone: nearest is the Port Shepstone CBD store.
    port_shepstone_idx = next(
        i for i, s in enumerate(PEP_STORES) if s["city"] == "Port Shepstone" and "CBD" in (s.get("line2") or "")
    )
    idx = pep_distance.find_nearest_store_index(-30.7415, 30.4491, PEP_STORES)
    assert idx == port_shepstone_idx


def test_find_nearest_store_index_empty():
    assert pep_distance.find_nearest_store_index(0.0, 0.0, []) == -1


def test_batch_distances_shape():
    customers = [
        {"lat": -30.4167, "lng": 30.6667},
        {"lat": -33.9039, "lng": 18.4183},
    ]
    stores = PEP_STORES[:3]
    matrix = pep_distance.batch_distances(customers, stores)
    assert len(matrix) == 2
    assert all(len(row) == 3 for row in matrix)
    # Distance from a store to itself should be ~0 (Mthwalume customer vs store 0).
    assert matrix[0][0] == pytest.approx(0.0, abs=1e-6)


def test_batch_distances_matches_python_reference():
    customers = [
        {"lat": -30.4167, "lng": 30.6667},
        {"lat": -26.1512, "lng": 28.0413},
    ]
    stores = PEP_STORES[:4]
    matrix = pep_distance.batch_distances(customers, stores)
    for i, c in enumerate(customers):
        for j, s in enumerate(stores):
            assert matrix[i][j] == pytest.approx(
                _haversine_km_py(c["lat"], c["lng"], s["lat"], s["lng"]), abs=1e-6
            )


def test_batch_distances_empty():
    assert pep_distance.batch_distances([], PEP_STORES) == []
    assert pep_distance.batch_distances([{"lat": 0.0, "lng": 0.0}], []) == []


def test_fallback_when_lib_missing(monkeypatch):
    monkeypatch.setattr(pep_distance, "_LIB", None)
    # All functions must still work via the pure-Python fallback.
    assert pep_distance.haversine_km(-30.4167, 30.6667, -30.7415, 30.4491) == pytest.approx(41.69, abs=0.5)
    assert pep_distance.find_nearest_store_index(-30.4167, 30.6667, PEP_STORES) == 0
    matrix = pep_distance.batch_distances(
        [{"lat": -30.4167, "lng": 30.6667}], PEP_STORES[:2]
    )
    assert len(matrix) == 1 and len(matrix[0]) == 2
