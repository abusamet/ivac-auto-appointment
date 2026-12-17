# SPDX-License-Identifier: MIT
"""Family queue manager — up to 4 applicants, stored locally.

IVAC allows one primary webfile plus up to 3 secondary webfiles per
booking (max 4 applicants). This tracks a family's own applicants only.
It is NOT an agent/tout booking tool: the IVAC FAQ states agents and
touts are strictly not authorized, and this module has no booking,
payment, CAPTCHA or OTP automation of any kind. Invoice fields are
records typed in by the human after they pay themselves.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import date
from pathlib import Path
from typing import Any

from .schedule import FEE_BDT, webfile_age

MAX_APPLICANTS = 4
STATUS_PIPELINE = [
    "profile-ready",
    "registered",
    "webfile-ready",
    "ivac-account",
    "booked",
    "paid",
    "invoice-saved",
    "submitted",
]


@dataclass
class InvoiceRecord:
    amount_bdt: int = FEE_BDT
    method: str = ""
    transaction_ref: str = ""  # entered by the human; never auto-paid
    invoice_path: str = ""


@dataclass
class DocumentRecord:
    """One local document tracked in the vault checklist.

    Only the path, expiry and a sha256 integrity hash are stored —
    never the document contents. Files stay on the applicant's disk.
    """

    kind: str  # passport / photo / webfile / nid / bank-statement / ...
    path: str = ""
    expiry_date: str = ""  # e.g. passport expiry, YYYY-MM-DD
    sha256: str = ""


@dataclass
class QueueEntry:
    name: str
    role: str = "secondary"  # primary | secondary
    profile_path: str = ""
    application_id: str = ""
    registration_date: str = ""
    passport_no: str = ""
    mobile: str = ""
    status: str = "profile-ready"
    invoice: InvoiceRecord = field(default_factory=InvoiceRecord)
    centre_preferences: list[str] = field(default_factory=list)
    earliest_date: str = ""
    latest_date: str = ""
    documents: list[DocumentRecord] = field(default_factory=list)

    def webfile(self, today: date | None = None) -> dict:
        return webfile_age(self.registration_date, today=today)


@dataclass
class FamilyQueue:
    entries: list[QueueEntry] = field(default_factory=list)

    def add(self, entry: QueueEntry) -> QueueEntry:
        if entry.role not in ("primary", "secondary"):
            raise ValueError("role must be 'primary' or 'secondary'")
        if entry.status not in STATUS_PIPELINE:
            raise ValueError(f"unknown status {entry.status!r}")
        if len(self.entries) >= MAX_APPLICANTS:
            raise ValueError(
                f"family queue is full: IVAC allows max {MAX_APPLICANTS} "
                "applicants per booking (1 primary + 3 secondary)")
        if entry.role == "primary" and any(e.role == "primary" for e in self.entries):
            raise ValueError("queue already has a primary applicant")
        if any(e.name.lower() == entry.name.lower() for e in self.entries):
            raise ValueError(f"{entry.name!r} is already in the queue")
        self.entries.append(entry)
        return entry

    def get(self, name: str) -> QueueEntry:
        for entry in self.entries:
            if entry.name.lower() == name.lower():
                return entry
        raise KeyError(f"no queue entry named {name!r}")

    def update_status(self, name: str, new_status: str) -> QueueEntry:
        if new_status not in STATUS_PIPELINE:
            raise ValueError(f"unknown status {new_status!r}; "
                             f"choose from {STATUS_PIPELINE}")
        entry = self.get(name)
        current = STATUS_PIPELINE.index(entry.status)
        target = STATUS_PIPELINE.index(new_status)
        if target < current:
            raise ValueError(
                f"status cannot move backwards ({entry.status} -> {new_status})")
        entry.status = new_status
        return entry

    def summary(self, today: date | None = None) -> dict[str, Any]:
        return {
            "total": len(self.entries),
            "max_applicants": MAX_APPLICANTS,
            "by_status": {s: sum(1 for e in self.entries if e.status == s)
                          for s in STATUS_PIPELINE},
            "entries": [
                {"name": e.name, "role": e.role, "status": e.status,
                 "centre_preferences": e.centre_preferences,
                 "earliest_date": e.earliest_date,
                 "latest_date": e.latest_date,
                 "documents_tracked": len(e.documents),
                 "webfile": e.webfile(today=today)}
                for e in self.entries
            ],
        }

    def to_dict(self) -> dict[str, Any]:
        return {"entries": [asdict(e) for e in self.entries]}

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "FamilyQueue":
        queue = cls()
        for raw in data.get("entries", []):
            raw = dict(raw)
            invoice = InvoiceRecord(**(raw.pop("invoice", {}) or {}))
            documents = [DocumentRecord(**d)
                         for d in (raw.pop("documents", []) or [])]
            queue.add(QueueEntry(invoice=invoice, documents=documents, **raw))
        return queue

    def save(self, path: str | Path) -> Path:
        target = Path(path)
        target.write_text(json.dumps(self.to_dict(), indent=2,
                                     ensure_ascii=False) + "\n",
                          encoding="utf-8")
        return target

    @classmethod
    def load(cls, path: str | Path) -> "FamilyQueue":
        target = Path(path)
        if not target.exists():
            return cls()
        return cls.from_dict(json.loads(target.read_text(encoding="utf-8")))
