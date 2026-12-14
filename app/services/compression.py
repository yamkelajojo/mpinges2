"""Zstandard (zstd) compression for lightweight blob storage.

Keeps the boutique's storage footprint small (<1GB target) by compressing
image payloads and other blobs before they are written to disk/object storage.
"""

from __future__ import annotations

import zstandard as zstd


def compress(data: bytes) -> bytes:
    """Compress ``data`` with zstd at the default compression level."""
    return zstd.ZstdCompressor().compress(data)


def decompress(data: bytes) -> bytes:
    """Decompress zstd-compressed ``data`` back to the original bytes."""
    return zstd.ZstdDecompressor().decompress(data)


def compress_ratio(original: bytes, compressed: bytes) -> float:
    """Compressed size divided by original size.

    Values below 1.0 mean the payload shrank. Returns 1.0 for empty input.
    """
    if not original:
        return 1.0
    return len(compressed) / len(original)
