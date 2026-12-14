import base64
import hashlib
import os
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from app.config import settings


class MessageEncryption:
    """AES-256-GCM authenticated encryption for per-order chat messages."""

    def __init__(self, key_material: str | None = None):
        raw = (key_material or settings.APP_KEY).encode("utf-8")
        # Derive a fixed 32-byte (256-bit) key deterministically via SHA-256
        key = hashlib.sha256(raw).digest()
        self.aes = AESGCM(key)

    def encrypt(self, plaintext: str) -> tuple[str, str]:
        nonce = os.urandom(12)  # 96-bit nonce per NIST SP 800-38D
        ct = self.aes.encrypt(nonce, plaintext.encode("utf-8"), None)
        return base64.b64encode(ct).decode("ascii"), base64.b64encode(nonce).decode("ascii")

    def decrypt(self, ciphertext_b64: str, nonce_b64: str) -> str:
        ct = base64.b64decode(ciphertext_b64)
        nonce = base64.b64decode(nonce_b64)
        return self.aes.decrypt(nonce, ct, None).decode("utf-8")


encryption_service = MessageEncryption()
