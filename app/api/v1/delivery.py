from fastapi import APIRouter, Query, HTTPException
from typing import Optional

from app.data.pep_stores import find_nearest_stores, PEP_STORES
from app.services.routing import calculate_route

router = APIRouter(prefix="/delivery", tags=["delivery"])


@router.get("/stores")
async def list_pep_stores(
    lat: Optional[float] = Query(None, description="User latitude"),
    lng: Optional[float] = Query(None, description="User longitude"),
    radius: float = Query(50, ge=1, le=500, description="Search radius in km"),
    limit: int = Query(10, ge=1, le=50, description="Max results"),
):
    """Find the nearest PEP PAXI stores to a location.

    If lat/lng are not provided, all stores are returned (unsorted).
    Otherwise stores are sorted by distance and filtered by radius.
    """
    if lat is None or lng is None:
        return {
            "stores": PEP_STORES,
            "count": len(PEP_STORES),
            "note": "Provide lat/lng query params to get distance-sorted nearby stores.",
        }

    stores = find_nearest_stores(lat, lng, radius_km=radius, limit=limit)
    return {
        "stores": stores,
        "count": len(stores),
        "origin": {"lat": lat, "lng": lng},
        "radius_km": radius,
    }


@router.get("/stores/{store_id}")
async def get_pep_store(store_id: str):
    """Get a single PEP PAXI store by id."""
    for store in PEP_STORES:
        if store["id"] == store_id:
            return {"store": store}
    raise HTTPException(status_code=404, detail="PEP PAXI store not found.")


@router.get("/route")
async def get_route(
    customer_lat: float = Query(..., description="Customer latitude"),
    customer_lng: float = Query(..., description="Customer longitude"),
    store_lat: float = Query(..., description="Store latitude"),
    store_lng: float = Query(..., description="Store longitude"),
):
    """Calculate a street-level route from customer to PEP PAXI store.

    Uses OpenStreetMap data via OSMnx + NetworkX. Falls back to a straight
    line if the road network cannot be loaded.
    """
    result = await calculate_route(customer_lat, customer_lng, store_lat, store_lng)
    return {
        "source": result.source,
        "distance_km": result.distance_km,
        "coords": result.coords,
    }
