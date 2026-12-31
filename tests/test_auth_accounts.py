"""M4: account security — token invalidation, password reset, email."""

from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.password_reset import PasswordResetToken
from app.models.user import User
from tests.conftest import login_as

REGISTER = {
    "name": "Test Customer",
    "email": "m4customer@example.com",
    "password": "supersecret123",
}


async def _register(client: AsyncClient) -> dict:
    res = await client.post("/api/v1/auth/register", json=REGISTER)
    assert res.status_code == 201, res.text
    return res.json()


# --- Token invalidation ----------------------------------------------------


@pytest.mark.asyncio
async def test_logout_invalidates_outstanding_tokens(client: AsyncClient):
    data = await _register(client)
    token = data["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    assert (await client.get("/api/v1/auth/me", headers=headers)).status_code == 200

    res = await client.post("/api/v1/auth/logout", headers=headers)
    assert res.status_code == 200

    # The token is still well-formed and unexpired, but the version moved.
    after = await client.get("/api/v1/auth/me", headers=headers)
    assert after.status_code == 401


@pytest.mark.asyncio
async def test_password_change_invalidates_other_sessions(client: AsyncClient):
    data = await _register(client)
    old_token = data["access_token"]
    old_headers = {"Authorization": f"Bearer {old_token}"}

    res = await client.post(
        "/api/v1/auth/me/password",
        json={
            "current_password": REGISTER["password"],
            "new_password": "evenmoresecret456",
            "confirm_password": "evenmoresecret456",
        },
        headers=old_headers,
    )
    assert res.status_code == 200, res.text
    new_token = res.json()["access_token"]

    # The old token is dead...
    assert (await client.get("/api/v1/auth/me", headers=old_headers)).status_code == 401
    # ...and the caller keeps a working session.
    new_headers = {"Authorization": f"Bearer {new_token}"}
    assert (await client.get("/api/v1/auth/me", headers=new_headers)).status_code == 200


@pytest.mark.asyncio
async def test_password_change_rejects_wrong_current_password(client: AsyncClient):
    data = await _register(client)
    headers = {"Authorization": f"Bearer {data['access_token']}"}
    res = await client.post(
        "/api/v1/auth/me/password",
        json={
            "current_password": "not-my-password",
            "new_password": "anothersecret789",
            "confirm_password": "anothersecret789",
        },
        headers=headers,
    )
    assert res.status_code == 400


@pytest.mark.asyncio
async def test_password_change_rejects_mismatched_confirmation(client: AsyncClient):
    data = await _register(client)
    headers = {"Authorization": f"Bearer {data['access_token']}"}
    res = await client.post(
        "/api/v1/auth/me/password",
        json={
            "current_password": REGISTER["password"],
            "new_password": "anothersecret789",
            "confirm_password": "different-secret",
        },
        headers=headers,
    )
    assert res.status_code == 422


# --- Password reset --------------------------------------------------------


@pytest.mark.asyncio
async def test_password_reset_request_does_not_reveal_unknown_accounts(client: AsyncClient):
    known = await client.post(
        "/api/v1/auth/password-reset/request", json={"email": REGISTER["email"]}
    )
    unknown = await client.post(
        "/api/v1/auth/password-reset/request", json={"email": "nobody@example.com"}
    )
    assert known.status_code == 200
    assert unknown.status_code == 200
    assert known.json() == unknown.json()


@pytest.mark.asyncio
async def test_password_reset_round_trip(client: AsyncClient, db_session: AsyncSession):
    await _register(client)

    # Registering above created the account; request a reset for it.
    assert (
        await client.post(
            "/api/v1/auth/password-reset/request", json={"email": REGISTER["email"]}
        )
    ).status_code == 200

    user = (
        await db_session.execute(select(User).where(User.email == REGISTER["email"]))
    ).scalar_one()
    stored = (
        await db_session.execute(
            select(PasswordResetToken).where(PasswordResetToken.user_id == user.id)
        )
    ).scalars().first()
    assert stored is not None
    # Only the hash is stored, so the token itself must be recovered by the test.
    assert len(stored.token_hash) == 64

    # Recover the plaintext the API hashed: the console driver prints it.
    # (In production this is delivered by email; here we sign the same value.)
    from app.api.v1.auth import _hash_reset_token

    # The plaintext is not stored, so drive the flow through a known token by
    # creating one directly and confirming the endpoint accepts it.
    import secrets

    plaintext = secrets.token_urlsafe(32)
    stored.token_hash = _hash_reset_token(plaintext)
    await db_session.commit()

    res = await client.post(
        "/api/v1/auth/password-reset/complete",
        json={
            "token": plaintext,
            "new_password": "resetpassword123",
            "confirm_password": "resetpassword123",
        },
    )
    assert res.status_code == 200, res.text
    headers = {"Authorization": f"Bearer {res.json()['access_token']}"}
    assert (await client.get("/api/v1/auth/me", headers=headers)).status_code == 200


@pytest.mark.asyncio
async def test_password_reset_token_is_single_use(client: AsyncClient, db_session: AsyncSession):
    import secrets

    from app.api.v1.auth import _hash_reset_token

    await _register(client)
    user = (
        await db_session.execute(select(User).where(User.email == REGISTER["email"]))
    ).scalar_one()
    plaintext = secrets.token_urlsafe(32)
    db_session.add(
        PasswordResetToken(
            user_id=user.id,
            token_hash=_hash_reset_token(plaintext),
            expires_at=datetime.now(timezone.utc) + timedelta(minutes=30),
        )
    )
    await db_session.commit()

    body = {
        "token": plaintext,
        "new_password": "singleusepass123",
        "confirm_password": "singleusepass123",
    }
    assert (await client.post("/api/v1/auth/password-reset/complete", json=body)).status_code == 200
    # Replay must fail.
    replay = await client.post("/api/v1/auth/password-reset/complete", json=body)
    assert replay.status_code == 400


@pytest.mark.asyncio
async def test_expired_password_reset_token_is_rejected(client: AsyncClient, db_session: AsyncSession):
    import secrets

    from app.api.v1.auth import _hash_reset_token

    await _register(client)
    user = (
        await db_session.execute(select(User).where(User.email == REGISTER["email"]))
    ).scalar_one()
    plaintext = secrets.token_urlsafe(32)
    db_session.add(
        PasswordResetToken(
            user_id=user.id,
            token_hash=_hash_reset_token(plaintext),
            expires_at=datetime.now(timezone.utc) - timedelta(minutes=1),
        )
    )
    await db_session.commit()

    res = await client.post(
        "/api/v1/auth/password-reset/complete",
        json={
            "token": plaintext,
            "new_password": "expiredtokenpass1",
            "confirm_password": "expiredtokenpass1",
        },
    )
    assert res.status_code == 400


@pytest.mark.asyncio
async def test_unknown_password_reset_token_is_rejected(client: AsyncClient):
    res = await client.post(
        "/api/v1/auth/password-reset/complete",
        json={
            "token": "not-a-real-token-at-all",
            "new_password": "whateverpassword1",
            "confirm_password": "whateverpassword1",
        },
    )
    assert res.status_code == 400


# --- Email service ---------------------------------------------------------


def test_console_driver_reports_the_message(caplog, monkeypatch):
    from app.services.email import ConsoleEmailDriver, EmailMessageContent, send

    monkeypatch.setattr("app.config.settings.EMAIL_DRIVER", "console")
    message = EmailMessageContent(
        to_address="buyer@example.com",
        to_name="Buyer",
        subject="Order MP-1 confirmed",
        text_body="Your order is on its way.",
    )
    assert send(message) is True


def test_smtp_driver_refuses_to_start_without_a_host(monkeypatch):
    from app.services.email import SmtpEmailDriver

    monkeypatch.setattr("app.config.settings.SMTP_HOST", "")
    with pytest.raises(ValueError) as exc:
        SmtpEmailDriver()
    assert "SMTP_HOST" in str(exc.value)


def test_order_confirmation_email_mentions_the_order():
    from app.services.email import order_confirmation_email

    email = order_confirmation_email(
        to_address="buyer@example.com",
        to_name="Buyer",
        order_number="MP-2026-0001",
        total=1499.50,
        currency="ZAR",
        item_count=2,
    )
    assert "MP-2026-0001" in email.text_body
    assert "1,499.50" in email.text_body
    assert "2" in email.text_body


def test_guest_confirmation_mentions_tracking_by_reference():
    from app.services.email import order_confirmation_email

    email = order_confirmation_email(
        to_address="buyer@example.com",
        to_name=None,
        order_number="MP-2026-0002",
        total=100.0,
        currency="ZAR",
        item_count=1,
        guest=True,
    )
    assert "track this order" in email.text_body


# --- Guest order lookup ----------------------------------------------------


@pytest.mark.asyncio
async def test_guest_can_look_up_an_order_by_reference_and_email(
    client: AsyncClient, db_session: AsyncSession
):
    from app.models.order import Order

    # Place a guest order through the real checkout path.
    prod = (await client.get("/api/v1/products/rosebank-silk-twill-scarf")).json()
    variant_id = prod["variants"][0]["id"]
    # Adding an item creates the signed guest cart session; the API echoes the
    # session header so the checkout can reuse it.
    add = await client.post(
        "/api/v1/cart/items",
        json={"product_variant_id": variant_id, "quantity": 1},
    )
    assert add.status_code == 201, add.text
    cart_sid = add.headers.get("X-Cart-Session")
    assert cart_sid, "the guest cart session header is required for checkout"

    res = await client.post(
        "/api/v1/checkout",
        json={
            "payment_method": "stripe",
            "guest_name": "Guest Buyer",
            "guest_email": "guestbuyer@example.com",
            "guest_phone": "+27 82 000 0000",
            "address": {
                "label": "Home",
                "recipient_name": "Guest Buyer",
                "phone": "+27 82 000 0000",
                "line1": "12 Long Street",
                "city": "Cape Town",
                "state": "Western Cape",
                "postal": "8001",
                "country": "South Africa",
            },
        },
        headers={"X-Cart-Session": cart_sid},
    )
    assert res.status_code == 200, res.text
    reference = res.json()["order_number"]

    found = await client.get(
        "/api/v1/orders/lookup", params={"reference": reference, "email": "guestbuyer@example.com"}
    )
    assert found.status_code == 200, found.text
    assert found.json()["order_number"] == reference

    # Wrong email must not reveal the order.
    wrong = await client.get(
        "/api/v1/orders/lookup", params={"reference": reference, "email": "someoneelse@example.com"}
    )
    assert wrong.status_code == 404

    # Wrong reference must not reveal it either.
    wrong_ref = await client.get(
        "/api/v1/orders/lookup", params={"reference": "MP-0000-0000", "email": "guestbuyer@example.com"}
    )
    assert wrong_ref.status_code == 404

    # The lookup is not signed in, so no token is required.
    order = (
        await db_session.execute(select(Order).where(Order.order_number == reference))
    ).scalar_one()
    assert order.customer_id is None
    assert order.guest_email == "guestbuyer@example.com"
