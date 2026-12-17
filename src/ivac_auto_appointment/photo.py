# SPDX-License-Identifier: MIT
"""Applicant photo validator (local, stdlib only).

Official spec (indianvisa-bangladesh.nic.in): JPEG, 10-300 KB, square,
350x350 to 1000x1000 px, plain light/white background, full face.
Background/face quality cannot be checked with the stdlib, so this
validates format, size and dimensions and reminds about the rest.
Nothing is uploaded anywhere.
"""

from __future__ import annotations

import struct
from pathlib import Path
from typing import Any

MIN_BYTES = 10 * 1024
MAX_BYTES = 300 * 1024
MIN_PX = 350
MAX_PX = 1000

_SOF_MARKERS = {0xC0, 0xC1, 0xC2}  # baseline / extended / progressive
_STANDALONE = {0x01, *range(0xD0, 0xDA)}  # TEM, RSTn, SOI, EOI: no length


def jpeg_dimensions(data: bytes) -> tuple[int, int] | None:
    """Return (width, height) from the first JPEG SOF segment, or None."""
    if len(data) < 4 or data[:2] != b"\xff\xd8":
        return None
    pos = 2
    while pos + 1 < len(data):
        if data[pos] != 0xFF:
            pos += 1
            continue
        marker = data[pos + 1]
        if marker == 0xDA:  # start of scan: header segments are over
            return None
        if marker in _STANDALONE or marker == 0xFF:
            pos += 2
            continue
        if pos + 4 > len(data):
            return None
        length = struct.unpack(">H", data[pos + 2:pos + 4])[0]
        if length < 2:
            return None
        if marker in _SOF_MARKERS:
            if pos + 9 > len(data):
                return None
            height, width = struct.unpack(">HH", data[pos + 5:pos + 9])
            return width, height
        pos += 2 + length
    return None


def validate_photo_bytes(data: bytes) -> dict[str, Any]:
    """Check photo bytes against the official JPEG/size/dimension rules."""
    size = len(data)
    dims = jpeg_dimensions(data)
    width, height = dims if dims else (None, None)
    rules = [
        {"rule": "jpeg_format", "ok": dims is not None,
         "detail": (f"JPEG {width}x{height}px" if dims
                    else "not a readable JPEG (missing SOI/SOF markers)")},
        {"rule": "file_size_10_300kb", "ok": MIN_BYTES <= size <= MAX_BYTES,
         "detail": f"{size / 1024:.1f} KB (allowed 10-300 KB)"},
        {"rule": "square", "ok": bool(dims) and width == height,
         "detail": (f"{width}x{height}px" if dims else "dimensions unknown")},
        {"rule": "dimensions_350_1000px",
         "ok": bool(dims) and MIN_PX <= width <= MAX_PX
         and MIN_PX <= height <= MAX_PX,
         "detail": (f"{width}x{height}px (allowed 350-1000px each side)"
                    if dims else "dimensions unknown")},
    ]
    return {
        "ok": all(r["ok"] for r in rules),
        "format": "jpeg" if dims else "unknown",
        "width": width,
        "height": height,
        "size_bytes": size,
        "rules": rules,
        "manual_checks": [
            "Plain white/light background, no shadows or borders",
            "Full face, front view, eyes open, head centred",
            "Recent photo (under 3 months), same as printed 2x2 inch copy",
        ],
    }


def validate_photo(path: str | Path) -> dict[str, Any]:
    """Validate a photo file on local disk. Never uploads anything."""
    target = Path(path)
    if not target.exists():
        raise FileNotFoundError(f"photo file not found: {path}")
    result = validate_photo_bytes(target.read_bytes())
    result["path"] = str(target)
    return result
