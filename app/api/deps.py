from uuid import uuid4
from fastapi import Depends, HTTPException, Request, Response, status
from fastapi.security import OAuth2PasswordBearer
from itsdangerous import BadSignature, URLSafeSerializer
import jwt
from jwt import InvalidTokenError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import get_db
from app.models.user import User
from app.services.security import ALGORITHM

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/token", auto_error=False)
COOKIE_NAME = "mpinges_cart_sid"
AUTH_COOKIE = "mpinges_token"


def _serializer() -> URLSafeSerializer:
    return URLSafeSerializer(settings.SECRET_KEY, salt="mpinges-cart-session")


def get_or_create_session_id(request: Request, response: Response) -> str:
    raw = request.cookies.get(COOKIE_NAME) or request.headers.get("X-Cart-Session")
    if raw:
        try:
            return str(_serializer().loads(raw))
        except BadSignature:
            pass
    sid = uuid4().hex
    signed = _serializer().dumps(sid)
    response.set_cookie(
        key=COOKIE_NAME,
        value=signed,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite="lax",
        max_age=60 * 60 * 24 * 30,
        path="/",
    )
    response.headers["X-Cart-Session"] = signed
    return sid


def read_session_id(request: Request) -> str | None:
    raw = request.cookies.get(COOKIE_NAME) or request.headers.get("X-Cart-Session")
    if not raw:
        return None
    try:
        return str(_serializer().loads(raw))
    except BadSignature:
        return None


def _extract_token(request: Request, bearer_token: str | None) -> str | None:
    if bearer_token:
        return bearer_token
    return request.cookies.get(AUTH_COOKIE)


async def get_optional_user(
    request: Request,
    token: str | None = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db),
) -> User | None:
    raw_token = _extract_token(request, token)
    if not raw_token:
        return None
    try:
        payload = jwt.decode(raw_token, settings.SECRET_KEY, algorithms=[ALGORITHM], options={"require": ["exp"]})
        user_id = int(payload["sub"])
    except (InvalidTokenError, ValueError, KeyError):
        return None
    res = await db.execute(select(User).where(User.id == user_id))
    user = res.scalar_one_or_none()
    if not user or not user.is_active:
        return None
    return user


async def get_current_user(
    request: Request,
    token: str | None = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    raw_token = _extract_token(request, token)
    if not raw_token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    try:
        payload = jwt.decode(raw_token, settings.SECRET_KEY, algorithms=[ALGORITHM], options={"require": ["exp"]})
        user_id = int(payload["sub"])
    except (InvalidTokenError, ValueError, KeyError):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
    res = await db.execute(select(User).where(User.id == user_id))
    user = res.scalar_one_or_none()
    if not user or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
    return user


def require_roles(*roles: str):
    async def checker(user: User = Depends(get_current_user)) -> User:
        if user.role not in roles:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden")
        return user

    return checker


STAFF_ROLES = ("seller", "supervisor", "developer")
OWNER_ROLES = ("seller", "developer")
