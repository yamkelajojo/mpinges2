from datetime import datetime
from typing import Any, Literal
from typing import Annotated
from pydantic import BaseModel, ConfigDict, EmailStr, Field

EmailField = Annotated[str, Field(min_length=5, max_length=255, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")]

#: The complete payment surface. Anything else is rejected with 422 by
#: FastAPI's validation layer, in every environment - there is no legacy
#: acceptance path for removed methods.
PaymentMethod = Literal["stripe", "ozow"]


# --- Auth & User ---
class RegisterIn(BaseModel):
    name: str = Field(min_length=2, max_length=255)
    email: EmailField
    password: str = Field(min_length=10, max_length=72)
    phone: str | None = None


class LoginIn(BaseModel):
    email: EmailField
    password: str


class UserUpdateIn(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=255)
    phone: str | None = None


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    email: str
    phone: str | None = None
    role: str
    is_active: bool = True
    created_at: datetime


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# --- Address ---
class AddressIn(BaseModel):
    label: str | None = "Home"
    recipient_name: str | None = None
    phone: str | None = None
    line1: str = Field(min_length=2, max_length=255)
    line2: str | None = None
    city: str = Field(min_length=2, max_length=120)
    state: str | None = None
    postal: str = Field(min_length=2, max_length=32)
    country: str = "South Africa"
    is_default: bool = False
    # Optional pin dropped on the map; when present the server skips geocoding.
    lat: float | None = Field(default=None, ge=-90, le=90)
    lng: float | None = Field(default=None, ge=-180, le=180)


class AddressOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    user_id: int | None = None
    label: str | None = None
    recipient_name: str | None = None
    phone: str | None = None
    line1: str
    line2: str | None = None
    city: str
    state: str | None = None
    postal: str
    country: str
    lat: float | None = None
    lng: float | None = None
    is_default: bool = False


# --- Product & Variant ---
class VariantIn(BaseModel):
    sku: str = Field(min_length=2, max_length=64)
    size: str = Field(min_length=1, max_length=16)
    color_name: str = Field(min_length=1, max_length=64)
    color_hex: str | None = None
    price: float = Field(gt=0)
    stock: int = Field(ge=0, default=0)
    image: str | None = None


class VariantUpdateIn(BaseModel):
    sku: str | None = Field(default=None, min_length=2, max_length=64)
    size: str | None = Field(default=None, min_length=1, max_length=16)
    color_name: str | None = Field(default=None, min_length=1, max_length=64)
    color_hex: str | None = None
    price: float | None = Field(default=None, gt=0)
    stock: int | None = Field(default=None, ge=0)
    image: str | None = None


class VariantOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    product_id: int
    sku: str
    size: str
    color_name: str
    color_hex: str | None = None
    price: float
    stock: int
    image: str | None = None


class ProductIn(BaseModel):
    title: str = Field(min_length=2, max_length=255)
    slug: str | None = None
    description: str | None = None
    editorial_note: str | None = None
    care_instructions: str | None = None
    category: str = Field(pattern="^(women|men|kids|unisex|accessories)$")
    subcategory: str | None = None
    base_price: float = Field(gt=0)
    images: list[str] = []
    material: str | None = None
    brand: str | None = "Mpinge's Atelier"
    season: str | None = "AW26"
    attributes: dict[str, Any] | None = None
    is_featured: bool = False
    status: str = "active"
    variants: list[VariantIn] = []


class ProductUpdateIn(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = None
    editorial_note: str | None = None
    care_instructions: str | None = None
    category: str | None = Field(default=None, min_length=1, max_length=64)
    subcategory: str | None = Field(default=None, max_length=64)
    base_price: float | None = Field(default=None, gt=0)
    images: list[str] | None = None
    material: str | None = None
    brand: str | None = None
    season: str | None = None
    is_featured: bool | None = None
    status: str | None = Field(default=None, pattern="^(active|archived|draft)$")


class ProductOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    title: str
    slug: str
    description: str | None = None
    editorial_note: str | None = None
    care_instructions: str | None = None
    category: str
    subcategory: str | None = None
    base_price: float
    images: list[str] | None = None
    rating_rate: float | None = None
    rating_count: int | None = None
    material: str | None = None
    brand: str | None = None
    season: str | None = None
    attributes: dict[str, Any] | None = None
    is_featured: bool = False
    status: str
    variants: list[VariantOut] = []


# --- Cart ---
class CartItemAddIn(BaseModel):
    product_variant_id: int
    quantity: int = Field(default=1, ge=1, le=50)


class CartItemUpdateIn(BaseModel):
    quantity: int = Field(ge=1, le=50)


class CartItemOut(BaseModel):
    id: int
    product_variant_id: int
    product_id: int
    product_title: str
    product_slug: str
    sku: str
    size: str
    color_name: str
    color_hex: str | None = None
    image: str | None = None
    unit_price: float
    quantity: int
    line_total: float
    stock: int


class CartOut(BaseModel):
    id: int | None = None
    items: list[CartItemOut] = []
    item_count: int = 0
    subtotal: float = 0.0
    shipping: float = 0.0
    total: float = 0.0
    free_shipping_threshold: float = 1500.0
    currency: str = "ZAR"


# --- Checkout ---
class CheckoutIn(BaseModel):
    address_id: int | None = None
    address: AddressIn | None = None
    guest_email: EmailField | None = None
    guest_name: str | None = None
    guest_phone: str | None = None
    notes: str | None = None
    delivery_adapter: str | None = "mock"
    # PEP PAXI store delivery (customer picks a store instead of home address)
    pep_store_id: str | None = None
    pep_store_name: str | None = None
    pep_store_address: str | None = None
    pep_store_lat: float | None = None
    pep_store_lng: float | None = None
    # Checkout payment details. Exactly two rails: "stripe" and "ozow".
    # When omitted the server defaults to Stripe; it never defaults to a
    # simulation.
    payment_method: PaymentMethod | None = None
    phone: str | None = None            # customer phone for SMS / WhatsApp


# --- Delivery / Payment / Order ---
class DeliveryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    order_id: int
    adapter: str
    reference: str
    status: str
    status_updates: list[dict[str, Any]] | None = None
    label_url: str | None = None
    estimated_delivery: datetime | None = None
    tracking_url: str | None = None


class PaymentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    order_id: int
    stripe_id: str | None = None
    amount: float
    refunded_amount: float = 0.0
    currency: str
    status: str
    method: str
    paid_at: datetime | None = None


class OrderItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    product_variant_id: int | None = None
    title_snapshot: str
    sku_snapshot: str
    size_snapshot: str
    color_snapshot: str
    image_snapshot: str | None = None
    quantity: int
    unit_price: float
    line_total: float


class ChatMessageIn(BaseModel):
    body: str = Field(min_length=1, max_length=4000)


class ChatMessageOut(BaseModel):
    id: int
    order_id: int
    sender_id: int
    sender_name: str
    sender_role: str
    body: str
    encrypted: bool = True
    created_at: datetime


class DisputeIn(BaseModel):
    reason: str = Field(min_length=3, max_length=128)
    note: str | None = Field(default=None, max_length=2000)


class DisputeResolveIn(BaseModel):
    status: str | None = Field(default="resolved", pattern="^(open|review|resolved)$")
    resolution: str | None = Field(default=None, pattern="^(refund|partial|reject)$")
    resolution_note: str | None = None
    refund_amount: float | None = Field(default=None, ge=0)


class DisputeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    order_id: int
    customer_id: int
    reason: str
    note: str | None = None
    status: str
    resolution: str | None = None
    resolution_note: str | None = None
    refund_amount: float | None = None
    created_at: datetime
    updated_at: datetime


class OrderOut(BaseModel):
    id: int
    order_number: str
    customer_id: int | None = None
    customer_name: str | None = None
    customer_email: str | None = None
    guest_email: str | None = None
    guest_name: str | None = None
    guest_phone: str | None = None
    shipping_snapshot: dict[str, Any] | None = None
    subtotal: float
    shipping: float
    total: float
    currency: str
    status: str
    delivery_adapter: str
    pep_reference: str | None = None
    notes: str | None = None
    created_at: datetime
    items: list[OrderItemOut] = []
    delivery: DeliveryOut | None = None
    payment: PaymentOut | None = None
    disputes: list[DisputeOut] = []
    chat_count: int = 0
    google_maps_url: str | None = None
    osm_url: str | None = None


class NotificationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    type: str
    title: str
    body: str
    data: dict[str, Any] | None = None
    is_read: bool
    created_at: datetime


# --- Admin ---
class FulfillIn(BaseModel):
    adapter: str | None = None
    reference: str | None = None
    note: str | None = None
class DeliveryUpdateIn(BaseModel):
    action: str | None = None  # advance|set
    status: str | None = None
    reference: str | None = None
    note: str | None = None


class StaffCreateIn(BaseModel):
    name: str = Field(min_length=2, max_length=255)
    email: EmailField
    password: str = Field(min_length=10, max_length=72)
    role: str = Field(pattern="^(supervisor|seller|developer)$")
    phone: str | None = None


class StaffUpdateIn(BaseModel):
    name: str | None = None
    role: str | None = Field(default=None, pattern="^(customer|supervisor|seller|developer)$")
    is_active: bool | None = None


class SettingsUpdateIn(BaseModel):
    settings: dict[str, str]


# --- Colour intelligence & uploads ---
class PaletteColorOut(BaseModel):
    name: str
    hex: str
    usage: int = 0
    stock: int = 0


class ColorMatchOut(BaseModel):
    name: str
    hex: str
    delta_e: float
    confidence: float
    source: str = "catalog"


class DetectedColorOut(BaseModel):
    hex: str
    share: float
    matches: list[ColorMatchOut] = []


class ColorAnalysisOut(BaseModel):
    method: str
    background_hex: str
    is_multicolor: bool
    palette_size: int
    suggested: ColorMatchOut | None = None
    dominant: list[DetectedColorOut] = []


class UploadOut(BaseModel):
    url: str
    filename: str
    size: int
    content_type: str


class PasswordChangeIn(BaseModel):
    current_password: str = Field(min_length=1)
    new_password: str = Field(min_length=8, max_length=200)
    confirm_password: str = Field(min_length=8, max_length=200)


class PasswordResetRequestIn(BaseModel):
    email: EmailStr


class PasswordResetCompleteIn(BaseModel):
    token: str = Field(min_length=8, max_length=4096)
    new_password: str = Field(min_length=8, max_length=200)
    confirm_password: str = Field(min_length=8, max_length=200)


class ProductListOut(BaseModel):
    """A page of products.

    The list endpoint used to return a bare array of every active product; a
    client that only wanted the first screen still downloaded the whole
    catalog, and the wishlist did exactly that.
    """

    items: list[ProductOut]
    total: int
    page: int
    page_size: int
    pages: int
