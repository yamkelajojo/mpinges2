"""Perceptual hashing for near-duplicate image detection.

Pipeline
--------
1. Decode an image from a filesystem path or raw bytes (Pillow).
2. Compute an average perceptual hash (imagehash) — a 64-bit fingerprint
   expressed as a 16-char hex string.
3. Compare fingerprints with Hamming distance; smaller distance means the
   images look more alike.

Intentionally dependency-light: Pillow + imagehash only, no resizing
libraries (libvips) and no OCR (tesseract).
"""

from __future__ import annotations

import io
from pathlib import Path
from typing import Union

import imagehash
from PIL import Image

#: Perceptual hash, 64 bits rendered as a 16-character hex string.
PHash = str
#: Identifier carried by an image entry (free-form, typically a str or int).
EntryId = Union[str, int]
#: One image entry consumed by :func:`find_duplicates`.
ImageEntry = dict[str, object]

# Maximum Hamming distance considered a duplicate.
DEFAULT_THRESHOLD = 5


def _open_image(image_path_or_bytes: Union[str, Path, bytes]) -> Image.Image:
    """Open an image from a path or from in-memory bytes."""
    if isinstance(image_path_or_bytes, (str, Path)):
        return Image.open(image_path_or_bytes)
    return Image.open(io.BytesIO(image_path_or_bytes))


def compute_phash(image_path_or_bytes: Union[str, Path, bytes]) -> str:
    """Average perceptual hash of an image as a 16-char hex string."""
    with _open_image(image_path_or_bytes) as image:
        image = image.convert("L")  # grayscale keeps the hash colour-agnostic
        return str(imagehash.average_hash(image))


def _hamming_distance(hash_a: str, hash_b: str) -> int:
    """Hamming distance between two phash hex strings."""
    return int(imagehash.hex_to_hash(hash_a) - imagehash.hex_to_hash(hash_b))


def find_duplicates(
    image_entries: list[ImageEntry], threshold: int = DEFAULT_THRESHOLD
) -> list[tuple[EntryId, EntryId, int]]:
    """Return ``(id1, id2, distance)`` pairs whose phash distance is ``<=`` threshold.

    Each entry is a dict with an ``id`` and either a ``path`` (filesystem path)
    or ``bytes`` (raw image payload). Pairs are reported once, ordered by id,
    and sorted ascending by distance.
    """
    fingerprints: list[tuple[EntryId, str]] = []
    for entry in image_entries:
        entry_id = entry["id"]
        source = entry.get("path", entry.get("bytes"))
        fingerprints.append((entry_id, compute_phash(source)))

    duplicates: list[tuple[EntryId, EntryId, int]] = []
    for i in range(len(fingerprints)):
        id_a, hash_a = fingerprints[i]
        for j in range(i + 1, len(fingerprints)):
            id_b, hash_b = fingerprints[j]
            distance = _hamming_distance(hash_a, hash_b)
            if distance <= threshold:
                duplicates.append((id_a, id_b, distance))

    duplicates.sort(key=lambda pair: (pair[2], str(pair[0]), str(pair[1])))
    return duplicates
