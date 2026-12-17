# SPDX-License-Identifier: MIT
"""Local profile storage and redaction helpers.

Profiles contain sensitive personal data. They stay in a local JSON file
chosen by the applicant, are excluded from git by default, and should be
redacted before sharing logs or screenshots.
"""

from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

from .profile import Profile

SENSITIVE_KEYS = {
    "passport_no",
    "citizenship_national_id",
    "phone",
    "mobile",
    "email",
    "previous_visa_number",
    "application_id",
    "employer_phone",
    "hotel_phone",
}


def load_profile(path: str | Path) -> Profile:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return Profile.from_dict(data)


def save_profile(profile: Profile, path: str | Path) -> Path:
    target = Path(path)
    target.write_text(
        json.dumps(profile.to_dict(), indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return target


def mask_value(value: str, keep: int = 2) -> str:
    """Mask a value keeping only the last ``keep`` characters."""
    text = str(value)
    if not text:
        return ""
    if "@" in text:  # email: keep first letter and domain
        local, _, domain = text.partition("@")
        return f"{local[:1]}***@{domain}"
    if len(text) <= keep:
        return "***"
    return "***" + text[-keep:]


def redact_profile(data: dict[str, Any]) -> dict[str, Any]:
    """Return a deep copy with sensitive fields masked (last 2-3 chars)."""
    result = copy.deepcopy(data)

    def walk(node: Any) -> None:
        if isinstance(node, dict):
            for key, value in list(node.items()):
                if key in SENSITIVE_KEYS and isinstance(value, str) and value:
                    node[key] = mask_value(value, keep=3 if key == "email" else 2)
                else:
                    walk(value)
        elif isinstance(node, list):
            for item in node:
                walk(item)

    walk(result)
    return result
