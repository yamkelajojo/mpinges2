"""M5: uploads are bounded in bytes, in pixels and in format."""

from __future__ import annotations

import io

import pytest
from httpx import AsyncClient
from PIL import Image

from tests.conftest import login_as


def _png(width: int, height: int, color=(200, 30, 60)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (width, height), color).save(buf, format="PNG")
    return buf.getvalue()


async def _upload(client: AsyncClient, data: bytes, name: str = "test.png"):
    headers = await login_as(client, "developer@mpinge.test")
    return await client.post(
        "/api/v1/admin/uploads",
        files={"file": (name, data, "image/png")},
        headers=headers,
    )


@pytest.mark.asyncio
async def test_a_reasonable_image_is_accepted(client: AsyncClient):
    res = await _upload(client, _png(1200, 1600))
    assert res.status_code == 201, res.text
    assert res.json()["url"].startswith("/")


@pytest.mark.asyncio
async def test_an_oversized_image_is_rejected(client: AsyncClient):
    # 5000 x 3000 = 15 MP, above the 12 MP ceiling.
    res = await _upload(client, _png(5000, 3000))
    assert res.status_code == 413, res.text


@pytest.mark.asyncio
async def test_a_tiny_image_is_rejected(client: AsyncClient):
    res = await _upload(client, _png(200, 200))
    assert res.status_code == 422, res.text


@pytest.mark.asyncio
async def test_a_non_image_is_rejected(client: AsyncClient):
    res = await _upload(client, b"<?php echo 'not an image'; ?>", name="evil.png")
    assert res.status_code == 422, res.text


@pytest.mark.asyncio
async def test_an_empty_upload_is_rejected(client: AsyncClient):
    res = await _upload(client, b"", name="empty.png")
    assert res.status_code == 422, res.text
