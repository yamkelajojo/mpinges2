import pytest
from httpx import AsyncClient

from app.services import routing

# networkx/osmnx are an optional extra (``pip install -e .[routing]``). The
# street-level tests below importorskip inside the test body so that the
# straight-line fallback tests always run, with or without the extra.

ROUTE_PARAMS = {
    "customer_lat": -30.41,
    "customer_lng": 30.66,
    "store_lat": -30.74,
    "store_lng": 30.45,
}


@pytest.mark.asyncio
async def test_route_falls_back_to_straight_line_when_osm_unavailable(
    client: AsyncClient, monkeypatch
):
    def boom(_bbox):
        raise RuntimeError("overpass unavailable")

    monkeypatch.setattr(routing, "_load_graph", boom)

    res = await client.get("/api/v1/delivery/route", params=ROUTE_PARAMS)
    assert res.status_code == 200
    data = res.json()
    assert data["source"] == "straight_line"
    assert data["distance_km"] > 0
    assert len(data["coords"]) == 26
    assert data["coords"][0] == [ROUTE_PARAMS["customer_lat"], ROUTE_PARAMS["customer_lng"]]
    assert data["coords"][-1] == [ROUTE_PARAMS["store_lat"], ROUTE_PARAMS["store_lng"]]


@pytest.mark.asyncio
async def test_route_uses_osm_graph_when_available(client: AsyncClient, monkeypatch):
    nx = pytest.importorskip("networkx", reason="routing extra not installed")
    pytest.importorskip("osmnx", reason="routing extra not installed")
    graph = nx.MultiDiGraph()
    graph.add_node(1, x=ROUTE_PARAMS["customer_lng"], y=ROUTE_PARAMS["customer_lat"])
    graph.add_node(2, x=ROUTE_PARAMS["store_lng"], y=ROUTE_PARAMS["store_lat"])
    graph.add_edge(1, 2, length=1000.0, travel_time=60.0)
    # OSMnx's graph_to_gdfs expects a "crs" key on the graph
    graph.graph["crs"] = "EPSG:4326"

    monkeypatch.setattr(routing, "_load_graph", lambda _bbox: graph)

    res = await client.get("/api/v1/delivery/route", params=ROUTE_PARAMS)
    assert res.status_code == 200
    data = res.json()
    assert data["source"] == "osm"
    assert data["distance_km"] == 1.0
    assert data["coords"] == [
        [ROUTE_PARAMS["customer_lat"], ROUTE_PARAMS["customer_lng"]],
        [ROUTE_PARAMS["store_lat"], ROUTE_PARAMS["store_lng"]],
    ]


def test_load_graph_is_cached_by_rounded_bbox(monkeypatch):
    nx = pytest.importorskip("networkx", reason="routing extra not installed")
    pytest.importorskip("osmnx", reason="routing extra not installed")
    graph = nx.MultiDiGraph()
    calls = {"n": 0}

    def fake_graph_from_bbox(_bbox, **_kwargs):
        calls["n"] += 1
        return graph

    monkeypatch.setattr(routing.ox, "graph_from_bbox", fake_graph_from_bbox)
    routing._GRAPH_CACHE.clear()
    try:
        bbox = (30.0, -31.0, 31.0, -30.0)
        assert routing._load_graph(bbox) is graph
        # Tiny coordinate jitter rounds to the same cache key.
        assert routing._load_graph(tuple(v + 0.0001 for v in bbox)) is graph
        assert calls["n"] == 1
    finally:
        routing._GRAPH_CACHE.clear()

@pytest.mark.asyncio
async def test_route_uses_straight_line_when_osm_stack_missing(
    client: AsyncClient, monkeypatch
):
    """Without the optional OSMnx stack the route must still resolve.

    This is the behaviour that keeps the application importable and the API
    usable in a clean environment built from pyproject.toml alone.
    """
    monkeypatch.setattr(routing, "OSM_AVAILABLE", False)
    monkeypatch.setattr(routing, "ox", None)

    res = await client.get("/api/v1/delivery/route", params=ROUTE_PARAMS)
    assert res.status_code == 200, res.text
    data = res.json()
    assert data["source"] == "straight_line"
    assert data["distance_km"] > 0
    assert data["coords"][0] == [ROUTE_PARAMS["customer_lat"], ROUTE_PARAMS["customer_lng"]]
    assert data["coords"][-1] == [ROUTE_PARAMS["store_lat"], ROUTE_PARAMS["store_lng"]]


@pytest.mark.asyncio
async def test_route_does_not_attempt_overpass_without_the_stack(
    client: AsyncClient, monkeypatch
):
    """No worker thread / Overpass attempt when the capability is absent."""
    monkeypatch.setattr(routing, "OSM_AVAILABLE", False)

    def boom(*_args, **_kwargs):  # pragma: no cover - must never run
        raise AssertionError("OSM code path reached without the optional stack")

    monkeypatch.setattr(routing, "_calculate_route_sync", boom)

    res = await client.get("/api/v1/delivery/route", params=ROUTE_PARAMS)
    assert res.status_code == 200, res.text
    assert res.json()["source"] == "straight_line"
