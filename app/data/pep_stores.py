"""Mock PEP PAXI store locations across South Africa.

Each store has an id, name, address, city, province, postal code, phone,
latitude, longitude, and trading hours. Used for the store locator so
customers can choose a PEP PAXI point as their delivery destination.
"""

from fastapi import HTTPException

PEP_STORES: list[dict] = [
    {
        "id": "pep-kzn-mthwalume",
        "name": "PEP PAXI — Mthwalume",
        "line1": "Main Road",
        "line2": "Mthwalume Shopping Centre",
        "city": "Mthwalume",
        "province": "KwaZulu-Natal",
        "postal": "4185",
        "country": "South Africa",
        "phone": "+27 39 975 1000",
        "lat": -30.4167,
        "lng": 30.6667,
        "hours": "Mon–Sat 08:00–18:00 · Sun 09:00–14:00",
    },
    {
        "id": "pep-jhb-rosebank",
        "name": "PEP PAXI — Rosebank",
        "line1": "14 Tyrwhitt Avenue",
        "line2": "Rosebank Mall, Shop 124",
        "city": "Johannesburg",
        "province": "Gauteng",
        "postal": "2196",
        "country": "South Africa",
        "phone": "+27 11 447 0192",
        "lat": -26.1512,
        "lng": 28.0413,
        "hours": "Mon–Sat 08:00–18:00 · Sun 09:00–14:00",
    },
    {
        "id": "pep-jhb-sandton",
        "name": "PEP PAXI — Sandton City",
        "line1": "5th Street & Rivonia Road",
        "line2": "Sandton City Shopping Centre",
        "city": "Johannesburg",
        "province": "Gauteng",
        "postal": "2196",
        "country": "South Africa",
        "phone": "+27 11 217 6000",
        "lat": -26.1628,
        "lng": 28.0565,
        "hours": "Mon–Sat 09:00–19:00 · Sun 09:00–17:00",
    },
    {
        "id": "pep-ptc-menlyn",
        "name": "PEP PAXI — Menlyn Maine",
        "line1": "Atterbury Road",
        "line2": "Menlyn Maine Centre",
        "city": "Pretoria",
        "province": "Gauteng",
        "postal": "0181",
        "country": "South Africa",
        "phone": "+27 12 348 1111",
        "lat": -25.7697,
        "lng": 28.2586,
        "hours": "Mon–Sat 09:00–18:00 · Sun 09:00–15:00",
    },
    {
        "id": "pep-dbn-umhlanga",
        "name": "PEP PAXI — Umhlanga",
        "line1": "140 Lagoon Drive",
        "line2": "Umhlanga Ridge Town Centre",
        "city": "Durban",
        "province": "KwaZulu-Natal",
        "postal": "4319",
        "country": "South Africa",
        "phone": "+27 31 561 7000",
        "lat": -29.7338,
        "lng": 31.0552,
        "hours": "Mon–Sat 09:00–18:00 · Sun 09:00–14:00",
    },
    {
        "id": "pep-dbn-gateway",
        "name": "PEP PAXI — Gateway Theatre",
        "line1": "Gateway Boulevard",
        "line2": "Gateway Theatre of Shopping",
        "city": "Durban",
        "province": "KwaZulu-Natal",
        "postal": "4320",
        "country": "South Africa",
        "phone": "+27 31 510 8000",
        "lat": -29.7183,
        "lng": 31.0127,
        "hours": "Mon–Sat 09:00–19:00 · Sun 09:00–17:00",
    },
    {
        "id": "pep-cpt-waterfront",
        "name": "PEP PAXI — V&A Waterfront",
        "line1": "Dock Road",
        "line2": "Victoria & Alfred Waterfront",
        "city": "Cape Town",
        "province": "Western Cape",
        "postal": "8002",
        "country": "South Africa",
        "phone": "+27 21 408 4111",
        "lat": -33.9039,
        "lng": 18.4183,
        "hours": "Mon–Sun 09:00–19:00",
    },
    {
        "id": "pep-cpt-tygerberg",
        "name": "PEP PAXI — Tyger Valley",
        "line1": "Willie van Schoor Avenue",
        "line2": "Tyger Valley Shopping Centre",
        "city": "Cape Town",
        "province": "Western Cape",
        "postal": "7535",
        "country": "South Africa",
        "phone": "+27 21 914 1000",
        "lat": -33.8759,
        "lng": 18.5983,
        "hours": "Mon–Sat 09:00–18:00 · Sun 09:00–15:00",
    },
    {
        "id": "pep-el-beaconbay",
        "name": "PEP PAXI — Beacon Bay",
        "line1": "Bonza Bay Road",
        "line2": "Beacon Bay Shopping Centre",
        "city": "East London",
        "province": "Eastern Cape",
        "postal": "5201",
        "country": "South Africa",
        "phone": "+27 43 721 1000",
        "lat": -32.9911,
        "lng": 27.8781,
        "hours": "Mon–Sat 09:00–18:00 · Sun 09:00–14:00",
    },
    {
        "id": "pep-pel-baywest",
        "name": "PEP PAXI — Baywest Mall",
        "line1": "Hayters Road",
        "line2": "Baywest Mall",
        "city": "Port Elizabeth",
        "province": "Eastern Cape",
        "postal": "6025",
        "country": "South Africa",
        "phone": "+27 41 391 7000",
        "lat": -33.9390,
        "lng": 25.5056,
        "hours": "Mon–Sat 09:00–18:00 · Sun 09:00–15:00",
    },
    {
        "id": "pep-bfn-lochlogan",
        "name": "PEP PAXI — Loch Logan",
        "line1": "Markgraaf Street",
        "line2": "Loch Logan Waterfront",
        "city": "Bloemfontein",
        "province": "Free State",
        "postal": "9301",
        "country": "South Africa",
        "phone": "+27 51 448 1000",
        "lat": -29.1062,
        "lng": 26.2184,
        "hours": "Mon–Sat 09:00–18:00 · Sun 09:00–14:00",
    },
    {
        "id": "pep-kzn-dundee",
        "name": "PEP PAXI — Dundee",
        "line1": "Shop 1A",
        "line2": "Cnr Victoria & Wilson Street",
        "city": "Dundee",
        "province": "KwaZulu-Natal",
        "postal": "3000",
        "country": "South Africa",
        "phone": "+27 34 212 1000",
        "lat": -28.1651,
        "lng": 30.2338,
        "hours": "Mon–Sat 08:00–17:00 · Sun 09:00–13:00",
    },
    {
        "id": "pep-kzn-greytown",
        "name": "PEP PAXI — Greytown",
        "line1": "Shop 11",
        "line2": "Beekie Centre, Cnr Bell & Sergeant Street",
        "city": "Greytown",
        "province": "KwaZulu-Natal",
        "postal": "3250",
        "country": "South Africa",
        "phone": "+27 33 413 1000",
        "lat": -29.0783,
        "lng": 30.6153,
        "hours": "Mon–Sat 08:00–17:00 · Sun 09:00–13:00",
    },
    {
        "id": "pep-kzn-howick",
        "name": "PEP PAXI — Howick",
        "line1": "PEP Mpophomeni Shopping Centre",
        "line2": "R617, Mpophomeni B",
        "city": "Howick",
        "province": "KwaZulu-Natal",
        "postal": "3290",
        "country": "South Africa",
        "phone": "+27 33 330 1000",
        "lat": -29.4855,
        "lng": 30.2328,
        "hours": "Mon–Sat 08:00–17:00 · Sun 09:00–13:00",
    },
    {
        "id": "pep-kzn-kokstad",
        "name": "PEP PAXI — Kokstad",
        "line1": "Shop 1 Spargs Building",
        "line2": "40 Main Street",
        "city": "Kokstad",
        "province": "KwaZulu-Natal",
        "postal": "4700",
        "country": "South Africa",
        "phone": "+27 39 727 1000",
        "lat": -30.5472,
        "lng": 29.4188,
        "hours": "Mon–Sat 08:00–17:00 · Sun 09:00–13:00",
    },
    {
        "id": "pep-kzn-tugela",
        "name": "PEP PAXI — Tugela Ferry",
        "line1": "PEP Tugela Ferry Mall",
        "line2": "R33",
        "city": "Tugela Ferry",
        "province": "KwaZulu-Natal",
        "postal": "3010",
        "country": "South Africa",
        "phone": "+27 33 493 1000",
        "lat": -28.7928,
        "lng": 30.5089,
        "hours": "Mon–Sat 08:00–17:00 · Sun 09:00–13:00",
    },
    {
        "id": "pep-kzn-umlazi-1",
        "name": "PEP PAXI — Umlazi Philani Mall",
        "line1": "Shop 8",
        "line2": "Philani Mall, 179 Echwebeni Avenue",
        "city": "Umlazi",
        "province": "KwaZulu-Natal",
        "postal": "4031",
        "country": "South Africa",
        "phone": "+27 31 907 1000",
        "lat": -29.9594,
        "lng": 30.8973,
        "hours": "Mon–Sat 08:00–18:00 · Sun 09:00–14:00",
    },
    {
        "id": "pep-kzn-umlazi-2",
        "name": "PEP PAXI — Umlazi Mega City",
        "line1": "Shop M07A",
        "line2": "Umlazi Mega City, 50 Mangosuthu Highway",
        "city": "Umlazi",
        "province": "KwaZulu-Natal",
        "postal": "4031",
        "country": "South Africa",
        "phone": "+27 31 907 1001",
        "lat": -29.9638,
        "lng": 30.8921,
        "hours": "Mon–Sat 09:00–18:00 · Sun 09:00–14:00",
    },
    {
        "id": "pep-kzn-port-shepstone-1",
        "name": "PEP PAXI — Port Shepstone",
        "line1": "Main Street",
        "line2": "Port Shepstone CBD",
        "city": "Port Shepstone",
        "province": "KwaZulu-Natal",
        "postal": "4240",
        "country": "South Africa",
        "phone": "+27 39 688 1000",
        "lat": -30.7415,
        "lng": 30.4491,
        "hours": "Mon–Sat 08:00–18:00 · Sun 09:00–14:00",
    },
    {
        "id": "pep-kzn-port-shepstone-2",
        "name": "PEP PAXI — Shelly Beach",
        "line1": "Izotsha Road",
        "line2": "Shelly Centre, Shelly Beach",
        "city": "Port Shepstone",
        "province": "KwaZulu-Natal",
        "postal": "4265",
        "country": "South Africa",
        "phone": "+27 39 315 1000",
        "lat": -30.7239,
        "lng": 30.3629,
        "hours": "Mon–Sat 08:00–18:00 · Sun 09:00–14:00",
    },
    {
        "id": "pep-kzn-margate",
        "name": "PEP PAXI — Margate",
        "line1": "Marine Drive",
        "line2": "Margate CBD",
        "city": "Margate",
        "province": "KwaZulu-Natal",
        "postal": "4275",
        "country": "South Africa",
        "phone": "+27 39 317 1000",
        "lat": -30.8641,
        "lng": 30.3606,
        "hours": "Mon–Sat 08:00–18:00 · Sun 09:00–14:00",
    },
    {
        "id": "pep-kzn-uzimkulu",
        "name": "PEP PAXI — Uvongo",
        "line1": "Riverside Mall",
        "line2": "Uvongo, South Coast",
        "city": "Uvongo",
        "province": "KwaZulu-Natal",
        "postal": "4270",
        "country": "South Africa",
        "phone": "+27 39 317 1001",
        "lat": -30.8124,
        "lng": 30.3701,
        "hours": "Mon–Sat 08:00–18:00 · Sun 09:00–14:00",
    },
    {
        "id": "pep-kzn-ezingolweni",
        "name": "PEP PAXI — Ezingolweni",
        "line1": "Main Road",
        "line2": "Ezingolweni Village",
        "city": "Ezingolweni",
        "province": "KwaZulu-Natal",
        "postal": "4270",
        "country": "South Africa",
        "phone": "+27 39 317 1002",
        "lat": -30.9083,
        "lng": 30.2959,
        "hours": "Mon–Sat 08:00–17:00 · Sun 09:00–13:00",
    },
    {
        "id": "pep-kzn-hibberdene",
        "name": "PEP PAXI — Hibberdene",
        "line1": "South Coast Road",
        "line2": "Hibberdene Village",
        "city": "Hibberdene",
        "province": "KwaZulu-Natal",
        "postal": "4220",
        "country": "South Africa",
        "phone": "+27 39 672 1000",
        "lat": -30.5789,
        "lng": 30.5803,
        "hours": "Mon–Sat 08:00–17:00 · Sun 09:00–13:00",
    },
    {
        "id": "pep-kzn-port-shepstone-3",
        "name": "PEP PAXI — Gamalakhe",
        "line1": "Gamalakhe Township",
        "line2": "Near Port Shepstone",
        "city": "Gamalakhe",
        "province": "KwaZulu-Natal",
        "postal": "4240",
        "country": "South Africa",
        "phone": "+27 39 688 1001",
        "lat": -30.7836,
        "lng": 30.4930,
        "hours": "Mon–Sat 08:00–17:00 · Sun 09:00–13:00",
    },
    {
        "id": "pep-kzn-umzumbe",
        "name": "PEP PAXI — UMzumbe",
        "line1": "Main Road",
        "line2": "UMzumbe Tribal Authority",
        "city": "UMzumbe",
        "province": "KwaZulu-Natal",
        "postal": "4270",
        "country": "South Africa",
        "phone": "+27 39 317 1003",
        "lat": -30.7667,
        "lng": 30.4167,
        "hours": "Mon–Sat 08:00–17:00 · Sun 09:00–13:00",
    },
]


"""Mock PEP PAXI store locations across South Africa.

Each store has an id, name, address, city, province, postal code, phone,
latitude, longitude, and trading hours. Used for the store locator so
customers can choose a PEP PAXI point as their delivery destination.

Headquarters: Mthwalume, KwaZulu-Natal (South Coast).
"""

from ctypes import CDLL, c_double, c_int, POINTER, byref
from pathlib import Path
from math import radians, sin, cos, asin, sqrt

# --- Default headquarters (Mthwalume, KwaZulu-Natal) ---
DEFAULT_LAT: float = -30.4167
DEFAULT_LNG: float = 30.6667
DEFAULT_CITY: str = "Mthwalume"
DEFAULT_PROVINCE: str = "KwaZulu-Natal"

# --- Rust shared library integration (optional performance boost) ---
_RUST_LIB: CDLL | None = None
_RUST_LIB_PATHS = [
    Path(__file__).resolve().parent.parent.parent / "rust" / "pep_distance" / "target" / "release" / "libpep_distance.so",
    Path(__file__).resolve().parent.parent.parent / "rust" / "pep_distance" / "target" / "debug" / "libpep_distance.so",
]


def _load_rust_lib() -> CDLL | None:
    """Load the compiled Rust distance library if available."""
    global _RUST_LIB
    if _RUST_LIB is not None:
        return _RUST_LIB
    for path in _RUST_LIB_PATHS:
        if path.exists():
            try:
                lib = CDLL(str(path))
                lib.haversine_km.restype = c_double
                lib.haversine_km.argtypes = [c_double, c_double, c_double, c_double]
                lib.find_nearest_store_index.restype = None
                lib.find_nearest_store_index.argtypes = [
                    c_double, c_double, POINTER(c_double), c_int,
                    POINTER(c_int), POINTER(c_double),
                ]
                _RUST_LIB = lib
                return lib
            except OSError:
                continue
    return None


def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Great-circle distance between two points in kilometres.

    Uses the Rust shared library via ctypes when available, otherwise
    falls back to a pure-Python haversine implementation.
    """
    lib = _load_rust_lib()
    if lib is not None:
        return float(lib.haversine_km(lat1, lng1, lat2, lng2))

    lat1, lng1, lat2, lng2 = map(radians, (lat1, lng1, lat2, lng2))
    dlat = lat2 - lat1
    dlng = lng2 - lng1
    a = sin(dlat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(dlng / 2) ** 2
    c = 2 * asin(sqrt(a))
    return c * 6371.0


def store_by_id(store_id: str) -> dict | None:
    """Look a store up by id, returning None when the id is unknown."""
    for store in PEP_STORES:
        if store["id"] == store_id:
            return store
    return None


def validate_store_id(store_id: str) -> dict:
    """Return the store for a client-supplied id, or raise a 422.

    The client sends the id of a store it saw in the list; anything else is a
    client bug or an attempt to ship to an address nobody has vetted.
    """
    store = store_by_id(store_id)
    if store is None:
        raise HTTPException(
            status_code=422,
            detail=f"Unknown PEP PAXI store: {store_id!r}. Fetch the list from /delivery/pep/stores.",
        )
    return store


def find_nearest_stores(
    lat: float,
    lng: float,
    radius_km: float = 50,
    limit: int = 10,
) -> list[dict]:
    """Return PEP PAXI stores sorted by distance from a given point."""
    nearby = []
    for store in PEP_STORES:
        dist = haversine_km(lat, lng, store["lat"], store["lng"])
        if dist <= radius_km:
            nearby.append({**store, "distance_km": round(dist, 1)})
    nearby.sort(key=lambda s: s["distance_km"])
    return nearby[:limit]
