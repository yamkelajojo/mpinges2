"""Garment colour intelligence.

Extracts the colour(s) of the clothing in a listing photo and matches them
against the boutique's catalog palette (every ``color_name`` / ``color_hex``
already sold), so a newly uploaded piece is automatically associated with an
existing colourway.

Pipeline
--------
1. Decode + EXIF-orient + downscale (Pillow).
2. Garment mask:
   a. ``rembg`` cloth/saliency segmentation when the ONNX models are available
      (MIT licensed, runs on CPU),
   b. otherwise a LAB-space background heuristic seeded from the image border
      (and an alpha channel when the upload is a transparent PNG).
3. Quantise the masked pixels with LAB k-means (k-means++, fixed seed).
4. Merge perceptually identical clusters (CIEDE2000), drop shadow/background
   bleed, rank by pixel mass.
5. Match every cluster to the nearest catalog colour under CIEDE2000 and turn
   the distance into a 0..1 confidence.
"""

from __future__ import annotations

import io
import re
from dataclasses import dataclass, field
from functools import lru_cache

import numpy as np
from PIL import Image, ImageOps

from app.config import settings

MAX_ANALYSIS_SIDE = 900
MASK_SIDE = 256
MAX_CLUSTER_PIXELS = 60_000
KMEANS_K = 5
KMEANS_SEED = 42
MERGE_DELTA_E = 6.0
MIN_CLUSTER_SHARE = 0.05
MAX_REPORTED_COLORS = 3
BG_DELTA_E = 13.0

# A compact lexicon used only to name a detected colour that is far from every
# colour already in the catalog (CIEDE2000 > 10). The catalog always wins.
FASHION_LEXICON: list[tuple[str, str]] = [
    ("Obsidian", "#1F151A"),
    ("Espresso", "#33292C"),
    ("Charcoal", "#4A4448"),
    ("Slate", "#6A6A70"),
    ("Dove Grey", "#B9B4B6"),
    ("Warm Ivory", "#F0E9DF"),
    ("Oatmeal", "#DDD1C4"),
    ("Camel", "#BFA68A"),
    ("Sand Taupe", "#C2AE99"),
    ("Warm Sand", "#CBB79F"),
    ("Blush Mist", "#E5C8CE"),
    ("Petal Rose", "#E2BFC5"),
    ("Blush Mauve", "#C998A3"),
    ("Dusty Rose", "#B87E84"),
    ("Mauve", "#A86C76"),
    ("Rosewood", "#8F4A5C"),
    ("Deep Rose", "#8F2D56"),
    ("Plum", "#5D253E"),
    ("Aubergine", "#3E1B2B"),
    ("Burgundy", "#5A1F2A"),
    ("Terracotta", "#B5654A"),
    ("Rust", "#9C4A2F"),
    ("Bronze", "#9C7A4A"),
    ("Brushed Gold", "#C9A86A"),
    ("Olive", "#6B7046"),
    ("Sage", "#9CA98F"),
    ("Forest", "#2E4633"),
    ("Jade", "#3F7F6A"),
    ("Teal", "#2F6668"),
    ("Sky", "#A8C3D4"),
    ("Cobalt", "#2F4E8C"),
    ("Navy", "#232B44"),
    ("Lavender", "#B9A6C9"),
    ("Violet", "#6E4E86"),
    ("Butter", "#EBD9A0"),
    ("Ochre", "#C79A3B"),
    ("Coral", "#E0756A"),
    ("Cherry", "#A32135"),
    ("Stone", "#A79E96"),
]

_HEX_RE = re.compile(r"^#?([0-9a-fA-F]{6})$")


# --------------------------------------------------------------------------- #
# Data containers
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class PaletteColor:
    name: str
    hex: str
    usage: int = 0


@dataclass
class ColorMatch:
    name: str
    hex: str
    delta_e: float
    confidence: float
    source: str = "catalog"  # catalog | lexicon


@dataclass
class DetectedColor:
    hex: str
    lab: tuple[float, float, float]
    share: float
    matches: list[ColorMatch] = field(default_factory=list)

    @property
    def best(self) -> ColorMatch | None:
        return self.matches[0] if self.matches else None


@dataclass
class ColorAnalysis:
    method: str
    background_hex: str
    dominant: list[DetectedColor]
    is_multicolor: bool
    palette_size: int

    @property
    def primary(self) -> DetectedColor | None:
        return self.dominant[0] if self.dominant else None

    @property
    def suggested(self) -> ColorMatch | None:
        p = self.primary
        return p.best if p else None


# --------------------------------------------------------------------------- #
# Colour maths
# --------------------------------------------------------------------------- #
def normalize_hex(value: str | None) -> str | None:
    if not value:
        return None
    m = _HEX_RE.match(value.strip())
    return f"#{m.group(1).upper()}" if m else None


def hex_to_rgb(value: str) -> np.ndarray:
    v = normalize_hex(value) or "#000000"
    return np.array([int(v[1:3], 16), int(v[3:5], 16), int(v[5:7], 16)], dtype=np.float64)


def rgb_to_hex(rgb: np.ndarray) -> str:
    r, g, b = (int(round(float(c))) for c in np.clip(rgb, 0, 255))
    return f"#{r:02X}{g:02X}{b:02X}"


def srgb_to_lab(rgb: np.ndarray) -> np.ndarray:
    """Convert sRGB (0..255) to CIELAB under D65. Accepts (..., 3)."""
    arr = np.asarray(rgb, dtype=np.float64) / 255.0
    linear = np.where(arr <= 0.04045, arr / 12.92, ((arr + 0.055) / 1.055) ** 2.4)
    m = np.array(
        [
            [0.4124564, 0.3575761, 0.1804375],
            [0.2126729, 0.7151522, 0.0721750],
            [0.0193339, 0.1191920, 0.9503041],
        ]
    )
    xyz = linear @ m.T
    white = np.array([0.95047, 1.0, 1.08883])
    t = xyz / white
    eps = (6 / 29) ** 3
    f = np.where(t > eps, np.cbrt(t), t / (3 * (6 / 29) ** 2) + 4 / 29)
    return np.stack(
        [116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])],
        axis=-1,
    )


def hex_to_lab(value: str) -> np.ndarray:
    return srgb_to_lab(hex_to_rgb(value))


def ciede2000(lab1: np.ndarray, lab2: np.ndarray) -> np.ndarray:
    """Vectorised CIEDE2000. ``lab1`` is (..., 3), ``lab2`` is broadcastable."""
    lab1 = np.asarray(lab1, dtype=np.float64)
    lab2 = np.asarray(lab2, dtype=np.float64)
    l1, a1, b1 = lab1[..., 0], lab1[..., 1], lab1[..., 2]
    l2, a2, b2 = lab2[..., 0], lab2[..., 1], lab2[..., 2]

    c1 = np.hypot(a1, b1)
    c2 = np.hypot(a2, b2)
    c_bar = (c1 + c2) / 2
    g = 0.5 * (1 - np.sqrt(c_bar**7 / (c_bar**7 + 25**7 + 1e-12)))
    a1p, a2p = (1 + g) * a1, (1 + g) * a2
    c1p, c2p = np.hypot(a1p, b1), np.hypot(a2p, b2)

    def _hue(b, ap):
        h = np.degrees(np.arctan2(b, ap)) % 360.0
        return np.where((np.abs(ap) + np.abs(b)) < 1e-9, 0.0, h)

    h1p, h2p = _hue(b1, a1p), _hue(b2, a2p)
    dl = l2 - l1
    dc = c2p - c1p
    dh = h2p - h1p
    dh = np.where(dh > 180, dh - 360, np.where(dh < -180, dh + 360, dh))
    dh = np.where((c1p * c2p) < 1e-9, 0.0, dh)
    dH = 2 * np.sqrt(c1p * c2p) * np.sin(np.radians(dh) / 2)

    l_bar = (l1 + l2) / 2
    c_bar_p = (c1p + c2p) / 2
    h_sum = h1p + h2p
    h_bar = np.where(
        (c1p * c2p) < 1e-9,
        h_sum,
        np.where(np.abs(h1p - h2p) <= 180, h_sum / 2, np.where(h_sum < 360, (h_sum + 360) / 2, (h_sum - 360) / 2)),
    )

    t = (
        1
        - 0.17 * np.cos(np.radians(h_bar - 30))
        + 0.24 * np.cos(np.radians(2 * h_bar))
        + 0.32 * np.cos(np.radians(3 * h_bar + 6))
        - 0.20 * np.cos(np.radians(4 * h_bar - 63))
    )
    d_theta = 30 * np.exp(-(((h_bar - 275) / 25) ** 2))
    r_c = 2 * np.sqrt(c_bar_p**7 / (c_bar_p**7 + 25**7 + 1e-12))
    s_l = 1 + (0.015 * (l_bar - 50) ** 2) / np.sqrt(20 + (l_bar - 50) ** 2)
    s_c = 1 + 0.045 * c_bar_p
    s_h = 1 + 0.015 * c_bar_p * t
    r_t = -np.sin(np.radians(2 * d_theta)) * r_c
    return np.sqrt(
        (dl / s_l) ** 2 + (dc / s_c) ** 2 + (dH / s_h) ** 2 + r_t * (dc / s_c) * (dH / s_h)
    )


def _match_confidence(delta_e: float, share: float) -> float:
    quality = max(0.0, 1.0 - delta_e / 30.0)
    return round(float(quality * (0.55 + 0.45 * min(max(share, 0.0), 1.0))), 3)


# --------------------------------------------------------------------------- #
# Masking
# --------------------------------------------------------------------------- #
def _rembg_mask(image: Image.Image) -> np.ndarray | None:
    """Garment mask via rembg (MIT). Returns None when unavailable."""
    if not settings.COLOR_SEGMENTATION:
        return None
    try:
        from rembg import remove  # type: ignore
    except Exception:
        return None

    small = image.copy()
    small.thumbnail((MASK_SIDE * 2, MASK_SIDE * 2), Image.LANCZOS)
    buf = io.BytesIO()
    small.save(buf, format="PNG")
    data = buf.getvalue()

    for model_name in ("u2net_cloth_seg", "u2net"):
        try:
            session = _session(model_name)
            out = remove(data, session=session, only_mask=True, post_process_mask=True)
            mask_img = Image.open(io.BytesIO(out)).convert("L").resize(image.size, Image.BILINEAR)
            mask = np.asarray(mask_img) > 96
            share = float(mask.mean())
            if 0.02 <= share <= 0.92:
                return mask
        except Exception:
            continue
    return None


@lru_cache(maxsize=4)
def _session(model_name: str):
    from rembg import new_session  # type: ignore

    return new_session(model_name)


def _border_pixels(arr: np.ndarray) -> np.ndarray:
    h, w, _ = arr.shape
    band = max(2, int(min(h, w) * 0.06))
    return np.concatenate(
        [
            arr[:band].reshape(-1, 3),
            arr[-band:].reshape(-1, 3),
            arr[:, :band].reshape(-1, 3),
            arr[:, -band:].reshape(-1, 3),
        ]
    )


def _border_background(arr: np.ndarray) -> np.ndarray:
    return np.median(_border_pixels(arr), axis=0)


def _shift(mask: np.ndarray, dy: int, dx: int) -> np.ndarray:
    out = np.zeros_like(mask)
    h, w = mask.shape
    out[max(dy, 0) : h + min(dy, 0), max(dx, 0) : w + min(dx, 0)] = mask[
        max(-dy, 0) : h + min(-dy, 0), max(-dx, 0) : w + min(-dx, 0)
    ]
    return out


def _dilate(mask: np.ndarray, radius: int = 1) -> np.ndarray:
    out = mask.copy()
    for dy in range(-radius, radius + 1):
        for dx in range(-radius, radius + 1):
            out |= _shift(mask, dy, dx)
    return out


def _erode(mask: np.ndarray, radius: int = 1) -> np.ndarray:
    out = mask.copy()
    for dy in range(-radius, radius + 1):
        for dx in range(-radius, radius + 1):
            out &= _shift(mask, dy, dx)
    return out


def _component_labels(mask: np.ndarray) -> tuple[np.ndarray, int]:
    labels = np.zeros(mask.shape, dtype=np.int32)
    h, w = mask.shape
    current = 0
    for y0 in range(h):
        row = mask[y0]
        for x0 in range(w):
            if not row[x0] or labels[y0, x0]:
                continue
            current += 1
            stack = [(y0, x0)]
            labels[y0, x0] = current
            while stack:
                cy, cx = stack.pop()
                for ny, nx in ((cy + 1, cx), (cy - 1, cx), (cy, cx + 1), (cy, cx - 1)):
                    if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not labels[ny, nx]:
                        labels[ny, nx] = current
                        stack.append((ny, nx))
    return labels, current


def _fill_holes(mask: np.ndarray) -> np.ndarray:
    inverse = ~mask
    labels, _ = _component_labels(inverse)
    border_labels = set(labels[0]) | set(labels[-1]) | set(labels[:, 0]) | set(labels[:, -1])
    if not border_labels:
        return np.ones_like(mask)
    holes = inverse & ~np.isin(labels, list(border_labels))
    return mask | holes


def _keep_central_component(mask: np.ndarray) -> np.ndarray:
    labels, count = _component_labels(mask)
    if count == 0:
        return mask
    h, w = mask.shape
    yy, xx = np.mgrid[0:h, 0:w]
    best, best_score = 0, -1.0
    for label in range(1, count + 1):
        sel = labels == label
        area = float(sel.sum())
        if area < 0.01 * h * w:
            continue
        cy, cx = yy[sel].mean(), xx[sel].mean()
        centrality = np.exp(-(((cy - h / 2) / (h / 2)) ** 2 + ((cx - w / 2) / (w / 2)) ** 2))
        score = area * (0.35 + 0.65 * centrality)
        if score > best_score:
            best, best_score = label, score
    return labels == best if best else mask


def _heuristic_mask(arr: np.ndarray, alpha: np.ndarray | None) -> tuple[np.ndarray, np.ndarray]:
    """Classical garment isolation: border-seeded background clustering,
    connected-component selection, morphological cleanup and hole filling."""
    if alpha is not None and (alpha < 250).mean() > 0.02:
        return alpha > 160, _border_background(arr)

    # Work small for masking; colour sampling still uses the full image.
    small_img = Image.fromarray(arr)
    small_img.thumbnail((MASK_SIDE, MASK_SIDE), Image.LANCZOS)
    small = np.asarray(small_img).astype(np.float64)
    lab = srgb_to_lab(small)

    ring_rgb = _border_pixels(small)
    ring_lab = srgb_to_lab(ring_rgb)
    rng = np.random.default_rng(KMEANS_SEED)
    if len(ring_lab) > 4000:
        ring_lab = ring_lab[rng.choice(len(ring_lab), 4000, replace=False)]
    ring_centers, _ = _kmeans(ring_lab, 2, rng, iters=15)

    distances = np.stack([ciede2000(lab, c) for c in ring_centers], axis=-1).min(axis=-1)
    mask = distances > BG_DELTA_E

    if mask.mean() < 0.02 or mask.mean() > 0.92:
        h, w = mask.shape
        yy, xx = np.mgrid[0:h, 0:w]
        mask = ((xx - w / 2) / (w * 0.42)) ** 2 + ((yy - h / 2) / (h * 0.46)) ** 2 <= 1
    else:
        mask = _fill_holes(mask)
        mask = _erode(mask, 1)
        mask = _keep_central_component(mask)
        mask = _dilate(mask, 1)
        mask = _fill_holes(mask)

    upscaled = np.asarray(
        Image.fromarray((mask * 255).astype(np.uint8)).resize(
            (arr.shape[1], arr.shape[0]), Image.NEAREST
        )
    ) > 127
    return upscaled, _border_background(arr)


# --------------------------------------------------------------------------- #
# Clustering
# --------------------------------------------------------------------------- #
def _kmeans(points: np.ndarray, k: int, rng: np.random.Generator, iters: int = 30):
    centers = [points[int(rng.integers(len(points)))]]
    for _ in range(1, k):
        d = np.min(
            ((points[:, None, :] - np.asarray(centers)[None, :, :]) ** 2).sum(-1), axis=1
        )
        total = d.sum()
        probs = d / total if total > 0 else np.full(len(points), 1 / len(points))
        centers.append(points[int(rng.choice(len(points), p=probs))])
    centers = np.asarray(centers, dtype=np.float64)

    labels = np.full(len(points), -1)
    for _ in range(iters):
        d = ((points[:, None, :] - centers[None, :, :]) ** 2).sum(-1)
        new_labels = d.argmin(1)
        if np.array_equal(new_labels, labels):
            break
        labels = new_labels
        for j in range(k):
            sel = points[labels == j]
            if len(sel):
                centers[j] = sel.mean(0)
    return centers, labels


def _dominant_colors(pixels_lab: np.ndarray) -> list[tuple[np.ndarray, float]]:
    rng = np.random.default_rng(KMEANS_SEED)
    k = min(KMEANS_K, max(1, len(np.unique(pixels_lab.round(1), axis=0))))
    centers, labels = _kmeans(pixels_lab, k, rng)
    masses = np.array([(labels == j).mean() for j in range(k)])

    order = np.argsort(-masses)
    kept: list[list] = []  # [center, mass]
    for i in order:
        if masses[i] < MIN_CLUSTER_SHARE:
            continue
        merged = False
        for entry in kept:
            if float(ciede2000(centers[i], entry[0])) < MERGE_DELTA_E:
                total = entry[1] + masses[i]
                entry[0] = (entry[0] * entry[1] + centers[i] * masses[i]) / total
                entry[1] = total
                merged = True
                break
        if not merged:
            kept.append([centers[i], masses[i]])

    total = sum(m for _, m in kept) or 1.0
    kept.sort(key=lambda e: -e[1])
    return [(c, m / total) for c, m in kept[:MAX_REPORTED_COLORS]]


# --------------------------------------------------------------------------- #
# Public API
# --------------------------------------------------------------------------- #
def _load_image(data: bytes) -> tuple[np.ndarray, np.ndarray | None]:
    image = Image.open(io.BytesIO(data))
    image = ImageOps.exif_transpose(image)
    if image.mode not in ("RGB", "RGBA"):
        image = image.convert("RGBA" if "A" in image.getbands() else "RGB")
    image.thumbnail((MAX_ANALYSIS_SIDE, MAX_ANALYSIS_SIDE), Image.LANCZOS)
    alpha = None
    if image.mode == "RGBA":
        alpha = np.asarray(image.split()[-1])
    arr = np.asarray(image.convert("RGB"))
    return arr, alpha


def _match_palette(
    detected: DetectedColor,
    palette: list[PaletteColor],
    lexicon_labs: list[tuple[str, str, np.ndarray]],
) -> list[ColorMatch]:
    lab = np.asarray(detected.lab)
    catalog = [
        (p.name, normalize_hex(p.hex) or p.hex, hex_to_lab(p.hex))
        for p in palette
        if normalize_hex(p.hex)
    ]

    matches: list[ColorMatch] = []
    best_de = float("inf")
    if catalog:
        distances = ciede2000(lab, np.stack([c[2] for c in catalog]))
        seen: set[str] = set()
        for idx in np.argsort(distances):
            name, hex_value, _ = catalog[int(idx)]
            if name.lower() in seen:
                continue
            seen.add(name.lower())
            de = float(distances[int(idx)])
            matches.append(
                ColorMatch(name, hex_value, round(de, 2), _match_confidence(de, detected.share), "catalog")
            )
            if len(matches) >= 3:
                break
        best_de = matches[0].delta_e

    # The lexicon only names a colour the catalog cannot describe.
    if lexicon_labs and best_de > 10.0:
        distances = ciede2000(lab, np.stack([entry[2] for entry in lexicon_labs]))
        idx = int(np.argmin(distances))
        de = float(distances[idx])
        if de < best_de:
            name, hex_value, _ = lexicon_labs[idx]
            matches.insert(
                0, ColorMatch(name, hex_value, round(de, 2), _match_confidence(de, detected.share), "lexicon")
            )
    return matches[:3]


def analyze_image(data: bytes, palette: list[PaletteColor] | None = None) -> ColorAnalysis:
    palette = palette or []
    arr, alpha = _load_image(data)
    if arr.size == 0:
        raise ValueError("Empty image")

    mask = _rembg_mask(Image.fromarray(arr))
    method = "segmentation"
    if mask is None:
        mask, bg_rgb = _heuristic_mask(arr, alpha)
        method = "heuristic"
    else:
        bg_rgb = _border_background(arr)

    if mask.sum() < 64:
        mask, bg_rgb = _heuristic_mask(arr, alpha)
        method = "heuristic"

    pixels = arr[mask].astype(np.float64)
    if len(pixels) > MAX_CLUSTER_PIXELS:
        idx = np.random.default_rng(KMEANS_SEED).choice(len(pixels), MAX_CLUSTER_PIXELS, replace=False)
        pixels = pixels[idx]

    pixels_lab = srgb_to_lab(pixels)
    clusters = _dominant_colors(pixels_lab)

    # Background bleed that survived masking is dropped unless it is all we have.
    bg_lab = srgb_to_lab(bg_rgb)
    filtered = [(c, s) for c, s in clusters if float(ciede2000(c, bg_lab)) > 5.0]
    if filtered:
        clusters = filtered

    lexicon_labs = [(name, hex_value, hex_to_lab(hex_value)) for name, hex_value in FASHION_LEXICON]
    dominant: list[DetectedColor] = []
    for center, share in clusters:
        hex_value = rgb_to_hex(_lab_to_rgb_approx(center))
        detected = DetectedColor(
            hex=hex_value,
            lab=tuple(round(float(v), 2) for v in center),
            share=round(float(share), 4),
        )
        detected.matches = _match_palette(detected, palette, lexicon_labs)
        dominant.append(detected)

    return ColorAnalysis(
        method=method,
        background_hex=rgb_to_hex(bg_rgb),
        dominant=dominant,
        is_multicolor=len(dominant) > 1 and (dominant[0].share < 0.82 if dominant else False),
        palette_size=len(palette),
    )


def _lab_to_rgb_approx(lab: np.ndarray) -> np.ndarray:
    """Inverse CIELAB -> sRGB (D65), clipped to 0..255."""
    l, a, b = lab
    fy = (l + 16) / 116
    fx = fy + a / 500
    fz = fy - b / 200

    def _inv(t):
        return np.where(t > 6 / 29, t**3, 3 * (6 / 29) ** 2 * (t - 4 / 29))

    xyz = np.stack([_inv(fx), _inv(fy), _inv(fz)]) * np.array([0.95047, 1.0, 1.08883])
    m_inv = np.array(
        [
            [3.2404542, -1.5371385, -0.4985314],
            [-0.9692660, 1.8760108, 0.0415560],
            [0.0556434, -0.2040259, 1.0572252],
        ]
    )
    lin = m_inv @ xyz
    lin = np.clip(lin, 0, 1)
    srgb = np.where(lin <= 0.0031308, 12.92 * lin, 1.055 * lin ** (1 / 2.4) - 0.055)
    return np.clip(srgb * 255.0, 0, 255)
