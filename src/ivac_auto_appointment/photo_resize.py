# SPDX-License-Identifier: MIT
"""Applicant photo resizer — optional Pillow extra, local only.

Center-crops (or top-biased, face-safe) to square, resizes to the
official 350-1000px range, flattens transparency onto white, and
saves JPEG iteratively adjusting quality to land within 10-300 KB.
The output is then checked with the stdlib photo validator.
Install with: pip install "ivac-auto-appointment[photo]"
"""

from __future__ import annotations

import io
from pathlib import Path
from typing import Any, Callable

from .photo import MAX_BYTES, MAX_PX, MIN_BYTES, MIN_PX, validate_photo

INSTALL_MESSAGE = (
    "photo-resize needs Pillow, which is not installed. Install it with:\n"
    '  pip install "ivac-auto-appointment[photo]"\n'
    "or: pip install Pillow"
)


def _load_pillow() -> Any:
    try:
        from PIL import Image
    except ImportError as exc:
        raise RuntimeError(INSTALL_MESSAGE) from exc
    return Image


def crop_box(width: int, height: int, crop: str = "top") -> tuple[int, int, int, int]:
    """Square crop box; ``top`` biases upward to keep faces in frame."""
    if crop not in ("center", "top"):
        raise ValueError("crop must be 'center' or 'top'")
    side = min(width, height)
    left = (width - side) // 2
    if crop == "top":
        # Faces sit in the upper part of portrait photos: keep the top,
        # allowing only a small margin above the head.
        top = min(max(0, (height - side) // 6), height - side)
    else:
        top = (height - side) // 2
    return left, top, left + side, top + side


def choose_quality(save_at_quality: Callable[[int], bytes],
                   min_bytes: int = MIN_BYTES,
                   max_bytes: int = MAX_BYTES) -> tuple[int, bytes]:
    """Pick a JPEG quality whose output lands within the size window.

    Tries high quality first and steps down; if even the lowest
    quality is too large, returns that smallest result so the caller
    can report it honestly via the validator.
    """
    best: tuple[int, bytes] | None = None
    for quality in range(95, 24, -5):
        data = save_at_quality(quality)
        if len(data) <= max_bytes:
            if len(data) >= min_bytes:
                return quality, data
            # Too small at this quality: keep the largest under-limit
            # result seen (higher quality tried first).
            if best is None:
                best = (quality, data)
            return best
        best = (quality, data)
    assert best is not None
    return best


def pad_jpeg_to_minimum(data: bytes, min_bytes: int = MIN_BYTES) -> bytes:
    """Pad a too-small JPEG with COM segments to reach the 10 KB floor.

    Very compressible photos can land under the official 10 KB minimum
    even at quality 95. A JPEG comment (COM) segment is standards-
    compliant padding that decoders ignore.
    """
    if len(data) >= min_bytes or data[:2] != b"\xff\xd8":
        return data
    needed = min_bytes - len(data)
    segments = b""
    while needed > 0:
        payload_len = min(needed - 4, 65533)
        if payload_len < 0:
            payload_len = 0
        segment = (b"\xff\xfe" + (payload_len + 2).to_bytes(2, "big")
                   + b"ivac-auto-appointment".ljust(payload_len, b" ")
                   [:payload_len])
        segments += segment
        needed -= len(segment)
        if payload_len == 0:
            break
    return data[:2] + segments + data[2:]


def resize_photo(input_path: str | Path, output_path: str | Path,
                 size: int = 600, crop: str = "top") -> dict[str, Any]:
    """Resize a photo to the official spec; return a report dict."""
    if not MIN_PX <= size <= MAX_PX:
        raise ValueError(
            f"size must be between {MIN_PX} and {MAX_PX}px (official spec)")
    Image = _load_pillow()
    source = Path(input_path)
    if not source.exists():
        raise FileNotFoundError(f"photo file not found: {input_path}")
    with Image.open(source) as image:
        image.load()
        # Flatten transparency onto white (official: white background).
        if image.mode in ("RGBA", "LA", "P"):
            rgba = image.convert("RGBA")
            background = Image.new("RGB", rgba.size, (255, 255, 255))
            background.paste(rgba, mask=rgba.split()[-1])
            image = background
        else:
            image = image.convert("RGB")
        box = crop_box(image.width, image.height, crop=crop)
        image = image.crop(box).resize((size, size), Image.LANCZOS)

        def save_at_quality(quality: int) -> bytes:
            buffer = io.BytesIO()
            image.save(buffer, format="JPEG", quality=quality,
                       optimize=True)
            return buffer.getvalue()

        quality, data = choose_quality(save_at_quality)
        data = pad_jpeg_to_minimum(data)
    target = Path(output_path)
    target.write_bytes(data)
    report = validate_photo(target)
    report.update({
        "input": str(source),
        "output": str(target),
        "requested_size": size,
        "crop": crop,
        "jpeg_quality": quality,
    })
    return report
