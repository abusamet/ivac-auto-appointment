# SPDX-License-Identifier: MIT
"""15-minute booking-session prep sheet.

Per the IVAC Appointment FAQ, the whole booking session — sign in,
upload webfile PDF(s), choose centre and date, pay — must finish within
15 minutes or the slot is released. This module builds a prep checklist
so everything is ready before the clock starts. The human still does
the booking; this tool never books, pays, or bypasses anything.
"""

from __future__ import annotations

from datetime import date

from .profile import Profile
from .schedule import (
    CENTRES, FEE_BDT, PAYMENT_METHODS, SESSION_LIMIT_MINUTES,
    is_booking_window_open, next_slot_release, webfile_age,
)
from .store import mask_value


def build_session_prep(profile: Profile, today: date | None = None) -> dict:
    age = webfile_age(profile.appointment.registration_date, today=today)
    return {
        "session_limit_minutes": SESSION_LIMIT_MINUTES,
        "webfile": age,
        "application_id_masked": mask_value(profile.appointment.application_id),
        "ivac_centre": profile.appointment.ivac_centre,
        "centre_preferences": profile.appointment.centre_preferences,
        "earliest_date": profile.appointment.earliest_date,
        "latest_date": profile.appointment.latest_date,
        "date_preference": profile.appointment.appointment_date_preference,
        "payment_method_preference": profile.appointment.payment_method,
        "fee_bdt": FEE_BDT,
        "payment_methods": PAYMENT_METHODS,
        "centres": [c["name"] for c in CENTRES],
        "next_slot_release": next_slot_release(today).isoformat(),
        "booking_window": is_booking_window_open(),
        "warnings": [
            "Confirmed appointments cannot be cancelled, rescheduled or "
            "transferred (IVAC FAQ) — choose centre/date carefully.",
            "Appointment is confirmed only after successful payment; "
            "download the invoice after paying.",
            "If payment succeeds but the slot is unconfirmed, refund is "
            "via reconciliation and no invoice is issued.",
            "Webfile PDF must be the original, under 30 days old; "
            "edited PDFs are rejected.",
            "Wrong-centre applications risk rejection — jurisdiction is "
            "by residence district.",
            "Verify hours, fee and rules on ivacbd.com before booking; "
            "they change.",
        ],
    }


def session_prep_markdown(profile: Profile, today: date | None = None) -> str:
    prep = build_session_prep(profile, today=today)
    lines = [
        "# IVAC 15-minute booking-session prep",
        "",
        "The whole session must finish in **15 minutes** or the slot is "
        "released. Prepare everything below *before* signing in.",
        "",
        "## Before the clock starts",
        f"- [ ] Primary webfile PDF ready (original, unedited) — {prep['webfile']['message']}",
        "- [ ] Secondary webfile PDFs ready if booking for family "
        "(up to 3 more, max 4 applicants total)",
        f"- [ ] Application ID noted: `{prep['application_id_masked'] or '(missing)'}`",
        f"- [ ] IVAC centre decided: {prep['ivac_centre'] or '(not set)'} "
        f"(centres: {', '.join(prep['centres'])})",
        "- [ ] Ranked centre preferences: "
        + (", ".join(prep['centre_preferences']) or "(not set — decide "
           "fallbacks before the session, jurisdiction permitting)"),
        f"- [ ] Date preferences ranked: {prep['date_preference'] or '(not set)'} "
        "(no same-day booking)",
        "- [ ] Acceptable date range: "
        + (f"{prep['earliest_date'] or '…'} to {prep['latest_date'] or '…'}"
           if (prep['earliest_date'] or prep['latest_date'])
           else "(not set — set earliest/latest so you can decide fast)"),
        f"- [ ] Payment method ready: {prep['payment_method_preference'] or 'choose one'} "
        f"({', '.join(prep['payment_methods'])}); fee BDT {prep['fee_bdt']} "
        "processing (verify current fee officially)",
        "- [ ] Mobile + email ready for OTP (same email as visa application "
        "recommended); never share OTPs with anyone",
        f"- [ ] Booking window checked — next slot release (Thursday): "
        f"{prep['next_slot_release']}",
        "",
        "## Minute-by-minute",
        "- **0-2 min:** Sign in (mobile + password + OTP), Book Your Appointment",
        "- **2-5 min:** Upload primary webfile PDF (+ secondary PDFs)",
        "- **5-8 min:** Select IVAC centre (mission comes from primary "
        "webfile) and date",
        "- **8-13 min:** Pay (card / bKash / Nagad / internet banking / "
        "Bangla QR)",
        "- **13-15 min:** Download invoice; screenshot confirmation "
        "(redact before sharing)",
        "",
        "## Warnings",
    ]
    lines += [f"- ⚠️ {w}" for w in prep["warnings"]]
    lines += ["", "Source: IVAC Appointment FAQ, ivacbd.com/faq/appointment "
              "(effective 16 Aug 2026). Verify before booking."]
    return "\n".join(lines) + "\n"
