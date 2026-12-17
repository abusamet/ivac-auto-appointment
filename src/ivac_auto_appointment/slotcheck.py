# SPDX-License-Identifier: MIT
"""Respectful appointment-slot checking.

Ethics are enforced in code: polling intervals below 60 seconds are
refused, the default interval is 5 minutes with jitter, errors back off
exponentially, requests identify the tool in the User-Agent, and there
is no login automation, CAPTCHA handling, or queue bypass of any kind.
"""

from __future__ import annotations

import hashlib
import json
import os
import random
import urllib.request
from pathlib import Path
from typing import Callable

MIN_INTERVAL_SECONDS = 60
DEFAULT_INTERVAL_SECONDS = 300
DEFAULT_URL = "https://appointment.ivacbd.com/"
USER_AGENT = (
    "ivac-auto-appointment/0.1.0 "
    "(+https://github.com/abusamet/ivac-auto-appointment; human-in-the-loop)"
)

FetchFn = Callable[[str], str]
NotifyFn = Callable[[str], None]


def enforce_interval(interval: float) -> float:
    if interval < MIN_INTERVAL_SECONDS:
        raise ValueError(
            f"poll interval {interval}s refused: minimum is "
            f"{MIN_INTERVAL_SECONDS}s to avoid burdening the IVAC site"
        )
    return float(interval)


def backoff_delay(attempt: int, base: float = 60.0, cap: float = 1800.0,
                  jitter: float | None = None) -> float:
    """Exponential backoff with jitter for consecutive errors."""
    delay = min(cap, base * (2 ** max(0, attempt)))
    spread = random.uniform(0, delay * 0.25) if jitter is None else jitter
    return delay + spread


def polite_fetch(url: str, timeout: float = 30.0) -> str:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read().decode("utf-8", errors="replace")


_NEGATIVE = ("no slot", "not available", "no appointment", "fully booked",
             "no available", "unavailable")
_POSITIVE = ("slot available", "appointment available", "book now",
             "available slot", "select date")


def looks_available(page_text: str) -> bool:
    text = page_text.lower()
    if any(phrase in text for phrase in _NEGATIVE):
        return False
    return any(phrase in text for phrase in _POSITIVE)


def webhook_notify(message: str) -> None:
    """POST to IVAC_NOTIFY_WEBHOOK_URL if configured; never hardcoded."""
    url = os.environ.get("IVAC_NOTIFY_WEBHOOK_URL", "").strip()
    if not url:
        return
    payload = json.dumps({"text": message}).encode("utf-8")
    request = urllib.request.Request(
        url, data=payload,
        headers={"Content-Type": "application/json", "User-Agent": USER_AGENT},
    )
    urllib.request.urlopen(request, timeout=15).read()


class SlotChecker:
    """One polite availability check at a time, with alert de-duplication."""

    def __init__(self, fetch: FetchFn = polite_fetch,
                 notify: NotifyFn | None = None,
                 state_path: str | Path | None = None,
                 interval: float = DEFAULT_INTERVAL_SECONDS) -> None:
        self.fetch = fetch
        self.notify = notify or (lambda msg: (print(msg), webhook_notify(msg)))
        self.state_path = Path(state_path) if state_path else None
        self.interval = enforce_interval(interval)
        self._last_alert_hash = self._load_state()

    def _load_state(self) -> str:
        if self.state_path and self.state_path.exists():
            try:
                return json.loads(self.state_path.read_text(encoding="utf-8")).get(
                    "last_alert_hash", "")
            except (ValueError, OSError):
                return ""
        return ""

    def _save_state(self) -> None:
        if self.state_path:
            self.state_path.write_text(
                json.dumps({"last_alert_hash": self._last_alert_hash}),
                encoding="utf-8",
            )

    def check_once(self, url: str = DEFAULT_URL) -> dict:
        page = self.fetch(url)
        available = looks_available(page)
        digest = hashlib.sha256(page.encode("utf-8")).hexdigest()
        alerted = False
        if available and digest != self._last_alert_hash:
            self.notify(
                "IVAC appointment page may have slots available — "
                f"open {url} and book manually. (Unofficial checker; "
                "verify on the official site.)"
            )
            self._last_alert_hash = digest
            self._save_state()
            alerted = True
        return {"url": url, "available": available, "alerted": alerted,
                "interval_seconds": self.interval}
