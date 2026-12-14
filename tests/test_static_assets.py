import pytest
from httpx import AsyncClient


STORE_IMAGES = (
    "atelier-mood.jpg",
    "founder-atelier.jpg",
    "hero-campaign.jpg",
    "prod-accessories-bag.jpg",
    "prod-evening-gown.jpg",
    "prod-gold-necklace.jpg",
    "prod-kids-dress.jpg",
    "prod-knit-cardigan.jpg",
    "prod-linen-set.jpg",
    "prod-mens-coat.jpg",
    "prod-mens-shirt.jpg",
    "prod-silk-dress.jpg",
    "prod-silk-scarf.jpg",
    "prod-trench.jpg",
    "prod-unisex-coat.jpg",
    "prod-velvet-blazer.jpg",
)


@pytest.mark.asyncio
async def test_storefront_images_are_served_as_jpegs_and_missing_images_404(client: AsyncClient):
    for filename in STORE_IMAGES:
        response = await client.get(f"/images/{filename}")
        assert response.status_code == 200, filename
        assert response.headers["content-type"] == "image/jpeg", filename
        assert response.content.startswith(b"\xff\xd8\xff"), filename

    missing = await client.get("/images/not-a-real-product.jpg")
    assert missing.status_code == 404
