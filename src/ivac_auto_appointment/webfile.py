# SPDX-License-Identifier: MIT
"""Local webfile PDF field extractor (stdlib only, never uploads).

Reads the applicant's own downloaded visa-application PDF on local disk
and pulls out the Application ID, web registration date, visa type and
mission, so the 30-day webfile deadline can be computed without typing.
Handles uncompressed and FlateDecode content streams; it is a text
extractor, not a full PDF parser, and results should be eyeballed
against the printed form before booking.
"""

from __future__ import annotations

import re
import zlib
from datetime import date, timedelta
from pathlib import Path
from typing import Any

from .schedule import WEBFILE_MAX_AGE_DAYS, webfile_age

_APPLICATION_ID_RE = re.compile(r"\bBGD[A-Z0-9]{6,}\b")
_MISSION_RE = re.compile(
    r"BANGLADESH[-\s]?(DHAKA|CHITTAGONG|CHATTOGRAM|RAJSHAHI|KHULNA|SYLHET)",
    re.IGNORECASE)
_VISA_TYPES = [
    "Tourist Visa", "Medical Attendant Visa", "Medical Visa",
    "Business Visa", "Conference Visa", "Employment Visa", "Entry Visa",
    "Journalist Visa", "Research Visa", "Student Visa", "Transit Visa",
]
_MONTHS = {name: i + 1 for i, name in enumerate(
    ["JAN", "FEB", "MAR", "APR", "MAY", "JUN",
     "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"])}
_DATE_PATTERNS = [
    # Web Registration Date : 02-AUG-2026
    re.compile(r"(\d{1,2})[-\s](JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|"
               r"NOV|DEC)[A-Z]*[-\s](\d{4})", re.IGNORECASE),
    # 2026-08-02
    re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b"),
    # 02/08/2026 (dd/mm/yyyy, as printed on the form)
    re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b"),
]


def _unescape_pdf_string(text: str) -> str:
    return (text.replace(r"\(", "(").replace(r"\)", ")")
            .replace(r"\\", "\\").replace(r"\n", " ").replace(r"\r", " "))


def _text_from_content_stream(stream: bytes) -> str:
    raw = stream.decode("latin-1", errors="replace")
    pieces: list[str] = []
    # (text) Tj  and  [(te) 10 (xt)] TJ; allow one level of nested
    # parentheses, e.g. "DHAKA(BANGLADESH)" inside a shown string.
    string = r"\((?:\\.|[^()\\]|\([^()]*\))*\)"
    for match in re.finditer(string + r"\s*(?:Tj|'|\")", raw):
        pieces.append(_unescape_pdf_string(match.group(0)[1:].rsplit(")", 1)[0]))
    for match in re.finditer(r"\[((?:\\.|[^\]])*)\]\s*TJ", raw):
        for part in re.finditer(string, match.group(1)):
            pieces.append(_unescape_pdf_string(part.group(0)[1:-1]))
    return " ".join(pieces)


def extract_pdf_text(data: bytes) -> str:
    """Extract text from uncompressed / FlateDecode PDF streams."""
    texts: list[str] = []
    for match in re.finditer(rb"stream\r?\n(.*?)endstream", data, re.DOTALL):
        blob = match.group(1).rstrip(b"\r\n")
        try:
            blob = zlib.decompress(blob)
        except zlib.error:
            pass  # uncompressed stream: use as-is
        texts.append(_text_from_content_stream(blob))
    joined = " ".join(t for t in texts if t.strip())
    if joined.strip():
        return re.sub(r"\s+", " ", joined)
    # Fallback: some generators leave readable text outside streams.
    return re.sub(r"\s+", " ", data.decode("latin-1", errors="replace"))


def _parse_registration_date(text: str) -> date | None:
    # Prefer a date near a "registration" label; else first date found.
    labelled = re.search(
        r"registration[^0-9]{0,40}(.{0,30})", text, re.IGNORECASE)
    haystacks = [labelled.group(1)] if labelled else []
    haystacks.append(text)
    for haystack in haystacks:
        for pattern in _DATE_PATTERNS:
            match = pattern.search(haystack)
            if not match:
                continue
            try:
                if pattern is _DATE_PATTERNS[0]:
                    return date(int(match.group(3)),
                                _MONTHS[match.group(2).upper()[:3]],
                                int(match.group(1)))
                if pattern is _DATE_PATTERNS[1]:
                    return date(int(match.group(1)), int(match.group(2)),
                                int(match.group(3)))
                return date(int(match.group(3)), int(match.group(2)),
                            int(match.group(1)))
            except ValueError:
                continue
    return None


def parse_webfile_text(text: str, today: date | None = None) -> dict[str, Any]:
    """Parse extracted webfile text into booking-relevant fields."""
    app_match = _APPLICATION_ID_RE.search(text.upper())
    mission_match = _MISSION_RE.search(text)
    visa_type = next((v for v in _VISA_TYPES
                      if v.lower() in text.lower()), "")
    registered = _parse_registration_date(text)
    info: dict[str, Any] = {
        "application_id": app_match.group(0) if app_match else "",
        "mission": (f"BANGLADESH-{mission_match.group(1).upper()}"
                    if mission_match else ""),
        "visa_type": visa_type,
        "registration_date": registered.isoformat() if registered else "",
        "webfile": webfile_age(
            registered.isoformat() if registered else "", today=today),
        "deadline_30_days": (
            (registered + timedelta(days=WEBFILE_MAX_AGE_DAYS)).isoformat()
            if registered else ""),
        "note": "Extracted locally from your own PDF; verify against the "
                "printed form. Nothing was uploaded anywhere.",
    }
    return info


def webfile_info(path: str | Path, today: date | None = None) -> dict[str, Any]:
    """Read a local webfile PDF and return its parsed fields + age check."""
    target = Path(path)
    if not target.exists():
        raise FileNotFoundError(f"webfile PDF not found: {path}")
    data = target.read_bytes()
    if not data.startswith(b"%PDF"):
        raise ValueError(f"{path} is not a PDF file")
    info = parse_webfile_text(extract_pdf_text(data), today=today)
    info["path"] = str(target)
    return info
