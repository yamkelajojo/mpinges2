from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_DEFAULT_APP_KEY = "mpinges-atelier-aes256-key-32b!!"
_DEFAULT_SECRET_KEY = "mpinges-jwt-secret-change-in-production"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "Mpinge's Fashion Boutique"
    APP_ENV: str = "local"
    APP_KEY: str = _DEFAULT_APP_KEY
    APP_URL: str = "http://localhost:8000"
    SECRET_KEY: str = _DEFAULT_SECRET_KEY
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days
    COOKIE_SECURE: bool = False

    DATABASE_URL: str = "sqlite+aiosqlite:///./boutique.db"
    REDIS_URL: str = "redis://localhost:6379/0"

    STRIPE_SECRET: str = ""
    STRIPE_WEBHOOK_SECRET: str = ""

    DELIVERY_ADAPTER: str = "mock"
    PEP_API_BASE_URL: str = ""
    PEP_API_KEY: str = ""

    DEFAULT_PAYMENT_METHOD: str = "mock"
    OZOW_CHECKOUT_URL: str = ""
    MPESA_PAYBILL: str = ""
    MPESA_SHORTCODE: str = ""

    WHATSAPP_SUPPORT_NUMBER: str = "0785709290"

    FREE_SHIPPING_THRESHOLD: float = 1500.0
    FLAT_SHIPPING_FEE: float = 95.0

    # Colour intelligence: opt-in rembg garment segmentation (needs a few GB of
    # RAM for ONNX inference). The classical masker is always available.
    COLOR_SEGMENTATION: bool = False
    UPLOADS_DIR: str = "uploads"
    MAX_UPLOAD_MB: int = 8

    @property
    def async_database_url(self) -> str:
        url = self.DATABASE_URL
        if url.startswith("postgresql://"):
            return url.replace("postgresql://", "postgresql+asyncpg://", 1)
        if url.startswith("postgres://"):
            return url.replace("postgres://", "postgresql+asyncpg://", 1)
        if url.startswith("sqlite:///") and "aiosqlite" not in url:
            return url.replace("sqlite:///", "sqlite+aiosqlite:///", 1)
        return url

    @property
    def is_sqlite(self) -> bool:
        return self.async_database_url.startswith("sqlite")

    @property
    def is_production(self) -> bool:
        return self.APP_ENV in ("production", "prod", "staging")

    @model_validator(mode="after")
    def _reject_default_secrets(self) -> "Settings":
        if self.is_production:
            if self.SECRET_KEY == _DEFAULT_SECRET_KEY or len(self.SECRET_KEY) < 32:
                raise ValueError(
                    "SECRET_KEY must be set to a unique value of at least 32 characters outside local dev."
                )
            if self.APP_KEY == _DEFAULT_APP_KEY:
                raise ValueError("APP_KEY must be set to a unique value outside local dev.")
        return self


settings = Settings()
