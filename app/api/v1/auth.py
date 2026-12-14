import threading
import time
from collections import defaultdict, deque

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import AUTH_COOKIE, get_current_user, read_session_id
from app.config import settings
from app.database import get_db
from app.models.cart import Cart, CartItem
from app.models.user import User
from app.schemas import LoginIn, RegisterIn, TokenOut, UserOut, UserUpdateIn
from app.services.security import create_access_token, hash_password, verify_password

router = APIRouter(prefix="/auth", tags=["auth"])

_LOGIN_WINDOW_SECONDS = 15 * 60
_LOGIN_MAX_FAILURES = 8
_login_failures: dict[str, deque[float]] = defaultdict(deque)
_login_lock = threading.Lock()


def _login_key(request: Request, email: str) -> str:
    client = request.client.host if request.client else "unknown"
    return f"{client}:{email.lower().strip()}"


def _check_login_rate(request: Request, email: str) -> str:
    key = _login_key(request, email)
    now = time.monotonic()
    with _login_lock:
        attempts = _login_failures[key]
        while attempts and now - attempts[0] > _LOGIN_WINDOW_SECONDS:
            attempts.popleft()
        if len(attempts) >= _LOGIN_MAX_FAILURES:
            raise HTTPException(status_code=429, detail="Too many sign-in attempts. Try again later.")
    return key


def _record_login_failure(key: str) -> None:
    with _login_lock:
        _login_failures[key].append(time.monotonic())


def _clear_login_failures(key: str) -> None:
    with _login_lock:
        _login_failures.pop(key, None)


async def _merge_guest_cart(db: AsyncSession, request: Request, user: User) -> None:
    sid = read_session_id(request)
    if not sid:
        return
    gres = await db.execute(
        select(Cart)
        .options(selectinload(Cart.items))
        .where(Cart.session_id == sid, Cart.user_id.is_(None))
        .order_by(Cart.id)
        .limit(1)
    )
    guest_cart = gres.scalar_one_or_none()
    if not guest_cart or not guest_cart.items:
        return
    ures = await db.execute(
        select(Cart)
        .options(selectinload(Cart.items))
        .where(Cart.user_id == user.id)
        .order_by(Cart.id)
        .limit(1)
    )
    user_cart = ures.scalar_one_or_none()
    if not user_cart:
        guest_cart.user_id = user.id
        guest_cart.session_id = None
    else:
        existing = {i.product_variant_id: i for i in user_cart.items}
        for gi in list(guest_cart.items):
            if gi.product_variant_id in existing:
                existing[gi.product_variant_id].quantity += gi.quantity
                await db.delete(gi)
            else:
                db.add(CartItem(cart_id=user_cart.id, product_variant_id=gi.product_variant_id, quantity=gi.quantity))
                await db.delete(gi)
        await db.delete(guest_cart)
    await db.commit()


def _issue_token_response(response: Response, user: User) -> TokenOut:
    token = create_access_token(user.id, user.role)
    response.set_cookie(
        key=AUTH_COOKIE,
        value=token,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite="lax",
        max_age=60 * 60 * 24 * 7,
        path="/",
    )
    return TokenOut(access_token=token, user=UserOut.model_validate(user))


@router.post("/register", response_model=TokenOut, status_code=status.HTTP_201_CREATED)
async def register(
    payload: RegisterIn,
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
):
    email = payload.email.lower().strip()
    existing = await db.execute(select(User).where(User.email == email))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="An account with that email already exists.")
    user = User(
        name=payload.name.strip(),
        email=email,
        phone=payload.phone,
        password_hash=hash_password(payload.password),
        role="customer",  # Public registration is strictly customer-only
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    await _merge_guest_cart(db, request, user)
    return _issue_token_response(response, user)


@router.post("/token", response_model=TokenOut)
async def login_token(
    request: Request,
    response: Response,
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: AsyncSession = Depends(get_db),
):
    email = form_data.username.lower().strip()
    rate_key = _check_login_rate(request, email)
    res = await db.execute(select(User).where(User.email == email))
    user = res.scalar_one_or_none()
    if not user or not verify_password(form_data.password, user.password_hash):
        _record_login_failure(rate_key)
        raise HTTPException(status_code=401, detail="Invalid email or password.")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account is disabled.")
    _clear_login_failures(rate_key)
    await _merge_guest_cart(db, request, user)
    return _issue_token_response(response, user)


@router.post("/login", response_model=TokenOut)
async def login_json(
    payload: LoginIn,
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
):
    email = payload.email.lower().strip()
    rate_key = _check_login_rate(request, email)
    res = await db.execute(select(User).where(User.email == email))
    user = res.scalar_one_or_none()
    if not user or not verify_password(payload.password, user.password_hash):
        _record_login_failure(rate_key)
        raise HTTPException(status_code=401, detail="Invalid email or password.")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account is disabled.")
    _clear_login_failures(rate_key)
    await _merge_guest_cart(db, request, user)
    return _issue_token_response(response, user)


@router.post("/logout")
async def logout(response: Response):
    response.delete_cookie(AUTH_COOKIE, path="/")
    return {"ok": True}


@router.get("/me", response_model=UserOut)
async def me(user: User = Depends(get_current_user)):
    return UserOut.model_validate(user)


@router.patch("/me", response_model=UserOut)
async def update_me(
    payload: UserUpdateIn,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if payload.name is not None:
        user.name = payload.name.strip()
    if payload.phone is not None:
        user.phone = payload.phone.strip() or None
    await db.commit()
    await db.refresh(user)
    return UserOut.model_validate(user)
