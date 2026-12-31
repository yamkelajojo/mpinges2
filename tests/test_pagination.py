"""M5: the product list is paged, and the envelope carries the totals."""

from __future__ import annotations

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_products_are_paginated_with_an_envelope(client: AsyncClient):
    res = await client.get("/api/v1/products", params={"page": 1, "page_size": 5})
    assert res.status_code == 200, res.text
    data = res.json()

    assert set(data) == {"items", "total", "page", "page_size", "pages"}
    assert len(data["items"]) <= 5
    assert data["page"] == 1
    assert data["page_size"] == 5
    assert data["total"] >= len(data["items"])
    assert data["pages"] == max(1, -(-data["total"] // data["page_size"]))


@pytest.mark.asyncio
async def test_page_two_returns_different_items(client: AsyncClient):
    first = (await client.get("/api/v1/products", params={"page": 1, "page_size": 5})).json()
    second = (await client.get("/api/v1/products", params={"page": 2, "page_size": 5})).json()

    first_ids = {p["id"] for p in first["items"]}
    second_ids = {p["id"] for p in second["items"]}
    assert first_ids.isdisjoint(second_ids), "pages must not repeat items"


@pytest.mark.asyncio
async def test_page_size_is_bounded(client: AsyncClient):
    """A client cannot ask for the whole catalog in one request."""
    res = await client.get("/api/v1/products", params={"page_size": 10000})
    assert res.status_code == 422


@pytest.mark.asyncio
async def test_out_of_range_page_is_empty_but_valid(client: AsyncClient):
    res = await client.get("/api/v1/products", params={"page": 999, "page_size": 5})
    assert res.status_code == 200
    assert res.json()["items"] == []
    assert res.json()["total"] >= 0


@pytest.mark.asyncio
async def test_filters_still_apply_to_the_count(client: AsyncClient):
    all_products = (await client.get("/api/v1/products")).json()
    women = (await client.get("/api/v1/products", params={"category": "women"})).json()
    assert women["total"] <= all_products["total"]
    assert all(p["category"] == "women" for p in women["items"])


@pytest.mark.asyncio
async def test_search_still_applies_to_the_count(client: AsyncClient):
    found = (await client.get("/api/v1/products", params={"search": "silk"})).json()
    assert found["total"] <= 40
    assert all("silk" in (p["title"] + p.get("description", "") + p.get("material", "")).lower() for p in found["items"])
