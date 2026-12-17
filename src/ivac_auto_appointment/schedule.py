# SPDX-License-Identifier: MIT
"""IVAC booking schedule, centres and fee information.

Source: IVAC Appointment FAQ (https://www.ivacbd.com/faq/appointment),
effective 16 Aug 2026, checked Dec 2026. Schedules and fees CHANGE —
a 17 Dec 2026 site notice showed Sun-Thu hours of 12:30-17:00 instead
of the FAQ's 12:00-17:00. Hours are therefore configurable, defaults
come from the FAQ, and users must verify on the official site.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

DHAKA = ZoneInfo("Asia/Dhaka")

FEE_BDT = 1500  # IVAC processing fee from 10 Aug 2025; verify officially
PAYMENT_METHODS = ["card", "bKash", "Nagad", "internet banking", "Bangla QR"]
SESSION_LIMIT_MINUTES = 15
WEBFILE_MAX_AGE_DAYS = 30
WEBFILE_WARN_AGE_DAYS = 25

# Jurisdiction is by residence district; applying at the wrong centre
# risks rejection. Verify your centre on the official site.
CENTRES = [
    {"name": "Dhaka (Jamuna Future Park)", "city": "Dhaka"},
    {"name": "Dhaka (Dhanmondi)", "city": "Dhaka"},
    {"name": "Chattogram", "city": "Chattogram"},
    {"name": "Rajshahi", "city": "Rajshahi"},
    {"name": "Sylhet", "city": "Sylhet"},
    {"name": "Khulna", "city": "Khulna"},
]


@dataclass
class BookingHours:
    """Configurable booking windows (Asia/Dhaka). Defaults from the FAQ."""

    sun_thu: tuple[time, time] = (time(12, 0), time(17, 0))
    saturday: tuple[time, time] = (time(10, 0), time(12, 0))
    friday_open: bool = False
    note: str = ("Defaults from IVAC FAQ effective 16 Aug 2026; a site "
                 "notice on 17 Dec 2026 showed 12:30-17:00 Sun-Thu. "
                 "Verify current hours on ivacbd.com before booking.")

    def window_for(self, day: date) -> tuple[time, time] | None:
        weekday = day.weekday()  # Mon=0 ... Sun=6
        if weekday == 4:  # Friday
            return self.sun_thu if self.friday_open else None
        if weekday == 5:  # Saturday
            return self.saturday
        return self.sun_thu  # Sun-Thu


def is_booking_window_open(moment: datetime | None = None,
                           hours: BookingHours | None = None) -> dict:
    """Check whether IVAC booking is open at ``moment`` (Asia/Dhaka)."""
    hours = hours or BookingHours()
    moment = moment or datetime.now(DHAKA)
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=DHAKA)
    local = moment.astimezone(DHAKA)
    window = hours.window_for(local.date())
    open_now = bool(window and window[0] <= local.time() < window[1])
    return {
        "open": open_now,
        "local_time": local.isoformat(),
        "window": (f"{window[0].strftime('%H:%M')}-{window[1].strftime('%H:%M')}"
                   if window else "closed"),
        "note": hours.note,
        "same_day_booking": False,
    }


def next_slot_release(today: date | None = None) -> date:
    """Next Thursday, when slots for the following two weeks open.

    Per the FAQ, slots open on Thursday (or the last working day of the
    week). If today is Thursday, today is the release day.
    """
    today = today or datetime.now(DHAKA).date()
    days_ahead = (3 - today.weekday()) % 7  # Thursday = 3
    return today + timedelta(days=days_ahead)


def webfile_age(registration_date: str, today: date | None = None) -> dict:
    """Age check for the webfile PDF: original, not older than 30 days."""
    today = today or datetime.now(DHAKA).date()
    try:
        registered = date.fromisoformat(str(registration_date).strip())
    except (ValueError, TypeError):
        return {"status": "unknown", "age_days": None,
                "message": "Registration date missing/invalid — cannot "
                           "check webfile age (must be under 30 days)."}
    age = (today - registered).days
    if age > WEBFILE_MAX_AGE_DAYS:
        status, message = "error", (
            f"Webfile is {age} days old — over the 30-day limit. "
            "Register again to get a fresh webfile before booking.")
    elif age >= WEBFILE_WARN_AGE_DAYS:
        status, message = "warning", (
            f"Webfile is {age} days old — it expires for booking at "
            "30 days. Book soon or re-register.")
    else:
        status, message = "ok", f"Webfile is {age} days old (limit 30)."
    return {"status": status, "age_days": age, "message": message}


def next_booking_window(moment: datetime | None = None,
                        hours: BookingHours | None = None) -> dict:
    """Next booking window at/after ``moment`` (Asia/Dhaka).

    If a window is open now, that window is returned with
    ``open_now=True``. Used for reminders, calendar export and the
    dashboard countdown. Hours are configurable; verify officially.
    """
    hours = hours or BookingHours()
    moment = moment or datetime.now(DHAKA)
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=DHAKA)
    local = moment.astimezone(DHAKA)
    for offset in range(15):
        day = local.date() + timedelta(days=offset)
        window = hours.window_for(day)
        if not window:
            continue
        opens = datetime.combine(day, window[0], tzinfo=DHAKA)
        closes = datetime.combine(day, window[1], tzinfo=DHAKA)
        if local < closes:
            return {
                "open_now": opens <= local < closes,
                "opens_at": opens.isoformat(),
                "closes_at": closes.isoformat(),
                "seconds_until_open": max(
                    0, int((opens - local).total_seconds())),
                "note": hours.note,
            }
    raise RuntimeError("no booking window found in the next 15 days")


def webfile_deadline(registration_date: str) -> str:
    """ISO date when the webfile hits the 30-day booking limit (or '')."""
    try:
        registered = date.fromisoformat(str(registration_date).strip())
    except (ValueError, TypeError):
        return ""
    return (registered + timedelta(days=WEBFILE_MAX_AGE_DAYS)).isoformat()
