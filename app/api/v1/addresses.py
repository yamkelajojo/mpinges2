from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.database import get_db
from app.models.address import Address
from app.models.user import User
from app.schemas import AddressIn, AddressOut
from app.services.geocoder import geocode_address

router = APIRouter(prefix="/addresses", tags=["addresses"])


@router.get("", response_model=list[AddressOut])
async def list_addresses(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(
        select(Address).where(Address.user_id == user.id).order_by(Address.is_default.desc(), Address.id.desc())
    )
    return [AddressOut.model_validate(a) for a in res.scalars().all()]


@router.post("", response_model=AddressOut, status_code=201)
async def create_address(
    payload: AddressIn,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    lat, lng = geocode_address(city=payload.city, state=payload.state, line1=payload.line1)
    if payload.lat is not None and payload.lng is not None:
        lat, lng = payload.lat, payload.lng
    if payload.is_default:
        await db.execute(update(Address).where(Address.user_id == user.id).values(is_default=False))
    addr = Address(
        user_id=user.id,
        label=payload.label,
        recipient_name=payload.recipient_name or user.name,
        phone=payload.phone or user.phone,
        line1=payload.line1,
        line2=payload.line2,
        city=payload.city,
        state=payload.state,
        postal=payload.postal,
        country=payload.country,
        lat=lat,
        lng=lng,
        is_default=payload.is_default,
    )
    db.add(addr)
    await db.commit()
    await db.refresh(addr)
    return AddressOut.model_validate(addr)


@router.patch("/{address_id}", response_model=AddressOut)
async def update_address(
    address_id: int,
    payload: AddressIn,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(select(Address).where(Address.id == address_id, Address.user_id == user.id))
    addr = res.scalar_one_or_none()
    if not addr:
        raise HTTPException(status_code=404, detail="Address not found.")
    lat, lng = geocode_address(city=payload.city, state=payload.state, line1=payload.line1)
    if payload.lat is not None and payload.lng is not None:
        lat, lng = payload.lat, payload.lng
    if payload.is_default:
        await db.execute(update(Address).where(Address.user_id == user.id).values(is_default=False))
    for k, v in payload.model_dump().items():
        setattr(addr, k, v)
    addr.lat = lat
    addr.lng = lng
    await db.commit()
    await db.refresh(addr)
    return AddressOut.model_validate(addr)


@router.delete("/{address_id}")
async def delete_address(
    address_id: int,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(select(Address).where(Address.id == address_id, Address.user_id == user.id))
    addr = res.scalar_one_or_none()
    if not addr:
        raise HTTPException(status_code=404, detail="Address not found.")
    await db.delete(addr)
    await db.commit()
    return {"ok": True}
