# SPDX-License-Identifier: MIT
"""Booking-day runbook generator.

A timed, printable checklist for slot-release day. The human does the
booking inside IVAC's 15-minute session; this only helps them prepare.
"""

from __future__ import annotations

from datetime import date

from .queue import FamilyQueue
from .schedule import next_slot_release
from .store import mask_value


def generate_runbook(queue: FamilyQueue, release_day: date | None = None,
                     today: date | None = None) -> str:
    release_day = release_day or next_slot_release(today)
    lines = [
        f"# IVAC booking-day runbook — {release_day.isoformat()}",
        "",
        "Slots for the next two weeks open on Thursday (last working day). "
        "Booking hours per IVAC FAQ: Sun-Thu 12:00-17:00, Sat 10:00-12:00 "
        "(Asia/Dhaka) — verify current hours on ivacbd.com; they change. "
        "No same-day booking.",
        "",
        "## Applicants in this booking",
    ]
    if queue.entries:
        for e in queue.entries:
            age = e.webfile(today=today)
            lines.append(
                f"- **{e.name}** ({e.role}) — status `{e.status}`, "
                f"Application ID `{mask_value(e.application_id) or '(missing)'}`, "
                f"webfile: {age['message']}")
            if e.centre_preferences or e.earliest_date or e.latest_date:
                centres = ", ".join(e.centre_preferences) or "(not set)"
                lines.append(
                    f"  - Centre preferences (ranked): {centres}; "
                    f"acceptable dates: {e.earliest_date or '…'} to "
                    f"{e.latest_date or '…'}")
    else:
        lines.append("- _(queue empty — add applicants with `queue add`)_")
    lines += [
        "",
        "## Before the window opens",
        "- [ ] IVAC login ready (mobile + password); phone in hand for OTP "
        "— never share OTPs with anyone",
        "- [ ] Primary webfile PDF ready (original, unedited, under 30 days)",
        "- [ ] Secondary webfile PDFs ready (max 3 more, 4 applicants total)",
        "- [ ] Centre decided (jurisdiction by residence district) and "
        "date preferences ranked",
        "- [ ] Payment ready: card / bKash / Nagad / internet banking / "
        "Bangla QR, BDT 1,500 per applicant processing fee (verify fee)",
        "- [ ] Stable internet, charger plugged in, quiet room",
        "",
        "## During the 15-minute session",
        "- **0-2 min:** Sign in (OTP yourself), Book Your Appointment",
        "- **2-5 min:** Upload primary webfile PDF, then secondary PDFs",
        "- **5-8 min:** Select IVAC centre and date",
        "- **8-13 min:** Pay; do not refresh during payment",
        "- **13-15 min:** Download invoice, save/screenshot confirmation",
        "",
        "## After booking",
        "- [ ] Record invoice details: `queue update` with method, "
        "transaction ref, invoice file path",
        "- [ ] Print appointment confirmation + application forms, sign them",
        "- [ ] Prepare documents with the `checklist` command",
        "",
        "> ⚠️ Confirmed appointments cannot be cancelled, rescheduled or "
        "transferred. Agents/touts are strictly not authorized by IVAC — "
        "book only for yourself/your family. Verify rules on "
        "ivacbd.com/faq/appointment.",
    ]
    return "\n".join(lines) + "\n"
