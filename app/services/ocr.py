"""OCR service for proof-of-payment receipts (EFT slips, M-Pesa screenshots, bank receipts).

Attempts real OCR via ``pytesseract``/tesseract when both are available, otherwise
degrades gracefully to a stub so the rest of the app keeps working without the
tesseract binary installed. Field parsing is a pure regex function over raw text
and needs no OCR engine, so it is unit-testable in any environment.
"""

from __future__ import annotations

import io
import logging
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Union

from PIL import Image

try:  # pytesseract is optional; tesseract binary may be absent
    import pytesseract
except ImportError:  # pragma: no cover - depends on the installed environment
    pytesseract = None

logger = logging.getLogger(__name__)

#: Reference-like token: alphanumeric, 4-32 chars, containing at least one letter
#: and one digit (e.g. ``INV20240315ABC``).
_REFERENCE_RE = re.compile(r"\b[A-Za-z0-9]{4,32}\b")

#: Currency amount: optional ``R`` prefix, integer with thousands separators, or a
#: decimal value (standalone integers are avoided so reference/date digits aren't
#: mistaken for amounts).
_AMOUNT_RE = re.compile(
    r"(?<![A-Za-z0-9])(?:R\s*)?(?:\d{1,3}(?:,\d{3})*(?:\.\d{2})?|\d+\.\d{2})(?![A-Za-z0-9])"
)

#: Date patterns: YYYY-MM-DD, DD/MM/YYYY, DD-MM-YYYY, DD.MM.YYYY.
_DATE_RE = re.compile(
    r"\b(\d{4}-\d{2}-\d{2}|\d{2}/\d{2}/\d{4}|\d{2}-\d{2}-\d{4}|\d{2}\.\d{2}\.\d{4})\b"
)

#: Sender line: ``From:`` / ``Sender:`` / ``Paid by:`` followed by a name.
_SENDER_RE = re.compile(r"(?i)(?:from|sender|paid by)\s*[:–-]\s*([^\n\r]{2,60})")


@dataclass(frozen=True)
class OCRResult:
    """Outcome of a receipt OCR extraction.

    ``engine`` is ``"tesseract"`` when real OCR ran, otherwise ``"stub"``.
    """

    reference: str | None = None
    amount: float | None = None
    date: str | None = None
    sender: str | None = None
    raw_text: str = ""
    confidence: float = 0.0
    engine: str = "stub"


def is_available() -> bool:
    """True if both the ``pytesseract`` package and the tesseract binary exist."""
    if pytesseract is None:
        return False
    try:  # pragma: no cover - only reaches real tesseract when installed
        pytesseract.get_tesseract_version()
    except Exception:
        return False
    return True


def parse_receipt_fields(raw_text: str) -> dict[str, str | float | None]:
    """Extract receipt fields from raw OCR text using regexes only.

    Pure function: no OCR engine, no filesystem, no network. Safe to unit test.
    Returns a dict with keys ``reference``, ``amount``, ``date``, ``sender``.
    Missing fields are ``None``.
    """
    reference: str | None = None
    amount: float | None = None
    date: str | None = None
    sender: str | None = None

    reference_candidates = _REFERENCE_RE.findall(raw_text or "")
    mixed = [
        token
        for token in reference_candidates
        if any(c.isalpha() for c in token) and any(c.isdigit() for c in token)
    ]
    reference = mixed[0] if mixed else (reference_candidates[0] if reference_candidates else None)

    amount_match = _AMOUNT_RE.search(raw_text or "")
    if amount_match:
        try:
            amount = float(amount_match.group(0).replace("R", "").replace(",", "").strip())
        except ValueError:
            amount = None

    date_match = _DATE_RE.search(raw_text or "")
    if date_match:
        date = date_match.group(1)

    sender_match = _SENDER_RE.search(raw_text or "")
    if sender_match:
        sender = sender_match.group(1).strip()

    return {
        "reference": reference,
        "amount": amount,
        "date": date,
        "sender": sender,
    }


def _open_image(image_path_or_bytes: Union[str, Path, bytes]) -> Image.Image:
    """Open an image from a filesystem path or from in-memory bytes."""
    if isinstance(image_path_or_bytes, (str, Path)):
        return Image.open(image_path_or_bytes)
    return Image.open(io.BytesIO(image_path_or_bytes))


def _stub_result() -> OCRResult:
    """Stub result used when tesseract is unavailable or OCR fails."""
    logger.warning("tesseract is not installed; OCR stub returning empty result")
    return OCRResult(
        reference=None,
        amount=None,
        date=None,
        sender=None,
        raw_text="",
        confidence=0.0,
        engine="stub",
    )


def extract_receipt(image_path_or_bytes: Union[str, Path, bytes]) -> OCRResult:
    """Extract receipt fields from an image path or raw image bytes.

    Attempts pytesseract ``image_to_string`` when tesseract is available; any
    failure (missing engine, unreadable image, parse error) degrades to a stub
    result and never raises.
    """
    if not is_available():
        return _stub_result()

    try:  # pragma: no cover - real OCR path needs tesseract installed
        with _open_image(image_path_or_bytes) as image:
            raw_text = pytesseract.image_to_string(image) or ""
    except Exception:
        return _stub_result()

    fields = parse_receipt_fields(raw_text)
    return OCRResult(
        reference=fields["reference"],
        amount=fields["amount"],
        date=fields["date"],
        sender=fields["sender"],
        raw_text=raw_text,
        confidence=0.85,
        engine="tesseract",
    )
