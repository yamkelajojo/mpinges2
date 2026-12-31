import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.order import Order
from tests.conftest import login_as


@pytest.mark.asyncio
async def test_guest_cart_add_update_remove(client: AsyncClient):
    prod = (await client.get("/api/v1/products/rosebank-silk-twill-scarf")).json()
    vid = prod["variants"][0]["id"]

    add = await client.post("/api/v1/cart/items", json={"product_variant_id": vid, "quantity": 1})
    assert add.status_code == 201
    cart = add.json()
    assert cart["item_count"] == 1
    assert cart["subtotal"] == 690.0
    assert cart["shipping"] == 95.0  # below R1,500 free shipping threshold
    assert cart["total"] == 785.0
    item_id = cart["items"][0]["id"]

    upd = await client.patch(f"/api/v1/cart/items/{item_id}", json={"quantity": 3})
    assert upd.status_code == 200
    assert upd.json()["subtotal"] == 2070.0
    assert upd.json()["shipping"] == 0.0  # free shipping unlocked

    rem = await client.delete(f"/api/v1/cart/items/{item_id}")
    assert rem.status_code == 200
    assert rem.json()["item_count"] == 0


@pytest.mark.asyncio
async def test_checkout_empty_cart_returns_422(client: AsyncClient):
    headers = await login_as(client, "customer@mpinge.test")
    res = await client.post("/api/v1/checkout", headers=headers, json={"address_id": 1})
    assert res.status_code == 422


@pytest.mark.asyncio
async def test_checkout_creates_pending_order_and_decrements_stock(client: AsyncClient):
    headers = await login_as(client, "customer@mpinge.test")
    prod = (await client.get("/api/v1/products/bantu-raw-silk-camp-shirt")).json()
    variant = next(v for v in prod["variants"] if v["stock"] >= 2)
    initial_stock = variant["stock"]

    await client.post("/api/v1/cart/items", headers=headers, json={"product_variant_id": variant["id"], "quantity": 2})
    addrs = (await client.get("/api/v1/addresses", headers=headers)).json()

    co = await client.post("/api/v1/checkout", headers=headers, json={"address_id": addrs[0]["id"]})
    assert co.status_code == 200
    data = co.json()
    assert data["status"] == "pending"
    assert data["total"] == 2780.0  # 1390 * 2, free shipping
    # With Stripe unconfigured in a sandbox the order is left pending for the
    # sandbox simulation; there is no "manual" payment rail any more.
    assert data["mode"] == "sandbox"

    prod_after = (await client.get("/api/v1/products/bantu-raw-silk-camp-shirt")).json()
    variant_after = next(v for v in prod_after["variants"] if v["id"] == variant["id"])
    assert variant_after["stock"] == initial_stock - 2

    # Cart is emptied
    cart_after = (await client.get("/api/v1/cart", headers=headers)).json()
    assert cart_after["item_count"] == 0


@pytest.mark.asyncio
async def test_guest_checkout_works_with_inline_address(client: AsyncClient):
    prod = (await client.get("/api/v1/products/rosebank-silk-twill-scarf")).json()
    vid = prod["variants"][0]["id"]
    await client.post("/api/v1/cart/items", json={"product_variant_id": vid, "quantity": 1})

    co = await client.post(
        "/api/v1/checkout",
        json={
            "guest_email": "guest@example.com",
            "guest_name": "Lerato Mokoena",
            "guest_phone": "+27 81 000 1234",
            "address": {
                "line1": "10 Florida Road",
                "city": "Durban",
                "state": "KwaZulu-Natal",
                "postal": "4001",
            },
        },
    )
    assert co.status_code == 200
    assert co.json()["status"] == "pending"


@pytest.mark.asyncio
async def test_cancelling_order_restores_stock(client: AsyncClient):
    headers = await login_as(client, "customer@mpinge.test")
    prod = (await client.get("/api/v1/products/bantu-raw-silk-camp-shirt")).json()
    variant = next(v for v in prod["variants"] if v["stock"] >= 1)
    initial_stock = variant["stock"]

    await client.post("/api/v1/cart/items", headers=headers, json={"product_variant_id": variant["id"], "quantity": 1})
    addrs = (await client.get("/api/v1/addresses", headers=headers)).json()
    co = await client.post("/api/v1/checkout", headers=headers, json={"address_id": addrs[0]["id"]})
    assert co.status_code == 200
    order_id = co.json()["order_id"]

    after_checkout = (await client.get("/api/v1/products/bantu-raw-silk-camp-shirt")).json()
    variant_after_checkout = next(v for v in after_checkout["variants"] if v["id"] == variant["id"])
    assert variant_after_checkout["stock"] == initial_stock - 1

    cancel = await client.post(f"/api/v1/orders/{order_id}/cancel", headers=headers)
    assert cancel.status_code == 200, cancel.text
    assert cancel.json()["status"] == "cancelled"

    after_cancel = (await client.get("/api/v1/products/bantu-raw-silk-camp-shirt")).json()
    variant_after_cancel = next(v for v in after_cancel["variants"] if v["id"] == variant["id"])
    assert variant_after_cancel["stock"] == initial_stock


@pytest.mark.asyncio
async def test_cart_shipping_uses_storefront_settings(client: AsyncClient):
    owner = await login_as(client, "seller@mpinge.test")
    updated = await client.patch(
        "/api/v1/admin/settings",
        headers=owner,
        json={"settings": {"free_shipping_threshold": "1000", "flat_shipping_fee": "50"}},
    )
    assert updated.status_code == 200

    prod = (await client.get("/api/v1/products/rosebank-silk-twill-scarf")).json()
    vid = prod["variants"][0]["id"]
    add = await client.post("/api/v1/cart/items", json={"product_variant_id": vid, "quantity": 1})
    assert add.status_code == 201
    cart = add.json()
    assert cart["free_shipping_threshold"] == 1000.0
    assert cart["shipping"] == 50.0
    assert cart["total"] == 740.0


@pytest.mark.asyncio
async def test_checkout_rejects_an_unknown_pep_store(client: AsyncClient):
    headers = await login_as(client, "customer@mpinge.test")
    await client.post(
        "/api/v1/cart/items",
        json={"product_variant_id": 1, "quantity": 1},
        headers=headers,
    )
    body = {"payment_method": "stripe", "pep_store_id": "pep-not-a-real-store"}
    res = await client.post("/api/v1/checkout", json=body, headers=headers)
    assert res.status_code == 422, res.text
    assert "pep-not-a-real-store" in res.json()["detail"]


@pytest.mark.asyncio
async def test_checkout_takes_the_pickup_name_from_the_store_list(
    client: AsyncClient, db_session: AsyncSession
):
    from app.data.pep_stores import PEP_STORES

    headers = await login_as(client, "customer@mpinge.test")

    store = PEP_STORES[0]
    await client.post(
        "/api/v1/cart/items",
        json={"product_variant_id": 1, "quantity": 1},
        headers=headers,
    )
    body = {
        "payment_method": "stripe",
        "pep_store_id": store["id"],
        # The client's own name and coordinates are ignored.
        "pep_store_name": "Somewhere else entirely",
        "pep_store_lat": 0.0,
        "pep_store_lng": 0.0,
    }
    res = await client.post("/api/v1/checkout", json=body, headers=headers)
    assert res.status_code == 200, res.text

    order = await db_session.get(Order, res.json()["order_id"])
    await db_session.refresh(order)
    snapshot = order.shipping_snapshot or {}
    assert snapshot["pep_store_id"] == store["id"]
    assert snapshot["pep_store_name"] == store["name"]
    assert snapshot["pep_store_lat"] == store["lat"]
    # The pickup order must use a real adapter, not the placeholder.
    assert order.delivery_adapter != "pep"
