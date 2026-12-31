from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect
import jwt
from jwt import InvalidTokenError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import AUTH_COOKIE, STAFF_ROLES, _load_user, get_current_user
from app.config import settings
from app.database import AsyncSessionLocal, get_db
from app.models.chat import ChatMessage
from app.models.notification import Notification
from app.models.order import Order
from app.models.user import User
from app.schemas import ChatMessageIn, ChatMessageOut
from app.services.encryption import encryption_service
from app.services.security import ALGORITHM, decode_token
from app.services.ws_manager import ws_manager

router = APIRouter(tags=["chat"])


def _can_access_order_chat(user: User, order: Order) -> bool:
    if user.role in STAFF_ROLES:
        return True
    return order.customer_id is not None and order.customer_id == user.id


def _serialize_message(msg: ChatMessage) -> ChatMessageOut:
    plaintext = encryption_service.decrypt(msg.ciphertext, msg.iv)
    return ChatMessageOut(
        id=msg.id,
        order_id=msg.order_id,
        sender_id=msg.sender_id,
        sender_name=msg.sender.name if msg.sender else "Member",
        sender_role=msg.sender_role,
        body=plaintext,
        encrypted=True,
        created_at=msg.created_at,
    )


@router.get("/orders/{order_id}/chat", response_model=list[ChatMessageOut])
async def list_chat_messages(
    order_id: int,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    ores = await db.execute(select(Order).where(Order.id == order_id))
    order = ores.scalar_one_or_none()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found.")
    if not _can_access_order_chat(user, order):
        raise HTTPException(status_code=403, detail="Forbidden")

    res = await db.execute(
        select(ChatMessage)
        .options(selectinload(ChatMessage.sender))
        .where(ChatMessage.order_id == order_id)
        .order_by(ChatMessage.created_at.asc(), ChatMessage.id.asc())
    )
    return [_serialize_message(m) for m in res.scalars().all()]


@router.post("/orders/{order_id}/chat", response_model=ChatMessageOut, status_code=201)
async def send_chat_message(
    order_id: int,
    payload: ChatMessageIn,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    ores = await db.execute(select(Order).where(Order.id == order_id))
    order = ores.scalar_one_or_none()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found.")
    if not _can_access_order_chat(user, order):
        raise HTTPException(status_code=403, detail="Forbidden")

    ciphertext, iv = encryption_service.encrypt(payload.body.strip())
    msg = ChatMessage(
        order_id=order.id,
        sender_id=user.id,
        sender_role=user.role,
        ciphertext=ciphertext,
        iv=iv,
    )
    db.add(msg)

    # Notify customer when staff replies
    if user.role in STAFF_ROLES and order.customer_id and order.customer_id != user.id:
        db.add(
            Notification(
                user_id=order.customer_id,
                type="chat_message",
                title=f"New concierge note — {order.order_number}",
                body=f"{user.name} sent you an encrypted message regarding your order.",
                data={"order_id": order.id, "order_number": order.order_number},
            )
        )

    await db.commit()
    res = await db.execute(
        select(ChatMessage).options(selectinload(ChatMessage.sender)).where(ChatMessage.id == msg.id)
    )
    saved = res.scalar_one()
    out = _serialize_message(saved)

    # Broadcast over WebSocket (best-effort)
    await ws_manager.broadcast(
        order_id,
        {"event": "chat.message", "message": out.model_dump(mode="json")},
    )
    return out


@router.websocket("/ws/orders/{order_id}/chat")
async def order_chat_ws(websocket: WebSocket, order_id: int):
    """Authenticate the chat socket from the HttpOnly cookie or a Bearer header.

    Browsers authenticate from the cookie: it is sent automatically and is not
    readable by script. Native apps have no cookie jar, so they send the token
    in the Authorization header instead — header transport is not logged the way
    a query string is.

    The query string is deliberately accepted by neither. A token there ends up
    in proxy access logs, browser history and any Referer header, which is why
    the mobile client was moved off ``?token=`` in P3.2.
    """
    token = websocket.cookies.get(AUTH_COOKIE)
    if not token:
        auth_header = websocket.headers.get("authorization", "")
        if auth_header.lower().startswith("bearer "):
            token = auth_header[7:].strip()
    if not token:
        await websocket.close(code=4401)
        return
    payload = decode_token(token)
    if payload is None:
        await websocket.close(code=4401)
        return

    async with AsyncSessionLocal() as db:
        user = await _load_user(db, payload)
        order = await db.get(Order, order_id)
        if not user or not user.is_active or not order or not _can_access_order_chat(user, order):
            await websocket.close(code=4403)
            return

    await ws_manager.connect(order_id, websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        ws_manager.disconnect(order_id, websocket)
