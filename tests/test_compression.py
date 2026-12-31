"""Tests for the zstd compression service."""

from __future__ import annotations

import pytest

# zstandard is an optional extra (``pip install -e .[extras]``). The service is
# kept in the tree and its tests run whenever the dependency is present.
pytest.importorskip("zstandard", reason="extras not installed")

from app.services.compression import compress, decompress, compress_ratio  # noqa: E402


def test_compress_decompress_round_trip():
    payloads = [
        b"",
        b"hello atelier",
        b"MP-2604-8A41F2" * 1000,
        bytes(range(256)) * 50,
    ]
    for original in payloads:
        compressed = compress(original)
        assert decompress(compressed) == original


def test_compress_ratio_is_below_one_for_compressible_data():
    original = b"The boutique stocks the same linen set in every size. " * 2000
    compressed = compress(original)
    ratio = compress_ratio(original, compressed)
    assert 0.0 < ratio < 1.0
    assert len(compressed) < len(original)


def test_compress_ratio_handles_empty_input():
    assert compress_ratio(b"", compress(b"")) == 1.0
