"""Tests for the receipt OCR service."""

from __future__ import annotations

from app.services.ocr import OCRResult, extract_receipt, is_available, parse_receipt_fields

RECEIPT_TEXT = (
    "PEP PAXI - Proof of Payment\n"
    "Reference: INV20240315ABC\n"
    "Amount: R 1250.00\n"
    "Date: 2024-03-15\n"
    "Sender: Jane Doe\n"
)


def test_parse_receipt_fields_extracts():
    fields = parse_receipt_fields(RECEIPT_TEXT)
    assert fields["reference"] == "INV20240315ABC"
    assert fields["amount"] == 1250.0
    assert fields["date"] == "2024-03-15"
    assert fields["sender"] == "Jane Doe"


def test_parse_receipt_fields_empty():
    fields = parse_receipt_fields("")
    assert fields["reference"] is None
    assert fields["amount"] is None
    assert fields["date"] is None
    assert fields["sender"] is None


def test_is_available_returns_bool():
    assert isinstance(is_available(), bool)


def test_extract_receipt_stub_when_no_tesseract():
    # tesseract binary + pytesseract are not installed in this environment, so
    # extraction must degrade to a stub and never raise.
    result = extract_receipt(b"not-an-image")
    assert isinstance(result, OCRResult)
    assert result.engine == "stub"
    assert result.raw_text == ""
    assert result.confidence == 0.0
    assert result.reference is None
    assert result.amount is None
    assert result.date is None
    assert result.sender is None
