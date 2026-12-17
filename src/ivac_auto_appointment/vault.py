# SPDX-License-Identifier: MIT
"""Document vault checklist — local files, hashes, expiry tracking.

Tracks where each applicant's documents live on their own disk,
whether they are present, whether the file changed since it was
recorded (sha256), and expiry dates (e.g. passport). Document
contents are never read into the queue, copied, or uploaded.
"""

from __future__ import annotations

import hashlib
from datetime import date
from pathlib import Path
from typing import Any

from .queue import DocumentRecord, FamilyQueue, QueueEntry

# General guidance only — category requirements vary; verify officially.
EXPECTED_KINDS = ["passport", "photo", "webfile", "nid",
                  "bank-statement", "utility-bill"]


def sha256_file(path: str | Path) -> str:
    """Streaming sha256 of a local file (integrity check only)."""
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def add_document(queue: FamilyQueue, name: str, kind: str, path: str,
                 expiry_date: str = "") -> DocumentRecord:
    """Record a document for an applicant, hashing it if it exists."""
    entry = queue.get(name)
    record = DocumentRecord(
        kind=kind.strip().lower(), path=path, expiry_date=expiry_date,
        sha256=sha256_file(path) if Path(path).exists() else "")
    entry.documents = [d for d in entry.documents if d.kind != record.kind]
    entry.documents.append(record)
    return record


def _check_record(record: DocumentRecord, today: date) -> dict[str, Any]:
    target = Path(record.path) if record.path else None
    present = bool(target and target.exists())
    hash_ok: bool | None = None
    if present and record.sha256:
        hash_ok = sha256_file(target) == record.sha256
    expiry_status = "unknown"
    days_left: int | None = None
    if record.expiry_date:
        try:
            expiry = date.fromisoformat(record.expiry_date.strip())
            days_left = (expiry - today).days
            if days_left < 0:
                expiry_status = "expired"
            elif days_left < 180:
                expiry_status = "under-6-months"
            else:
                expiry_status = "ok"
        except ValueError:
            expiry_status = "invalid-date"
    return {
        "kind": record.kind,
        "path": record.path,
        "present": present,
        "hash_ok": hash_ok,
        "expiry_date": record.expiry_date,
        "expiry_status": expiry_status,
        "days_until_expiry": days_left,
    }


def check_entry(entry: QueueEntry, today: date | None = None,
                expected: list[str] | None = None) -> dict[str, Any]:
    """Vault report for one applicant: present/missing/hash/expiry."""
    today = today or date.today()
    expected = EXPECTED_KINDS if expected is None else expected
    documents = [_check_record(d, today) for d in entry.documents]
    tracked = {d["kind"] for d in documents}
    problems = []
    for doc in documents:
        if not doc["present"]:
            problems.append(f"{doc['kind']}: file missing at {doc['path']}")
        if doc["hash_ok"] is False:
            problems.append(f"{doc['kind']}: file changed since recorded "
                            "(sha256 mismatch) — re-check it is the "
                            "original, unedited document")
        if doc["expiry_status"] == "expired":
            problems.append(f"{doc['kind']}: expired on {doc['expiry_date']}")
        elif doc["expiry_status"] == "under-6-months":
            problems.append(
                f"{doc['kind']}: expires in {doc['days_until_expiry']} "
                "days (passport should have 6+ months validity)")
    missing_kinds = [k for k in expected if k not in tracked]
    return {
        "name": entry.name,
        "documents": documents,
        "missing_kinds": missing_kinds,
        "problems": problems,
        "ready": not problems and not missing_kinds,
    }


def check_queue(queue: FamilyQueue, today: date | None = None) -> dict[str, Any]:
    """Vault report for the whole family queue."""
    entries = [check_entry(e, today=today) for e in queue.entries]
    return {"entries": entries,
            "all_ready": bool(entries) and all(e["ready"] for e in entries)}
