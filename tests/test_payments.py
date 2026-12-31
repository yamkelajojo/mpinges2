"""Payment surface: exactly two rails, Stripe and Ozow."""

from __future__ import annotations

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models.order import Order
from app.services.payment_checksum import iso8583_validate_ref, luhn_validate
from app.services.payments import (
    LiveOzowProvider,
    OzowUnavailable,
    SimulatedOzowProvider,
    resolve_ozow_provider,
)
from tests.conftest import login_as

# A store id that actually exists in app/data/pep_stores.py.
PEP_STORE_ID = "pep-kzn-mthwalume"


# --- checksum helpers -------------------------------------------------------
# These are generic validators, not payment rails. They stay tested even though
# checkout no longer calls iso8583_validate_ref.


def test_luhn_accepts_valid_card():
    assert luhn_validate("4242 4242 4242 4242") is True


def test_luhn_rejects_invalid_card():
    assert luhn_validate("1234 5678 9012 3456") is False


def test_luhn_rejects_empty_or_short():
    assert luhn_validate("") is False
    assert luhn_validate(None) is False
    assert luhn_validate("4") is False


def test_iso8583_accepts_a_well_formed_reference():
    assert iso8583_validate_ref("OZOW-MP-2604-ABC123", 4, 32) is True


def test_iso8583_rejects_illegal_chars():
    assert iso8583_validate_ref("bad ref!!", 4, 32) is False


def test_iso8583_rejects_out_of_bounds():
    assert iso8583_validate_ref("AB", 4, 32) is False
    assert iso8583_validate_ref("A" * 40, 4, 32) is False


# --- checkout surface -------------------------------------------------------


async def _add_item(client: AsyncClient, headers: dict) -> None:
    prod = (await client.get("/api/v1/products/bantu-raw-silk-camp-shirt")).json()
    variant_id = next(v for v in prod["variants"] if v["stock"] >= 1)["id"]
    add = await client.post(
        "/api/v1/cart/items",
        json={"product_variant_id": variant_id, "quantity": 1},
        headers=headers,
    )
    assert add.status_code in (200, 201), add.text


async def _checkout(client: AsyncClient, headers: dict, **overrides) -> dict:
    body = {
        "pep_store_id": PEP_STORE_ID,
        "payment_method": "stripe",
    }
    body.update(overrides)
    res = await client.post("/api/v1/checkout", json=body, headers=headers)
    return {"status": res.status_code, "body": res.json() if res.content else {}, "raw": res}


@pytest.mark.asyncio
async def test_checkout_rejects_an_unknown_payment_method(client: AsyncClient):
    headers = await login_as(client, "customer@mpinge.test")
    await _add_item(client, headers)
    result = await _checkout(client, headers, payment_method="bitcoin")
    # Validation lives in the Pydantic Literal, so this is a 422 in every
    # environment - there is no legacy acceptance path.
    assert result["status"] == 422


@pytest.mark.asyncio
@pytest.mark.parametrize("removed", ["m-pesa", "mock", "manual"])
async def test_checkout_rejects_removed_payment_methods(client: AsyncClient, removed: str):
    headers = await login_as(client, "customer@mpinge.test")
    await _add_item(client, headers)
    result = await _checkout(client, headers, payment_method=removed)
    assert result["status"] == 422, result["raw"].text


@pytest.mark.asyncio
async def test_checkout_defaults_to_stripe_when_unspecified(client: AsyncClient):
    headers = await login_as(client, "customer@mpinge.test")
    await _add_item(client, headers)
    result = await _checkout(client, headers, payment_method=None)
    assert result["status"] == 200, result["raw"].text
    assert result["body"]["mode"] == "sandbox"  # Stripe unconfigured in tests


@pytest.mark.asyncio
async def test_checkout_ozow_returns_a_simulated_reference(client: AsyncClient):
    headers = await login_as(client, "customer@mpinge.test")
    await _add_item(client, headers)
    result = await _checkout(client, headers, payment_method="ozow")
    assert result["status"] == 200, result["raw"].text
    body = result["body"]
    assert body["mode"] == "ozow_simulated"
    assert body["reference"].startswith("OZOW-")
    # The web app must actually be able to use this URL.
    assert body["checkout_url"] == f"/checkout/ozow/{body['reference']}"


@pytest.mark.asyncio
async def test_ozow_simulated_flow_end_to_end(client: AsyncClient, db_session: AsyncSession):
    """create -> redirect URL -> return -> order paid."""
    headers = await login_as(client, "customer@mpinge.test")
    await _add_item(client, headers)
    created = await _checkout(client, headers, payment_method="ozow")
    assert created["status"] == 200, created["raw"].text
    order_id = created["body"]["order_id"]
    reference = created["body"]["reference"]

    pending = await db_session.get(Order, order_id)
    assert pending.status == "pending"

    completed = await client.post(
        f"/api/v1/checkout/ozow/{reference}/complete",
        json={"reference": reference, "status": "success"},
        headers=headers,
    )
    assert completed.status_code == 200, completed.text
    assert completed.json()["status"] == "paid"

    await db_session.refresh(pending)
    assert pending.status == "paid"


@pytest.mark.asyncio
async def test_ozow_complete_rejects_an_unknown_reference(client: AsyncClient):
    headers = await login_as(client, "customer@mpinge.test")
    res = await client.post(
        "/api/v1/checkout/ozow/OZOW-DOES-NOT-EXIST/complete",
        json={"reference": "OZOW-DOES-NOT-EXIST", "status": "success"},
        headers=headers,
    )
    assert res.status_code == 404


@pytest.mark.asyncio
async def test_ozow_complete_rejects_a_failed_return(client: AsyncClient):
    headers = await login_as(client, "customer@mpinge.test")
    await _add_item(client, headers)
    created = await _checkout(client, headers, payment_method="ozow")
    reference = created["body"]["reference"]

    res = await client.post(
        f"/api/v1/checkout/ozow/{reference}/complete",
        json={"reference": reference, "status": "failed"},
        headers=headers,
    )
    assert res.status_code == 400


@pytest.mark.asyncio
async def test_ozow_complete_is_authorization_scoped(client: AsyncClient, db_session: AsyncSession):
    """One customer cannot settle another customer's order."""
    customer = await login_as(client, "customer@mpinge.test")
    await _add_item(client, customer)
    created = await _checkout(client, customer, payment_method="ozow")
    reference = created["body"]["reference"]

    seller = await login_as(client, "seller@mpinge.test")
    res = await client.post(
        f"/api/v1/checkout/ozow/{reference}/complete",
        json={"reference": reference, "status": "success"},
        headers=seller,
    )
    assert res.status_code == 403

    order = await db_session.get(Order, created["body"]["order_id"])
    assert order.status == "pending"


# --- provider gating --------------------------------------------------------


def test_simulated_provider_is_used_in_a_sandbox(monkeypatch):
    monkeypatch.setattr(settings, "OZOW_MERCHANT_ID", "")
    monkeypatch.setattr(settings, "OZOW_API_KEY", "")
    monkeypatch.setattr(settings, "APP_ENV", "local")
    assert isinstance(resolve_ozow_provider(), SimulatedOzowProvider)


@pytest.mark.parametrize("environment", ["production", "staging", "prod"])
def test_simulated_provider_is_unreachable_outside_a_sandbox(monkeypatch, environment):
    monkeypatch.setattr(settings, "OZOW_MERCHANT_ID", "")
    monkeypatch.setattr(settings, "OZOW_API_KEY", "")
    monkeypatch.setattr(settings, "APP_ENV", environment)
    with pytest.raises(OzowUnavailable):
        resolve_ozow_provider()


def test_configured_credentials_select_the_live_adapter(monkeypatch):
    monkeypatch.setattr(settings, "OZOW_MERCHANT_ID", "merchant-1")
    monkeypatch.setattr(settings, "OZOW_API_KEY", "key-1")
    assert isinstance(resolve_ozow_provider(), LiveOzowProvider)


@pytest.mark.asyncio
async def test_live_adapter_is_a_documented_stub(monkeypatch):
    """The live path must fail loudly, never fall back to the simulation."""
    monkeypatch.setattr(settings, "OZOW_MERCHANT_ID", "merchant-1")
    monkeypatch.setattr(settings, "OZOW_API_KEY", "key-1")
    provider = resolve_ozow_provider()

    with pytest.raises(NotImplementedError) as excinfo:
        await provider.create_checkout(reference="OZOW-X", amount=100, return_url="http://x")
    message = str(excinfo.value)
    assert "OZOW_MERCHANT_ID" in message
    assert "OZOW_API_KEY" in message
    assert "create_checkout" in message
    assert "verify_return" in message
    assert "docs/ozow-go-live.md" in message

    with pytest.raises(NotImplementedError):
        await provider.verify_return({"reference": "OZOW-X"})


# --- sandbox payment simulation --------------------------------------------


@pytest.mark.asyncio
async def test_mock_pay_is_unavailable_outside_a_sandbox(client: AsyncClient, monkeypatch):
    monkeypatch.setattr(settings, "APP_ENV", "production")
    headers = await login_as(client, "customer@mpinge.test")
    order = (
        await client.get("/api/v1/orders", headers=headers)
    ).json()[0]
    res = await client.post(f"/api/v1/checkout/mock-pay/{order['id']}", headers=headers)
    assert res.status_code == 403


@pytest.mark.asyncio
async def test_mock_pay_records_a_stripe_payment_not_a_mock_one(
    client: AsyncClient, db_session: AsyncSession, monkeypatch
):
    monkeypatch.setattr(settings, "APP_ENV", "local")
    headers = await login_as(client, "customer@mpinge.test")
    await _add_item(client, headers)
    created = await _checkout(client, headers, payment_method="stripe")
    order_id = created["body"]["order_id"]

    res = await client.post(f"/api/v1/checkout/mock-pay/{order_id}", headers=headers)
    assert res.status_code == 200, res.text

    from app.models.payment import Payment

    payment = (
        await db_session.execute(select(Payment).where(Payment.order_id == order_id))
    ).scalar_one()
    # The simulation must not invent a third payment method.
    assert payment.method == "stripe"
    assert payment.status == "paid"
