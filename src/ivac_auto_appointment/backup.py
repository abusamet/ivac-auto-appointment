# SPDX-License-Identifier: MIT
"""Backup / restore of queue + profiles as one local JSON file.

The backup contains personal data unless ``redact=True`` — treat the
unredacted file like the profile itself: keep it local, never commit
or share it. Redacted backups are for sharing status safely and
cannot be used to refill forms.
"""

from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any

from .queue import FamilyQueue
from .schedule import DHAKA
from .store import redact_profile

BACKUP_VERSION = 1


def export_backup(queue: FamilyQueue,
                  profiles: dict[str, dict[str, Any]] | None = None,
                  redact: bool = False,
                  now: datetime | None = None) -> dict[str, Any]:
    """Build the backup document (queue + named profile dicts)."""
    now = now or datetime.now(DHAKA)
    document: dict[str, Any] = {
        "backup_version": BACKUP_VERSION,
        "exported_at": now.astimezone(DHAKA).isoformat(),
        "redacted": redact,
        "queue": queue.to_dict(),
        "profiles": profiles or {},
    }
    if redact:
        document = redact_profile(document)
        document["redacted"] = True
    return document


def write_backup(document: dict[str, Any], path: str | Path) -> Path:
    target = Path(path)
    target.write_text(json.dumps(document, indent=2, ensure_ascii=False)
                      + "\n", encoding="utf-8")
    return target


def read_backup(path: str | Path) -> dict[str, Any]:
    target = Path(path)
    if not target.exists():
        raise FileNotFoundError(f"backup file not found: {path}")
    document = json.loads(target.read_text(encoding="utf-8"))
    if not isinstance(document, dict) or "queue" not in document:
        raise ValueError("not an ivac-auto-appointment backup file")
    return document


def restore_backup(document: dict[str, Any]) -> tuple[FamilyQueue, dict[str, Any]]:
    """Rebuild the queue and profile dicts from a backup document."""
    queue = FamilyQueue.from_dict(document.get("queue", {}))
    profiles = document.get("profiles", {}) or {}
    return queue, profiles


def safe_profile_filename(name: str) -> str:
    """Filesystem-safe profile filename for a restored applicant."""
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "applicant"
    return f"{slug}.profile.json"
