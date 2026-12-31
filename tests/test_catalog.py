import pytest
from httpx import AsyncClient
from tests.conftest import login_as


@pytest.mark.asyncio
async def test_list_and_filter_products(client: AsyncClient):
    # The list endpoint is paginated: a page envelope with items/total/page.
    all_res = await client.get("/api/v1/products")
    assert all_res.status_code == 200
    data = all_res.json()
    assert data["total"] >= 14
    assert len(data["items"]) >= 14  # the default page size covers the catalog
    products = data["items"]

    women = (await client.get("/api/v1/products?category=women")).json()["items"]
    assert all(p["category"] == "women" for p in women)

    by_size = (await client.get("/api/v1/products?size=XS")).json()["items"]
    assert len(by_size) > 0
    for p in by_size:
        assert any(v["size"] == "XS" for v in p["variants"])

    by_color = (await client.get("/api/v1/products?color=Dusty%20Rose")).json()["items"]
    assert len(by_color) >= 1


@pytest.mark.asyncio
async def test_get_product_by_slug_and_out_of_stock_variant(client: AsyncClient):
    res = await client.get("/api/v1/products/naledi-bias-cut-silk-midi")
    assert res.status_code == 200
    data = res.json()
    assert data["title"] == "Naledi Bias-Cut Silk Midi"
    oos = [v for v in data["variants"] if v["stock"] == 0]
    assert len(oos) >= 1

    # Adding out-of-stock variant to cart fails with 422
    add_res = await client.post("/api/v1/cart/items", json={"product_variant_id": oos[0]["id"], "quantity": 1})
    assert add_res.status_code == 422


@pytest.mark.asyncio
async def test_admin_create_product_and_variant(client: AsyncClient):
    headers = await login_as(client, "seller@mpinge.test")
    res = await client.post(
        "/api/v1/admin/catalog",
        headers=headers,
        json={
            "title": "Dusk Organza Cape",
            "category": "women",
            "base_price": 1750.0,
            "material": "Silk organza",
            "variants": [
                {"sku": "MP-DSK-OS", "size": "OS", "color_name": "Rose Quartz", "color_hex": "#D49AA6", "price": 1750.0, "stock": 5}
            ],
        },
    )
    assert res.status_code == 201
    created = res.json()
    assert created["slug"].startswith("dusk-organza-cape")
    assert len(created["variants"]) == 1


@pytest.mark.asyncio
async def test_facets_respect_category_and_search(client: AsyncClient):
    women = (await client.get("/api/v1/products/meta/facets?category=women")).json()
    assert women["sizes"]
    assert "2-3Y" not in women["sizes"]
    counts = {c["name"]: c["count"] for c in women["categories"]}
    assert counts["women"] == 7
    assert counts["men"] >= 1

    searched = (await client.get("/api/v1/products/meta/facets?search=naledi")).json()
    assert searched["sizes"]
    assert all(size in ["XS", "S", "M", "L", "XL", "XXL", "OS"] for size in searched["sizes"])
