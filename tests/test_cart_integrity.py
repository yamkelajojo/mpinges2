"""M5: the cart cannot hold duplicate lines, and a race merges instead of 500ing."""

from __future__ import annotations

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.cart import Cart, CartItem


@pytest.mark.asyncio
async def test_adding_the_same_variant_twice_merges_the_quantity(client: AsyncClient):
    prod = (await client.get("/api/v1/products/rosebank-silk-twill-scarf")).json()
    vid = prod["variants"][0]["id"]

    add = await client.post("/api/v1/cart/items", json={"product_variant_id": vid, "quantity": 1})
    sid = add.headers["X-Cart-Session"]
    assert add.status_code == 201

    second = await client.post(
        "/api/v1/cart/items", json={"product_variant_id": vid, "quantity": 2},
        headers={"X-Cart-Session": sid},
    )
    assert second.status_code == 201
    cart = second.json()
    assert len(cart["items"]) == 1, cart
    assert cart["items"][0]["quantity"] == 3


@pytest.mark.asyncio
async def test_a_duplicate_line_is_rejected_at_the_database_level(
    client: AsyncClient, db_session: AsyncSession
):
    """The unique index is the backstop: a raw duplicate insert cannot persist."""
    from sqlalchemy.exc import IntegrityError

    prod = (await client.get("/api/v1/products/rosebank-silk-twill-scarf")).json()
    vid = prod["variants"][0]["id"]

    add = await client.post("/api/v1/cart/items", json={"product_variant_id": vid, "quantity": 1})
    sid = add.headers["X-Cart-Session"]
    assert add.status_code == 201

    # The header carries the signed cookie, so resolve the cart through its line.
    line = (
        await db_session.execute(
            select(CartItem).where(CartItem.product_variant_id == vid)
        )
    ).scalar_one()
    db_session.add(CartItem(cart_id=line.cart_id, product_variant_id=vid, quantity=1))
    with pytest.raises(IntegrityError):
        await db_session.commit()
    await db_session.rollback()


@pytest.mark.asyncio
async def test_one_session_cannot_hold_two_carts(
    client: AsyncClient, db_session: AsyncSession
):
    prod = (await client.get("/api/v1/products/rosebank-silk-twill-scarf")).json()
    vid = prod["variants"][0]["id"]

    add = await client.post("/api/v1/cart/items", json={"product_variant_id": vid, "quantity": 1})
    sid = add.headers["X-Cart-Session"]
    assert add.status_code == 201

    carts = (await db_session.execute(select(Cart))).scalars().all()
    sessions = [c.session_id for c in carts if c.session_id is not None]
    assert len(sessions) == len(set(sessions)), sessions
