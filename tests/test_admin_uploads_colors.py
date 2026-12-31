import io

import numpy as np
import pytest
from httpx import AsyncClient
from PIL import Image, ImageDraw

from app.services.color_detection import (
    PaletteColor,
    analyze_image,
    ciede2000,
    hex_to_lab,
    normalize_hex,
)
from tests.conftest import login_as


def _png_bytes(color=(160, 60, 90), size=(800, 1000)) -> bytes:
    img = Image.new("RGB", size, (250, 250, 248))
    draw = ImageDraw.Draw(img)
    draw.rectangle([size[0] // 3, size[1] // 6, size[0] * 2 // 3, size[1] * 5 // 6], fill=color)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def _upload(data: bytes, content_type: str = "image/png", name: str = "piece.png") -> dict:
    return {"file": (name, data, content_type)}


# --- Colour maths (unit) ---
def test_ciede2000_identity_and_distance():
    lab = hex_to_lab("#B87E84")
    assert float(ciede2000(lab, lab)) == pytest.approx(0.0, abs=1e-9)
    assert float(ciede2000(hex_to_lab("#B87E84"), hex_to_lab("#5D253E"))) == pytest.approx(32.08, abs=0.1)


def test_normalize_hex():
    assert normalize_hex("B87E84") == "#B87E84"
    assert normalize_hex("#b87e84") == "#B87E84"
    assert normalize_hex(None) is None
    assert normalize_hex("nope") is None


def test_analyze_image_matches_catalog_palette():
    palette = [PaletteColor(name="Crimson Silk", hex="#8B1A2B"), PaletteColor(name="Ivory", hex="#FAFAF8")]
    analysis = analyze_image(_png_bytes(color=(139, 26, 43)), palette)
    assert analysis.method == "heuristic"
    assert analysis.palette_size == 2
    assert analysis.dominant
    assert analysis.suggested is not None
    assert analysis.suggested.name == "Crimson Silk"
    assert analysis.suggested.source == "catalog"
    assert analysis.suggested.confidence > 0.5


def test_analyze_image_without_palette_still_names_colours():
    analysis = analyze_image(_png_bytes())
    assert analysis.suggested is not None
    assert analysis.suggested.source == "lexicon"


# --- Uploads & colour endpoints (HTTP) ---
@pytest.mark.asyncio
async def test_upload_image_owner_only(client: AsyncClient, monkeypatch, tmp_path):
    monkeypatch.setattr("app.api.v1.admin.UPLOAD_DIR", tmp_path)

    seller = await login_as(client, "seller@mpinge.test")
    res = await client.post("/api/v1/admin/uploads", headers=seller, files=_upload(_png_bytes()))
    assert res.status_code == 201, res.text
    body = res.json()
    assert body["url"].startswith("/uploads/")
    assert body["content_type"] == "image/png"
    assert (tmp_path / body["filename"]).is_file()

    for email in ["supervisor@mpinge.test", "customer@mpinge.test"]:
        headers = await login_as(client, email)
        res = await client.post("/api/v1/admin/uploads", headers=headers, files=_upload(_png_bytes()))
        assert res.status_code == 403


@pytest.mark.asyncio
async def test_upload_rejects_non_image(client: AsyncClient):
    headers = await login_as(client, "seller@mpinge.test")
    res = await client.post(
        "/api/v1/admin/uploads", headers=headers, files=_upload(b"hello", content_type="text/plain", name="x.txt")
    )
    assert res.status_code == 422

    res = await client.post(
        "/api/v1/admin/uploads", headers=headers, files=_upload(b"not really a png", content_type="image/png")
    )
    assert res.status_code == 422


@pytest.mark.asyncio
async def test_upload_sanitizes_image_and_strips_metadata(client: AsyncClient, monkeypatch, tmp_path):
    monkeypatch.setattr("app.api.v1.admin.UPLOAD_DIR", tmp_path)
    exif = Image.Exif()
    exif[0x0110] = "SecretPhoneModel"  # Make tag
    exif[0x8825] = {2: (1.0, 2.0, 3.0)}  # GPS IFD
    img = Image.new("RGB", (800, 1000), (200, 80, 120))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", exif=exif)

    headers = await login_as(client, "seller@mpinge.test")
    res = await client.post("/api/v1/admin/uploads", headers=headers, files=_upload(buf.getvalue(), "image/jpeg"))
    assert res.status_code == 201, res.text
    stored = tmp_path / res.json()["filename"]
    with Image.open(stored) as out:
        assert not out.getexif()
        assert 0x8825 not in out.getexif()


@pytest.mark.asyncio
async def test_colors_palette_lists_catalog_colours(client: AsyncClient):
    headers = await login_as(client, "seller@mpinge.test")
    res = await client.get("/api/v1/admin/colors/palette", headers=headers)
    assert res.status_code == 200
    palette = res.json()
    assert palette
    assert {"name", "hex", "usage", "stock"} <= set(palette[0])


@pytest.mark.asyncio
async def test_colors_analyze_suggests_and_blocks_supervisor(client: AsyncClient):
    headers = await login_as(client, "developer@mpinge.test")
    res = await client.post("/api/v1/admin/colors/analyze", headers=headers, files=_upload(_png_bytes()))
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["method"] in {"heuristic", "segmentation"}
    assert body["palette_size"] > 0
    assert body["dominant"]
    assert body["suggested"] is not None
    assert 0.0 <= body["suggested"]["confidence"] <= 1.0

    supervisor = await login_as(client, "supervisor@mpinge.test")
    res = await client.post("/api/v1/admin/colors/analyze", headers=supervisor, files=_upload(_png_bytes()))
    assert res.status_code == 403


@pytest.mark.asyncio
async def test_dashboard_aggregates_and_owner_only_revenue(client: AsyncClient):
    supervisor = await login_as(client, "supervisor@mpinge.test")
    dash = (await client.get("/api/v1/admin/dashboard", headers=supervisor)).json()
    assert "orders_by_status" in dash
    assert "catalog_by_category" in dash
    assert "color_palette" in dash
    assert "low_stock_items" in dash
    assert "revenue_by_month" not in dash

    seller = await login_as(client, "seller@mpinge.test")
    dash = (await client.get("/api/v1/admin/dashboard", headers=seller)).json()
    assert len(dash["revenue_by_month"]) == 6
    assert all({"month", "revenue"} <= set(row) for row in dash["revenue_by_month"])
