# SPDX-License-Identifier: MIT
"""Calendar (.ics) export for slot releases and booking windows.

Generates a standard iCalendar file the applicant can import into
Google/Apple/Outlook Calendar: Thursday slot releases, daily booking
windows (Asia/Dhaka), and optionally their appointment date. Local
file only; no account access, no booking automation.
"""

from __future__ import annotations

import hashlib
from datetime import date, datetime, time, timedelta

from .schedule import BookingHours, DHAKA, next_slot_release

_VTIMEZONE = [
    "BEGIN:VTIMEZONE",
    "TZID:Asia/Dhaka",
    "BEGIN:STANDARD",
    "DTSTART:19700101T000000",
    "TZOFFSETFROM:+0600",
    "TZOFFSETTO:+0600",
    "TZNAME:+06",
    "END:STANDARD",
    "END:VTIMEZONE",
]


def _escape(text: str) -> str:
    return (text.replace("\\", "\\\\").replace(";", r"\;")
            .replace(",", r"\,").replace("\n", r"\n"))


def _uid(kind: str, stamp: str) -> str:
    digest = hashlib.sha256(f"{kind}:{stamp}".encode()).hexdigest()[:16]
    return f"ivac-{kind}-{digest}@ivac-auto-appointment"


def _event(kind: str, start: datetime, end: datetime, summary: str,
           description: str, now: datetime) -> list[str]:
    fmt = "%Y%m%dT%H%M%S"
    return [
        "BEGIN:VEVENT",
        f"UID:{_uid(kind, start.isoformat())}",
        f"DTSTAMP:{now.astimezone(DHAKA).strftime(fmt)}",
        f"DTSTART;TZID=Asia/Dhaka:{start.strftime(fmt)}",
        f"DTEND;TZID=Asia/Dhaka:{end.strftime(fmt)}",
        f"SUMMARY:{_escape(summary)}",
        f"DESCRIPTION:{_escape(description)}",
        "BEGIN:VALARM",
        "TRIGGER:-PT30M",
        "ACTION:DISPLAY",
        f"DESCRIPTION:{_escape(summary)}",
        "END:VALARM",
        "END:VEVENT",
    ]


def build_calendar(start: date | None = None, weeks: int = 4,
                   appointment_date: date | None = None,
                   hours: BookingHours | None = None,
                   now: datetime | None = None) -> str:
    """Build .ics text: Thursday releases + booking windows + appointment."""
    hours = hours or BookingHours()
    now = now or datetime.now(DHAKA)
    start = start or now.astimezone(DHAKA).date()
    weeks = max(1, min(weeks, 12))
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0",
             "PRODID:-//ivac-auto-appointment//EN", *_VTIMEZONE]

    release = next_slot_release(start)
    for i in range(weeks):
        day = release + timedelta(weeks=i)
        window = hours.window_for(day) or (time(12, 0), time(17, 0))
        begin = datetime.combine(day, window[0], tzinfo=DHAKA)
        lines += _event(
            "slot-release", begin, begin + timedelta(minutes=30),
            "IVAC slot release (Thursday)",
            "Slots for the next two weeks open today (IVAC FAQ). "
            "Have webfile PDF(s), centre/date preferences and payment "
            "ready; the booking session limit is 15 minutes. "
            "Verify hours on ivacbd.com.", now)

    for offset in range(weeks * 7):
        day = start + timedelta(days=offset)
        window = hours.window_for(day)
        if not window:
            continue
        begin = datetime.combine(day, window[0], tzinfo=DHAKA)
        end = datetime.combine(day, window[1], tzinfo=DHAKA)
        lines += _event(
            "booking-window", begin, end,
            "IVAC booking window",
            "IVAC appointment booking hours (Asia/Dhaka). No same-day "
            "booking. Webfile PDF must be original and under 30 days "
            "old. Verify current hours on ivacbd.com.", now)

    if appointment_date is not None:
        begin = datetime.combine(appointment_date, time(9, 0), tzinfo=DHAKA)
        lines += _event(
            "appointment", begin, begin + timedelta(hours=2),
            "IVAC appointment — submit documents",
            "Bring printed signed application form, appointment slip/"
            "invoice, passport, photo and supporting documents. "
            "Arrive early; verify centre and time on your slip.", now)

    lines.append("END:VCALENDAR")
    return "\r\n".join(lines) + "\r\n"
