import asyncio
import hashlib
import secrets
import threading
import time
from collections import defaultdict, deque

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import (
    AUTH_COOKIE,
    get_current_user,
    get_current_user_optional,
    read_session_id,
)
from app.config import settings
from app.database import get_db
from app.models.cart import Cart, CartItem
from app.models.password_reset import PasswordResetToken
from app.models.user import User
from app.schemas import (
    LoginIn,
    PasswordChangeIn,
    PasswordResetCompleteIn,
    PasswordResetRequestIn,
    RegisterIn,
    TokenOut,
    UserOut,
    UserUpdateIn,
)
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
    token = create_access_token(user.id, user.role, token_version=user.token_version)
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
async def logout(
    response: Response,
    request: Request,
    user: User | None = Depends(get_current_user_optional),
    db: AsyncSession = Depends(get_db),
):
    # Clear the cookie, and also invalidate every token still in flight. The
    # cookie is not the only copy a token can exist in.
    if user is not None:
        user.token_version += 1
        await db.commit()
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


@router.post("/me/password")
async def change_password(
    payload: PasswordChangeIn,
    response: Response,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Change the password and invalidate every other session.

    The caller is re-issued a token for the current session so they are not
    logged out of the page they are on; every older token dies with the bump.
    """
    if not verify_password(payload.current_password, user.password_hash):
        raise HTTPException(status_code=400, detail="Current password is incorrect.")
    if payload.new_password != payload.confirm_password:
        raise HTTPException(status_code=422, detail="The new passwords do not match.")
    if len(payload.new_password) < 8:
        raise HTTPException(status_code=422, detail="The new password must be at least 8 characters.")

    user.password_hash = hash_password(payload.new_password)
    user.token_version += 1
    await db.commit()
    await db.refresh(user)
    return _issue_token_response(response, user)


# --- Password reset --------------------------------------------------------
#
# Reset tokens are stored hashed with a 30-minute expiry and are single use.
# The request endpoint always answers the same way whether or not the address
# belongs to an account, so it cannot be used to enumerate customers.

RESET_TOKEN_TTL_SECONDS = 30 * 60


def _hash_reset_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


@router.post("/password-reset/request")
async def request_password_reset(
    payload: PasswordResetRequestIn,
    db: AsyncSession = Depends(get_db),
):
    from app.models.user import User as UserModel
    from app.services.email import send_password_reset

    email = payload.email.lower().strip()
    res = await db.execute(select(UserModel).where(UserModel.email == email))
    user = res.scalar_one_or_none()
    if user is not None and user.is_active:
        token = secrets.token_urlsafe(32)
        from datetime import datetime, timedelta, timezone

        db.add(
            PasswordResetToken(
                user_id=user.id,
                token_hash=_hash_reset_token(token),
                expires_at=datetime.now(timezone.utc) + timedelta(seconds=RESET_TOKEN_TTL_SECONDS),
            )
        )
        await db.commit()

        reset_url = f"{settings.APP_URL.rstrip('/')}/reset-password?token={token}"
        await asyncio.to_thread(
            send_password_reset,
            to_address=user.email,
            to_name=user.name,
            reset_url=reset_url,
        )

    # Same response either way: no account enumeration.
    return {"ok": True, "detail": "If that address belongs to an account, a reset link has been sent."}


@router.post("/password-reset/complete")
async def complete_password_reset(
    payload: PasswordResetCompleteIn,
    response: Response,
    db: AsyncSession = Depends(get_db),
):
    from datetime import datetime, timezone

    from app.models.password_reset import PasswordResetToken as PRT
    from app.models.user import User as UserModel

    token_hash = _hash_reset_token(payload.token)
    res = await db.execute(select(PRT).where(PRT.token_hash == token_hash))
    reset = res.scalar_one_or_none()
    if reset is None or reset.used_at is not None:
        raise HTTPException(status_code=400, detail="That reset link is no longer valid.")
    if reset.expires_at.replace(tzinfo=timezone.utc) < datetime.now(timezone.utc):
        raise HTTPException(status_code=400, detail="That reset link has expired.")

    if payload.new_password != payload.confirm_password:
        raise HTTPException(status_code=422, detail="The passwords do not match.")

    user = await db.get(UserModel, reset.user_id)
    if user is None or not user.is_active:
        raise HTTPException(status_code=400, detail="That reset link is no longer valid.")

    user.password_hash = hash_password(payload.new_password)
    # Changing the password invalidates every session, including any attacker's.
    user.token_version += 1
    reset.used_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(user)
    return _issue_token_response(response, user)
