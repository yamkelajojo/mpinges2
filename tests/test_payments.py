import pytest

from app.services.payment_checksum import iso8583_validate_ref, luhn_validate


def test_luhn_accepts_valid_card():
    assert luhn_validate("4242 4242 4242 4242") is True


def test_luhn_rejects_invalid_card():
    assert luhn_validate("1234 5678 9012 3456") is False


def test_luhn_rejects_empty_or_short():
    assert luhn_validate("") is False
    assert luhn_validate(None) is False
    assert luhn_validate("4") is False


def test_iso8583_accepts_mpesa_reference():
    assert iso8583_validate_ref("MPESA-MP-2412-ABC123", 4, 32) is True


def test_iso8583_rejects_illegal_chars():
    assert iso8583_validate_ref("bad ref!!", 4, 32) is False


def test_iso8583_rejects_out_of_bounds():
    assert iso8583_validate_ref("AB", 4, 32) is False
    assert iso8583_validate_ref("A" * 40, 4, 32) is False


@pytest.mark.asyncio
async def test_checkout_rejects_unknown_payment_method(client):
    from tests.conftest import login_as

    headers = await login_as(client, "customer@mpinge.test")
    prod = (await client.get("/api/v1/products/bantu-raw-silk-camp-shirt")).json()
    variant_id = next(v for v in prod["variants"] if v["stock"] >= 1)["id"]
    add = await client.post(
        "/api/v1/cart/items",
        json={"product_variant_id": variant_id, "quantity": 1},
        headers=headers,
    )
    assert add.status_code in (200, 201), add.text
    res = await client.post(
        "/api/v1/checkout",
        json={
            "pep_store_id": "pep-mthwalume",
            "pep_store_name": "PEP PAXI Mthwalume",
            "pep_store_address": "Main Rd",
            "payment_method": "bitcoin",
        },
        headers=headers,
    )
    assert res.status_code == 400


@pytest.mark.asyncio
async def test_checkout_ozow_returns_reference(client):
    from tests.conftest import login_as

    headers = await login_as(client, "customer@mpinge.test")
    prod = (await client.get("/api/v1/products/bantu-raw-silk-camp-shirt")).json()
    variant_id = next(v for v in prod["variants"] if v["stock"] >= 1)["id"]
    await client.post(
        "/api/v1/cart/items",
        json={"product_variant_id": variant_id, "quantity": 1},
        headers=headers,
    )
    res = await client.post(
        "/api/v1/checkout",
        json={
            "pep_store_id": "pep-mthwalume",
            "pep_store_name": "PEP PAXI Mthwalume",
            "pep_store_address": "Main Rd",
            "payment_method": "ozow",
        },
        headers=headers,
    )
    assert res.status_code == 200, res.text
    data = res.json()
    assert data["mode"] == "ozow"
    assert data["reference"].startswith("OZOW-")


@pytest.mark.asyncio
async def test_checkout_mpesa_requires_phone(client):
    from tests.conftest import login_as

    headers = await login_as(client, "customer@mpinge.test")
    prod = (await client.get("/api/v1/products/bantu-raw-silk-camp-shirt")).json()
    variant_id = next(v for v in prod["variants"] if v["stock"] >= 1)["id"]
    await client.post(
        "/api/v1/cart/items",
        json={"product_variant_id": variant_id, "quantity": 1},
        headers=headers,
    )
    res = await client.post(
        "/api/v1/checkout",
        json={"pep_store_id": "pep-mthwalume", "payment_method": "m-pesa"},
        headers=headers,
    )
    assert res.status_code == 400


@pytest.mark.asyncio
async def test_checkout_mpesa_with_phone_succeeds(client):
    from tests.conftest import login_as

    headers = await login_as(client, "customer@mpinge.test")
    prod = (await client.get("/api/v1/products/bantu-raw-silk-camp-shirt")).json()
    variant_id = next(v for v in prod["variants"] if v["stock"] >= 1)["id"]
    await client.post(
        "/api/v1/cart/items",
        json={"product_variant_id": variant_id, "quantity": 1},
        headers=headers,
    )
    res = await client.post(
        "/api/v1/checkout",
        json={
            "pep_store_id": "pep-mthwalume",
            "pep_store_name": "PEP PAXI Mthwalume",
            "pep_store_address": "Main Rd",
            "payment_method": "m-pesa",
            "phone": "27831234567",
        },
        headers=headers,
    )
    assert res.status_code == 200, res.text
    data = res.json()
    assert data["mode"] == "m-pesa"
    assert data["reference"].startswith("MPESA-")
