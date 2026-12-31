"""Street-level route calculation using OpenStreetMap data.

Uses OSMnx to fetch the drivable road network around a given area and
NetworkX to compute the shortest path between two points. Falls back to a
straight-line (haversine) route if the OSM network cannot be loaded.
"""

from __future__ import annotations

import asyncio
import threading
from collections import OrderedDict
from math import radians, sin, cos, asin, sqrt
from typing import Any

# OSMnx/NetworkX are an *optional* capability: the street-level route is a
# nice-to-have on top of the straight-line haversine fallback. Neither package
# is a hard dependency (osmnx pulls a heavy geospatial stack), so importing them
# at module scope used to make the whole application unimportable in a clean
# environment. Resolve them lazily and degrade instead.
try:  # pragma: no cover - depends on the optional extra being installed
    import networkx as nx
    import osmnx as ox

    # Overpass requests get a bounded timeout instead of OSMnx's 180 s default.
    ox.settings.requests_timeout = 20
    OSM_AVAILABLE = True
except ImportError:  # pragma: no cover - the common case in a clean venv
    nx = None  # type: ignore[assignment]
    ox = None  # type: ignore[assignment]
    OSM_AVAILABLE = False

# Keep a few recently fetched road networks in memory. GPS tracking asks for a
# new route every few metres, and re-downloading the same graph each time would
# be slow (and rude to the Overpass API).
_GRAPH_CACHE: "OrderedDict[tuple[float, float, float, float], Any]" = OrderedDict()
_GRAPH_CACHE_MAX = 4
_GRAPH_CACHE_LOCK = threading.Lock()
_ROUTE_TIMEOUT_S = 30


def haversine_km_py(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Pure-Python great-circle distance in kilometres."""
    lat1, lng1, lat2, lng2 = map(radians, (lat1, lng1, lat2, lng2))
    dlat = lat2 - lat1
    dlng = lng2 - lng1
    a = sin(dlat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(dlng / 2) ** 2
    c = 2 * asin(sqrt(a))
    return c * 6371.0


def _interpolate_straight_line(
    lat1: float,
    lng1: float,
    lat2: float,
    lng2: float,
    points: int = 25,
) -> list[list[float]]:
    """Return evenly spaced points along a straight line between two coords."""
    route: list[list[float]] = []
    for i in range(points + 1):
        t = i / points
        route.append([lat1 + (lat2 - lat1) * t, lng1 + (lng2 - lng1) * t])
    return route


def _load_graph(bbox: tuple[float, float, float, float]):
    """Fetch a road network, reusing recently downloaded graphs.

    Returns ``None`` when the optional OSMnx stack is not installed, which the
    caller turns into the straight-line fallback.
    """
    if not OSM_AVAILABLE or ox is None:
        return None

    key = tuple(round(v, 3) for v in bbox)
    with _GRAPH_CACHE_LOCK:
        graph = _GRAPH_CACHE.get(key)
        if graph is not None:
            _GRAPH_CACHE.move_to_end(key)
            return graph

    graph = ox.graph_from_bbox(bbox, network_type="drive", simplify=True)

    with _GRAPH_CACHE_LOCK:
        _GRAPH_CACHE[key] = graph
        while len(_GRAPH_CACHE) > _GRAPH_CACHE_MAX:
            _GRAPH_CACHE.popitem(last=False)
    return graph


class RouteResult:
    __slots__ = ("coords", "distance_km", "source")

    def __init__(self, coords: list[list[float]], distance_km: float, source: str):
        self.coords = coords
        self.distance_km = distance_km
        self.source = source

    def to_dict(self) -> dict[str, Any]:
        return {
            "coords": self.coords,
            "distance_km": round(self.distance_km, 2),
            "source": self.source,
        }


def _nearest_node(graph: nx.MultiDiGraph, lat: float, lng: float) -> int:
    """Find the nearest graph node to (lat, lng).

    Uses OSMnx's nearest_nodes when scikit-learn is available; otherwise
    falls back to a pure-Python haversine search so the code works even
    when the graph has no OSMnx-internal attributes.
    """
    try:
        return ox.nearest_nodes(graph, lng, lat)  # ox expects (lng, lat)
    except (ImportError, Exception):
        # Pure-Python fallback: pick the node with smallest haversine distance.
        from math import radians, sin, cos, asin, sqrt

        def haversine_km(lat1, lng1, lat2, lng2):
            lat1, lng1, lat2, lng2 = map(radians, (lat1, lng1, lat2, lng2))
            dlat = lat2 - lat1
            dlng = lng2 - lng1
            a = sin(dlat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(dlng / 2) ** 2
            c = 2 * asin(sqrt(a))
            return c * 6371.0

        best_node = None
        best_dist = float("inf")
        for node_id, node_data in graph.nodes(data=True):
            node_lat = node_data.get("y", 0.0)
            node_lng = node_data.get("x", 0.0)
            d = haversine_km(lat, lng, node_lat, node_lng)
            if d < best_dist:
                best_dist = d
                best_node = node_id
        return best_node  # type: ignore[return-value]


def _calculate_route_sync(
    customer_lat: float,
    customer_lng: float,
    store_lat: float,
    store_lng: float,
) -> RouteResult:
    """Blocking OSMnx/NetworkX route calculation."""
    margin = 0.05  # roughly 5 km

    # OSMnx expects (left, bottom, right, top) = (west, south, east, north).
    bbox = (
        min(customer_lng, store_lng) - margin,  # west
        min(customer_lat, store_lat) - margin,  # south
        max(customer_lng, store_lng) + margin,  # east
        max(customer_lat, store_lat) + margin,  # north
    )

    graph = _load_graph(bbox)
    if graph is None or graph.number_of_nodes() == 0:
        raise ValueError("Empty road network")

    # Find nearest graph nodes to customer and store.
    customer_node = _nearest_node(graph, customer_lat, customer_lng)
    store_node = _nearest_node(graph, store_lat, store_lng)

    # Shortest path by travel time where available, else by length.
    try:
        route_nodes = nx.shortest_path(
            graph,
            customer_node,
            store_node,
            weight="travel_time",
        )
    except (nx.NetworkXNoPath, nx.NetworkXError):
        route_nodes = nx.shortest_path(
            graph,
            customer_node,
            store_node,
            weight="length",
        )

    coords: list[list[float]] = []
    for node in route_nodes:
        node_data = graph.nodes[node]
        coords.append([float(node_data["y"]), float(node_data["x"])])

    total_m = 0.0
    for i in range(len(route_nodes) - 1):
        u, v = route_nodes[i], route_nodes[i + 1]
        edge = graph.edges[u, v, 0]
        total_m += float(edge.get("length", 0))

    distance_km = total_m / 1000.0
    if distance_km <= 0:
        distance_km = haversine_km_py(customer_lat, customer_lng, store_lat, store_lng)

    return RouteResult(coords=coords, distance_km=distance_km, source="osm")


async def calculate_route(
    customer_lat: float,
    customer_lng: float,
    store_lat: float,
    store_lng: float,
) -> RouteResult:
    """Calculate a street route from customer to store.

    Tries OSMnx + NetworkX for a real road-network route. Falls back to a
    straight-line interpolation if the network can't be fetched or no path
    exists. The blocking OSM work runs in a worker thread so one slow
    Overpass request cannot stall the event loop.

    When the optional OSMnx stack is not installed the straight-line route is
    returned immediately — no worker thread, no Overpass attempt.
    """
    if not OSM_AVAILABLE:
        distance_km = haversine_km_py(customer_lat, customer_lng, store_lat, store_lng)
        coords = _interpolate_straight_line(customer_lat, customer_lng, store_lat, store_lng)
        return RouteResult(coords=coords, distance_km=distance_km, source="straight_line")

    try:
        return await asyncio.wait_for(
            asyncio.to_thread(
                _calculate_route_sync,
                customer_lat,
                customer_lng,
                store_lat,
                store_lng,
            ),
            timeout=_ROUTE_TIMEOUT_S,
        )
    except Exception:
        distance_km = haversine_km_py(customer_lat, customer_lng, store_lat, store_lng)
        coords = _interpolate_straight_line(customer_lat, customer_lng, store_lat, store_lng)
        return RouteResult(coords=coords, distance_km=distance_km, source="straight_line")
