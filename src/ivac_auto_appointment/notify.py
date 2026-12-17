# SPDX-License-Identifier: MIT
"""Window-opening reminders: console, webhook, optional email.

Channels are configured only through environment variables; no
credentials are hardcoded or stored. Email uses SMTP settings the user
provides (IVAC_SMTP_HOST/PORT/USER/PASSWORD/FROM/TO). Reminders are
about the user's own booking preparation — they never book, log in,
or touch OTP/CAPTCHA/payment.
"""

from __future__ import annotations

import json
import os
import smtplib
import urllib.request
from datetime import datetime
from email.message import EmailMessage
from typing import Any, Mapping

from .schedule import DHAKA, next_booking_window, next_slot_release
from .slotcheck import USER_AGENT

WEBHOOK_ENV = "IVAC_NOTIFY_WEBHOOK_URL"
SMTP_ENVS = ("IVAC_SMTP_HOST", "IVAC_SMTP_PORT", "IVAC_SMTP_USER",
             "IVAC_SMTP_PASSWORD", "IVAC_SMTP_FROM", "IVAC_SMTP_TO")


def build_reminder(moment: datetime | None = None) -> dict[str, Any]:
    """Reminder payload for the next booking window / slot release."""
    moment = moment or datetime.now(DHAKA)
    window = next_booking_window(moment)
    release = next_slot_release(moment.date())
    if window["open_now"]:
        headline = "IVAC booking window is OPEN now"
    else:
        headline = f"IVAC booking window opens {window['opens_at']}"
    message = (
        f"{headline} (closes {window['closes_at']}, Asia/Dhaka). "
        f"Next Thursday slot release: {release.isoformat()}. "
        "Before signing in: original webfile PDF(s) ready (under 30 "
        "days), centre/date preferences decided, payment ready "
        "(BDT 1,500, verify fee). The session limit is 15 minutes. "
        "Verify hours on ivacbd.com — they change."
    )
    return {
        "title": headline,
        "message": message,
        "next_window": window,
        "next_slot_release": release.isoformat(),
        "generated_at": moment.astimezone(DHAKA).isoformat(),
    }


def configured_channels(env: Mapping[str, str] | None = None) -> dict[str, bool]:
    """Which channels are configured (booleans only, never secrets)."""
    env = os.environ if env is None else env
    return {
        "console": True,
        "webhook": bool(env.get(WEBHOOK_ENV, "").strip()),
        "email": bool(env.get("IVAC_SMTP_HOST", "").strip()
                      and env.get("IVAC_SMTP_TO", "").strip()),
    }


def send_webhook(payload: dict[str, Any],
                 env: Mapping[str, str] | None = None) -> bool:
    """POST the reminder to IVAC_NOTIFY_WEBHOOK_URL if set."""
    env = os.environ if env is None else env
    url = env.get(WEBHOOK_ENV, "").strip()
    if not url:
        return False
    body = json.dumps({"text": payload["message"], **payload}).encode()
    request = urllib.request.Request(
        url, data=body,
        headers={"Content-Type": "application/json",
                 "User-Agent": USER_AGENT})
    urllib.request.urlopen(request, timeout=15).read()
    return True


def send_email(payload: dict[str, Any],
               env: Mapping[str, str] | None = None,
               smtp_factory: Any = None) -> bool:
    """Send the reminder via user-configured SMTP (env vars only)."""
    env = os.environ if env is None else env
    host = env.get("IVAC_SMTP_HOST", "").strip()
    recipient = env.get("IVAC_SMTP_TO", "").strip()
    if not host or not recipient:
        return False
    port = int(env.get("IVAC_SMTP_PORT", "587") or "587")
    sender = env.get("IVAC_SMTP_FROM", "").strip() or env.get(
        "IVAC_SMTP_USER", "").strip() or recipient
    msg = EmailMessage()
    msg["Subject"] = payload["title"]
    msg["From"] = sender
    msg["To"] = recipient
    msg.set_content(payload["message"])
    factory = smtp_factory or smtplib.SMTP
    with factory(host, port, timeout=30) as server:
        if hasattr(server, "starttls"):
            server.starttls()
        user = env.get("IVAC_SMTP_USER", "").strip()
        password = env.get("IVAC_SMTP_PASSWORD", "")
        if user and password and hasattr(server, "login"):
            server.login(user, password)
        server.send_message(msg)
    return True


def dispatch_reminder(payload: dict[str, Any], send: bool = False,
                      env: Mapping[str, str] | None = None) -> dict[str, Any]:
    """Console always; webhook/email only when ``send`` is True."""
    result: dict[str, Any] = {
        "payload": payload,
        "channels_configured": configured_channels(env),
        "sent": {"console": True, "webhook": False, "email": False},
        "dry_run": not send,
    }
    if send:
        result["sent"]["webhook"] = send_webhook(payload, env=env)
        result["sent"]["email"] = send_email(payload, env=env)
    return result
