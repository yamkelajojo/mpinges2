from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_DEFAULT_APP_KEY = "mpinges-atelier-aes256-key-32b!!"
_DEFAULT_SECRET_KEY = "mpinges-jwt-secret-change-in-production"

#: Environments where the prototype's payment *simulation* may run. Deliberately
#: excludes every environment that can take real money. ``test`` is included
#: because the automated suite exercises the simulated flow.
SANDBOX_ENVS = ("local", "test")

#: Environments that must boot fail-closed.
PRODUCTION_ENVS = ("production", "prod", "staging")

#: The only payment rails this application supports. Enforced by the Pydantic
#: Literal on CheckoutIn and by a CHECK constraint on payments.method.
PAYMENT_METHODS = ("stripe", "ozow")


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "Mpinge's Fashion Boutique"
    # No default on purpose: deployment must state its environment explicitly
    # instead of silently inheriting local's permissive behaviour.
    APP_ENV: str
    APP_KEY: str = _DEFAULT_APP_KEY
    APP_URL: str = "http://localhost:8000"

    # Transactional email. "console" logs mail (local/test default); "smtp"
    # uses stdlib smtplib with the settings below.
    EMAIL_DRIVER: str = "console"
    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USERNAME: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_TLS: bool = True
    SMTP_FROM_ADDRESS: str = "no-reply@mpinge.test"
    SMTP_FROM_NAME: str = "Mpinge's Fashion Boutique"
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

    # --- Ozow (instant EFT) ---
    # Leave both empty to run the prototype's simulated Ozow flow, which is
    # only reachable in a sandbox environment (see ``is_sandbox``). Setting
    # both selects the live adapter, which is a documented stub until the
    # Ozow API integration is implemented. See docs/ozow-go-live.md.
    OZOW_MERCHANT_ID: str = ""
    OZOW_API_KEY: str = ""
    #: Public URL Ozow posts its signed notification to.
    OZOW_NOTIFY_URL: str = ""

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
        return self.APP_ENV in PRODUCTION_ENVS

    @property
    def is_sandbox(self) -> bool:
        """True only where the payment simulation is allowed to run."""
        return self.APP_ENV in SANDBOX_ENVS

    @property
    def stripe_enabled(self) -> bool:
        return bool(self.STRIPE_SECRET)

    @property
    def ozow_configured(self) -> bool:
        return bool(self.OZOW_MERCHANT_ID and self.OZOW_API_KEY)

    @model_validator(mode="after")
    def _validate_environment(self) -> "Settings":
        if self.APP_ENV not in (*SANDBOX_ENVS, *PRODUCTION_ENVS):
            raise ValueError(
                f"APP_ENV must be one of {sorted(set(SANDBOX_ENVS) | set(PRODUCTION_ENVS))}, "
                f"got {self.APP_ENV!r}. Set it explicitly; there is no default."
            )

        if self.is_production:
            problems: list[str] = []

            if self.EMAIL_DRIVER not in ("console", "smtp"):
                problems.append("EMAIL_DRIVER must be 'console' or 'smtp'")
            if self.EMAIL_DRIVER == "smtp" and not self.SMTP_HOST:
                problems.append("SMTP_HOST must be set when EMAIL_DRIVER=smtp")
            if self.EMAIL_DRIVER == "console":
                # Mail that is only logged never reaches a customer; in
                # production that means silent order-confirmation failures.
                problems.append("EMAIL_DRIVER=console is not allowed in production")
            if self.SECRET_KEY == _DEFAULT_SECRET_KEY or len(self.SECRET_KEY) < 32:
                problems.append("SECRET_KEY must be a unique value of at least 32 characters")
            if self.APP_KEY == _DEFAULT_APP_KEY:
                problems.append("APP_KEY must be a unique value")
            if not self.STRIPE_SECRET:
                problems.append("STRIPE_SECRET must be set (card payments are the primary rail)")
            if self.is_sqlite:
                problems.append(
                    "DATABASE_URL must point at a production database, not SQLite"
                )
            if problems:
                raise ValueError(
                    f"APP_ENV={self.APP_ENV!r} refuses to boot with unsafe configuration: "
                    + "; ".join(problems)
                )
        return self

    @model_validator(mode="after")
    def _secure_cookies_in_production(self) -> "Settings":
        if self.is_production:
            # Never let a production deployment serve auth cookies over HTTP.
            object.__setattr__(self, "COOKIE_SECURE", True)
        return self


settings = Settings()
