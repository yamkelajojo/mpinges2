"""ctypes bindings for the C pep_distance library.

Haversine (great-circle) distance calculations for the PEP PAXI store
locator, compiled from csrc/pep_distance. Falls back to a pure-Python
haversine if the shared library is unavailable.
"""

from __future__ import annotations

import ctypes
from pathlib import Path
from math import radians, sin, cos, asin, sqrt

_LIB_PATHS = [
    Path(__file__).resolve().parent.parent.parent
    / "csrc" / "pep_distance" / "libpep_distance.so",
]

_LIB: ctypes.CDLL | None = None


def _load_lib() -> ctypes.CDLL | None:
    global _LIB
    if _LIB is not None:
        return _LIB
    for path in _LIB_PATHS:
        if path.exists():
            try:
                lib = ctypes.CDLL(str(path))
                lib.pdc_haversine_km.argtypes = [
                    ctypes.c_double, ctypes.c_double,
                    ctypes.c_double, ctypes.c_double,
                ]
                lib.pdc_haversine_km.restype = ctypes.c_double
                lib.pdc_find_nearest_store_index.argtypes = [
                    ctypes.c_double, ctypes.c_double,
                    ctypes.POINTER(ctypes.c_double),
                    ctypes.POINTER(ctypes.c_double), ctypes.c_int,
                ]
                lib.pdc_find_nearest_store_index.restype = ctypes.c_int
                lib.pdc_batch_distances_km.argtypes = [
                    ctypes.POINTER(ctypes.c_double),
                    ctypes.POINTER(ctypes.c_double),
                    ctypes.POINTER(ctypes.c_double),
                    ctypes.POINTER(ctypes.c_double),
                    ctypes.c_int, ctypes.c_int,
                    ctypes.POINTER(ctypes.c_double),
                ]
                lib.pdc_batch_distances_km.restype = None
                _LIB = lib
                return lib
            except OSError:
                continue
    return None


def _haversine_km_py(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Pure-Python haversine fallback (kilometres)."""
    lat1, lng1, lat2, lng2 = map(radians, (lat1, lng1, lat2, lng2))
    dlat = lat2 - lat1
    dlng = lng2 - lng1
    a = sin(dlat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(dlng / 2) ** 2
    c = 2 * asin(sqrt(a))
    return c * 6371.0


def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Great-circle distance between two points in kilometres."""
    lib = _load_lib()
    if lib is not None:
        return float(lib.pdc_haversine_km(
            ctypes.c_double(lat1), ctypes.c_double(lng1),
            ctypes.c_double(lat2), ctypes.c_double(lng2),
        ))
    return _haversine_km_py(lat1, lng1, lat2, lng2)


def find_nearest_store_index(
    lat: float, lng: float, stores: list[dict]
) -> int:
    """Index of the store nearest to (lat, lng); -1 if no stores."""
    if not stores:
        return -1

    lats = (ctypes.c_double * len(stores))(*[float(s["lat"]) for s in stores])
    lngs = (ctypes.c_double * len(stores))(*[float(s["lng"]) for s in stores])

    lib = _load_lib()
    if lib is not None:
        return int(lib.pdc_find_nearest_store_index(
            ctypes.c_double(lat), ctypes.c_double(lng),
            lats, lngs, ctypes.c_int(len(stores)),
        ))

    best = -1
    best_dist = float("inf")
    for i, store in enumerate(stores):
        dist = _haversine_km_py(lat, lng, float(store["lat"]), float(store["lng"]))
        if dist < best_dist:
            best_dist = dist
            best = i
    return best


def batch_distances(
    customers: list[dict], stores: list[dict]
) -> list[list[float]]:
    """Distance matrix: out[i][j] = km from customer i to store j."""
    n_customers = len(customers)
    n_stores = len(stores)
    if n_customers == 0 or n_stores == 0:
        return []

    clats = (ctypes.c_double * n_customers)(*[float(c["lat"]) for c in customers])
    clngs = (ctypes.c_double * n_customers)(*[float(c["lng"]) for c in customers])
    slats = (ctypes.c_double * n_stores)(*[float(s["lat"]) for s in stores])
    slngs = (ctypes.c_double * n_stores)(*[float(s["lng"]) for s in stores])
    out = (ctypes.c_double * (n_customers * n_stores))()

    lib = _load_lib()
    if lib is not None:
        lib.pdc_batch_distances_km(clats, clngs, slats, slngs,
                                   ctypes.c_int(n_customers),
                                   ctypes.c_int(n_stores), out)
        return [list(out[i * n_stores:(i + 1) * n_stores])
                for i in range(n_customers)]

    return [[_haversine_km_py(float(c["lat"]), float(c["lng"]),
                              float(s["lat"]), float(s["lng"]))
             for s in stores] for c in customers]
