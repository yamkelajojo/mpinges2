"""Tests for the perceptual-hashing image pipeline."""

from __future__ import annotations

import io

import pytest

# imagehash is an optional extra (``pip install -e .[extras]``).
pytest.importorskip("imagehash", reason="extras not installed")

import imagehash  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

from app.services.image_pipeline import compute_phash, find_duplicates  # noqa: E402

# Solid fills all hash to the all-zeros fingerprint (every pixel equals the
# mean), so gradients are used so that average_hash can discriminate images.


def _gradient_image(direction: str = "horizontal", size: tuple[int, int] = (200, 200)) -> bytes:
    """Return PNG bytes of a luminance gradient (horizontal or vertical)."""
    width, height = size
    if direction == "horizontal":
        row = bytes(int(255 * x / (width - 1)) for x in range(width))
        data = row * height
    else:
        data = b"".join(bytes((int(255 * y / (height - 1)),)) * width for y in range(height))
    image = Image.frombytes("L", size, data)
    buf = io.BytesIO()
    image.save(buf, format="PNG")
    return buf.getvalue()


def _near_duplicate(base: bytes) -> bytes:
    """Same image with one small white dot near the centre (near-identical)."""
    image = Image.open(io.BytesIO(base)).convert("L")
    draw = ImageDraw.Draw(image)
    draw.ellipse([90, 90, 110, 110], fill=255)
    buf = io.BytesIO()
    image.save(buf, format="PNG")
    return buf.getvalue()


def test_identical_images_have_zero_phash_distance():
    shared = _gradient_image("horizontal")
    assert compute_phash(shared) == compute_phash(shared)
    distance = int(imagehash.hex_to_hash(compute_phash(shared)) - imagehash.hex_to_hash(compute_phash(shared)))
    assert distance == 0


def test_different_images_have_nonzero_phash_distance():
    horizontal = _gradient_image("horizontal")
    vertical = _gradient_image("vertical")
    assert compute_phash(horizontal) != compute_phash(vertical)
    distance = int(imagehash.hex_to_hash(compute_phash(horizontal)) - imagehash.hex_to_hash(compute_phash(vertical)))
    assert distance > 0


def test_find_duplicates_detects_identical_images():
    shared = _gradient_image("horizontal")
    entries = [
        {"id": "img-1", "bytes": shared},
        {"id": "img-2", "bytes": shared},
        {"id": "img-3", "bytes": _gradient_image("vertical")},
    ]
    dupes = find_duplicates(entries, threshold=5)
    assert ("img-1", "img-2", 0) in dupes


def test_find_duplicates_detects_near_dupes():
    base = _gradient_image("horizontal")
    near = _near_duplicate(base)
    entries = [
        {"id": "a", "bytes": base},
        {"id": "b", "bytes": near},
        {"id": "c", "bytes": _gradient_image("vertical")},
    ]
    dupes = find_duplicates(entries, threshold=5)
    assert any(pair[0] == "a" and pair[1] == "b" and pair[2] <= 5 for pair in dupes)


def test_find_duplicates_ignores_far_images():
    entries = [
        {"id": "x", "bytes": _gradient_image("horizontal")},
        {"id": "y", "bytes": _gradient_image("vertical")},
    ]
    assert find_duplicates(entries, threshold=5) == []


def test_compute_phash_accepts_a_path(tmp_path):
    image_path = tmp_path / "photo.png"
    image_path.write_bytes(_gradient_image("horizontal"))
    from_path = compute_phash(image_path)
    from_bytes = compute_phash(image_path.read_bytes())
    assert from_path == from_bytes
    assert len(from_path) == 16  # 64 bits as hex
