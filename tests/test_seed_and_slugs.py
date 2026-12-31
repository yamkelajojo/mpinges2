"""M5: the catalog seed converges, and slugs never collide randomly."""

from __future__ import annotations

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.product import Product, ProductVariant
from app.seed import CATALOG, _seed_catalog


@pytest.mark.asyncio
async def test_seeding_twice_does_not_duplicate_anything(db_session: AsyncSession):
    first = (await db_session.execute(select(Product))).scalars().all()
    await _seed_catalog(db_session)
    second = (await db_session.execute(select(Product))).scalars().all()

    assert len(first) == len(second) == len(CATALOG)
    variants = (await db_session.execute(select(ProductVariant))).scalars().all()
    expected = sum(len(item["variants"]) for item in CATALOG)
    assert len(variants) == expected, f"{len(variants)} variants for {expected} expected"


@pytest.mark.asyncio
async def test_seeding_updates_an_existing_product(db_session: AsyncSession, monkeypatch):
    """A catalog edit in code reaches a database that was already seeded."""
    item = CATALOG[0]
    product = (
        await db_session.execute(select(Product).where(Product.slug == item["slug"]))
    ).scalar_one()
    original_price = product.base_price

    monkeypatch.setitem(item, "base_price", original_price + 500)
    await _seed_catalog(db_session)
    await db_session.refresh(product)

    assert product.base_price == original_price + 500
    monkeypatch.setitem(item, "base_price", original_price)


@pytest.mark.asyncio
async def test_seeding_keeps_operator_stock_adjustments(db_session: AsyncSession):
    item = CATALOG[0]
    product = (
        await db_session.execute(select(Product).where(Product.slug == item["slug"]))
    ).scalar_one()
    variant = (
        await db_session.execute(
            select(ProductVariant).where(ProductVariant.product_id == product.id)
        )
    ).scalars().first()
    variant.stock = 7
    await db_session.commit()

    await _seed_catalog(db_session)
    await db_session.refresh(variant)

    # The seed owns the catalog; it does not overwrite a stock count a human set.
    assert variant.stock == 7


@pytest.mark.asyncio
async def test_admin_product_slugs_never_collide(client: AsyncClient):
    headers = {"Authorization": "Bearer " + ""}
    # Log in as the developer, who may manage the catalog.
    res = await client.post(
        "/api/v1/auth/login", json={"email": "developer@mpinge.test", "password": "password"}
    )
    assert res.status_code == 200
    headers = {"Authorization": f"Bearer {res.json()['access_token']}"}

    created = []
    for _ in range(3):
        body = {
            "title": "Deterministic Slug Test",
            "description": "desc",
            "editorial_note": "note",
            "care_instructions": "care",
            "category": "women",
            "subcategory": "day",
            "base_price": 100,
            "material": "cotton",
            "brand": "Mpinge",
            "season": "SS26",
            "images": ["/images/prod-silk-dress.jpg"],
            "status": "active",
        }
        created.append(await client.post("/api/v1/admin/catalog", json=body, headers=headers))

    assert all(c.status_code == 201 for c in created), [c.text for c in created]
    slugs = [c.json()["slug"] for c in created]
    assert len(set(slugs)) == 3, slugs
    assert slugs[0] == "deterministic-slug-test"
    # Deterministic suffixes, not a timestamp.
    assert slugs[1].startswith("deterministic-slug-test-")
    assert slugs[2].startswith("deterministic-slug-test-")

