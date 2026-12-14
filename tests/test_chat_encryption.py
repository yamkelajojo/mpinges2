import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.chat import ChatMessage
from app.models.order import Order
from app.services.encryption import MessageEncryption
from tests.conftest import login_as


@pytest.mark.asyncio
async def test_chat_stored_encrypted_at_rest_and_decrypted_for_participant(
    client: AsyncClient, db_session: AsyncSession
):
    headers = await login_as(client, "customer@mpinge.test")
    order = (await db_session.execute(select(Order).where(Order.order_number == "MP-2604-8A41F2"))).scalar_one()

    secret_text = "My private gate code is 4829# — please leave with concierge."
    send = await client.post(f"/api/v1/orders/{order.id}/chat", headers=headers, json={"body": secret_text})
    assert send.status_code == 201
    msg_id = send.json()["id"]
    assert send.json()["body"] == secret_text

    # Inspect raw DB row — plaintext MUST NOT exist
    raw = await db_session.get(ChatMessage, msg_id)
    assert raw is not None
    assert secret_text not in raw.ciphertext
    assert "4829" not in raw.ciphertext
    assert raw.iv
    assert not hasattr(raw, "body")
    assert not hasattr(raw, "plaintext")

    # Decrypt via GET as staff
    seller_headers = await login_as(client, "seller@mpinge.test")
    msgs = (await client.get(f"/api/v1/orders/{order.id}/chat", headers=seller_headers)).json()
    assert any(m["body"] == secret_text for m in msgs)


@pytest.mark.asyncio
async def test_non_participant_cannot_read_or_send_chat(client: AsyncClient, db_session: AsyncSession):
    reg = await client.post(
        "/api/v1/auth/register",
        json={"name": "Outsider", "email": "outsider@example.com", "password": "password123"},
    )
    other_headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}
    order = (await db_session.execute(select(Order).where(Order.order_number == "MP-2604-8A41F2"))).scalar_one()

    assert (await client.get(f"/api/v1/orders/{order.id}/chat", headers=other_headers)).status_code == 403
    assert (
        await client.post(f"/api/v1/orders/{order.id}/chat", headers=other_headers, json={"body": "peek"})
    ).status_code == 403


def test_aes_gcm_roundtrip_uses_unique_nonces():
    enc = MessageEncryption("unit-test-key-32-bytes-minimum!!")
    ct1, iv1 = enc.encrypt("hello atelier")
    ct2, iv2 = enc.encrypt("hello atelier")
    assert iv1 != iv2
    assert ct1 != ct2
    assert enc.decrypt(ct1, iv1) == "hello atelier"
    assert enc.decrypt(ct2, iv2) == "hello atelier"
