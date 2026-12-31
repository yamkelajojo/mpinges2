"""Pure-Python fallbacks for the optional native libraries.

The compiled shared objects under ``csrc/`` are gitignored build artefacts
(see ``tools/build_native.sh``). A checkout that has never been built must
therefore behave identically, just without the C fast path. These tests force
the fallback branch by pointing the loader at paths that do not exist and
clearing the module-level cache.
"""

from __future__ import annotations

import pytest

from app.services import payment_checksum, pep_distance


@pytest.fixture
def no_native_libs(monkeypatch):
    """Force both bindings onto their pure-Python implementation."""
    for module in (payment_checksum, pep_distance):
        monkeypatch.setattr(module, "_LIB_PATHS", [])
        monkeypatch.setattr(module, "_LIB", None)
    yield
    for module in (payment_checksum, pep_distance):
        module._LIB = None


def test_luhn_falls_back_to_pure_python(no_native_libs):
    assert payment_checksum._load_lib() is None
    assert payment_checksum.luhn_validate("4242 4242 4242 4242") is True
    assert payment_checksum.luhn_validate("1234 5678 9012 3456") is False


def test_iso8583_falls_back_to_pure_python(no_native_libs):
    assert payment_checksum.iso8583_validate_ref("OZOW-MP-2604-ABC123", 4, 32) is True
    assert payment_checksum.iso8583_validate_ref("bad ref!!", 4, 32) is False
    assert payment_checksum.iso8583_validate_ref("AB", 4, 32) is False


def test_haversine_matches_the_c_implementation(no_native_libs):
    # Mthwalume -> Johannesburg, ~ 534 km great-circle.
    distance = pep_distance.haversine_km(-30.4167, 30.6667, -26.2041, 28.0473)
    assert 520.0 < distance < 550.0


def test_find_nearest_store_falls_back_to_pure_python(no_native_libs):
    stores = [
        {"lat": -26.2041, "lng": 28.0473},  # Johannesburg
        {"lat": -33.9249, "lng": 18.4241},  # Cape Town
    ]
    assert pep_distance.find_nearest_store_index(-26.1, 28.0, stores) == 0
    assert pep_distance.find_nearest_store_index(-33.9, 18.4, stores) == 1
    assert pep_distance.find_nearest_store_index(0.0, 0.0, []) == -1


def test_batch_distances_falls_back_to_pure_python(no_native_libs):
    customers = [{"lat": -26.2041, "lng": 28.0473}]
    stores = [
        {"lat": -26.2041, "lng": 28.0473},
        {"lat": -33.9249, "lng": 18.4241},
    ]
    matrix = pep_distance.batch_distances(customers, stores)
    assert len(matrix) == 1
    assert len(matrix[0]) == 2
    assert matrix[0][0] == pytest.approx(0.0, abs=1e-6)
    assert matrix[0][1] > 1000.0
