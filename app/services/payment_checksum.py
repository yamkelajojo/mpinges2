"""ctypes bindings for the C payment_checksum library.

Validates Luhn card numbers and ISO 8583-style references (M-Pesa / Ozwo).
Falls back to pure-Python Luhn if the shared library is unavailable.
"""

from __future__ import annotations

import ctypes
from pathlib import Path

_LIB_PATHS = [
    Path(__file__).resolve().parent.parent.parent
    / "csrc" / "payment_checksum" / "libpayment_checksum.so",
]

_LIB: ctypes.CDLL | None = None


def _load_lib() -> ctypes.CDLL | None:
    global _LIB
    if _LIB is not None:
        return _LIB
    for path in _LIB_PATHS:
        if path.exists():
            try:
                lib = ctypes.CDLL(str(path))
                lib.pcs_luhn_validate.argtypes = [ctypes.c_char_p]
                lib.pcs_luhn_validate.restype = ctypes.c_int
                lib.pcs_iso8583_validate_ref.argtypes = [
                    ctypes.c_char_p, ctypes.c_int, ctypes.c_int,
                ]
                lib.pcs_iso8583_validate_ref.restype = ctypes.c_int
                _LIB = lib
                return lib
            except OSError:
                continue
    return None


def luhn_validate(number: str | None) -> bool:
    """Validate a card/reference number with the Luhn algorithm."""
    if not number:
        return False
    cleaned = "".join(ch for ch in number if ch.isdigit())
    if len(cleaned) < 2:
        return False

    lib = _load_lib()
    if lib is not None:
        return bool(lib.pcs_luhn_validate(cleaned.encode("ascii")))

    # Pure-Python fallback.
    total = 0
    alternate = False
    for ch in reversed(cleaned):
        digit = int(ch)
        if alternate:
            digit *= 2
            if digit > 9:
                digit -= 9
        total += digit
        alternate = not alternate
    return total % 10 == 0


def iso8583_validate_ref(ref: str | None, min_len: int = 4, max_len: int = 32) -> bool:
    """Validate an ISO 8583-style reference (M-Pesa / Ozow)."""
    if not ref:
        return False

    lib = _load_lib()
    if lib is not None:
        return bool(
            lib.pcs_iso8583_validate_ref(
                ref.encode("utf-8"), ctypes.c_int(min_len), ctypes.c_int(max_len)
            )
        )

    # Pure-Python fallback.
    alnum_count = sum(1 for ch in ref if ch.isalnum())
    if alnum_count < 1:
        return False
    if len(ref) < min_len or len(ref) > max_len:
        return False
    return all(ch.isalnum() or ch in "-_ " for ch in ref)
