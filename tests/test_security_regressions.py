import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.order import Order
from app.models.product import Product
from app.models.user import User
from tests.conftest import login_as


async def _buy_one(client: AsyncClient, headers: dict) -> dict:
    prod = (await client.get("/api/v1/products/bantu-raw-silk-camp-shirt")).json()
    variant = next(v for v in prod["variants"] if v["stock"] >= 1)
    await client.post("/api/v1/cart/items", headers=headers, json={"product_variant_id": variant["id"], "quantity": 1})
    return prod


@pytest.mark.asyncio
async def test_mock_pay_requires_order_owner(client: AsyncClient, db_session: AsyncSession):
    customer = await login_as(client, "customer@mpinge.test")
    await _buy_one(client, customer)
    addrs = (await client.get("/api/v1/addresses", headers=customer)).json()
    order = (await client.post("/api/v1/checkout", headers=customer, json={"address_id": addrs[0]["id"]})).json()

    anon_client = AsyncClient(transport=client._transport, base_url="http://test")
    async with anon_client:
        anon = await anon_client.post(f"/api/v1/checkout/mock-pay/{order['order_id']}")
    assert anon.status_code == 403

    other = await login_as(client, "seller@mpinge.test")
    res = await client.post(f"/api/v1/checkout/mock-pay/{order['order_id']}", headers=other)
    assert res.status_code == 403

    res = await client.post(f"/api/v1/checkout/mock-pay/{order['order_id']}", headers=customer)
    assert res.status_code == 200
    assert res.json()["status"] == "paid"


@pytest.mark.asyncio
async def test_guest_order_cannot_be_mock_paid_anonymously(client: AsyncClient, db_session: AsyncSession):
    guest_order = (await db_session.execute(select(Order).limit(1))).scalars().first()
    guest_order.customer_id = None
    await db_session.commit()
    res = await client.post(f"/api/v1/checkout/mock-pay/{guest_order.id}")
    assert res.status_code == 403


@pytest.mark.asyncio
async def test_checkout_rejects_foreign_address(client: AsyncClient, db_session: AsyncSession):
    customer = await login_as(client, "customer@mpinge.test")
    await _buy_one(client, customer)

    seller = (await db_session.execute(select(User).where(User.email == "seller@mpinge.test"))).scalar_one()
    from app.models.address import Address

    seller_addr = Address(
        user_id=seller.id,
        label="Work",
        recipient_name=seller.name,
        line1="12 Juta Street",
        city="Johannesburg",
        postal="2001",
        country="South Africa",
        is_default=False,
    )
    db_session.add(seller_addr)
    await db_session.commit()

    res = await client.post("/api/v1/checkout", headers=customer, json={"address_id": seller_addr.id})
    assert res.status_code == 403

    # Guest addresses (user_id NULL) are never reusable by id either.
    seller_addr.user_id = None
    await db_session.commit()
    res = await client.post("/api/v1/checkout", headers=customer, json={"address_id": seller_addr.id})
    assert res.status_code == 403


@pytest.mark.asyncio
async def test_draft_product_hidden_from_public(client: AsyncClient, db_session: AsyncSession):
    prod = (await db_session.execute(select(Product))).scalars().first()
    prod.status = "draft"
    await db_session.commit()
    res = await client.get(f"/api/v1/products/{prod.slug}")
    assert res.status_code == 404


@pytest.mark.asyncio
async def test_staff_admin_cannot_target_customers_or_self_demote(client: AsyncClient, db_session: AsyncSession):
    owner = await login_as(client, "seller@mpinge.test")
    customer = (await db_session.execute(select(User).where(User.email == "customer@mpinge.test"))).scalar_one()
    res = await client.patch(
        f"/api/v1/admin/staff/{customer.id}", headers=owner, json={"role": "seller"}
    )
    assert res.status_code == 404

    me = (await client.get("/api/v1/auth/me", headers=owner)).json()
    res = await client.patch(f"/api/v1/admin/staff/{me['id']}", headers=owner, json={"role": "supervisor"})
    assert res.status_code == 400


@pytest.mark.asyncio
async def test_owner_can_delete_staff_with_chat_history(client: AsyncClient, db_session: AsyncSession):
    owner = await login_as(client, "seller@mpinge.test")
    created = await client.post(
        "/api/v1/admin/staff",
        headers=owner,
        json={
            "name": "Concierge Temp",
            "email": "concierge.temp@mpinge.test",
            "password": "temporary-pass",
            "role": "supervisor",
        },
    )
    assert created.status_code == 201, created.text
    staff = created.json()
    staff_headers = await login_as(client, staff["email"], "temporary-pass")

    order = (await db_session.execute(select(Order).limit(1))).scalar_one()
    message = await client.post(
        f"/api/v1/orders/{order.id}/chat",
        headers=staff_headers,
        json={"body": "I am covering the concierge desk today."},
    )
    assert message.status_code == 201, message.text

    deleted = await client.delete(f"/api/v1/admin/staff/{staff['id']}", headers=owner)
    assert deleted.status_code == 200, deleted.text
    assert deleted.json()["ok"] is True
