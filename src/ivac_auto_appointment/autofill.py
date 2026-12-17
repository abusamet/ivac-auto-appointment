# SPDX-License-Identifier: MIT
"""Optional Playwright browser autofill — human-in-the-loop by design.

Rules enforced here:
- Headed browser by default so the applicant sees everything.
- Pauses for the human at CAPTCHA, OTP, payment and final submit.
- Never solves/bypasses CAPTCHA, never bypasses queues, one applicant.
- Final submit only with --confirm-submit AND the human typing SUBMIT.
- Field matching is label/name/id heuristics; site markup changes, so
  no selector is guaranteed. Always review every field before submitting.
"""

from __future__ import annotations

from typing import Any, Callable

from .planner import TARGET_URLS, build_fill_plan, plan_to_markdown
from .profile import Profile

DEFAULT_URL = TARGET_URLS["ivac-appointment"]
INSTALL_HINT = (
    "Playwright is not installed. Install the optional extra:\n"
    "  pip install 'ivac-auto-appointment[browser]'\n"
    "  playwright install chromium"
)


def fill_form(profile: Profile, url: str | None = None, dry_run: bool = False,
              confirm_submit: bool = False, target: str = "ivac-appointment",
              input_fn: Callable[[str], str] = input) -> dict[str, Any]:
    plan = build_fill_plan(profile, target=target)
    url = url or TARGET_URLS[target]
    if dry_run:
        title = ("Indian visa registration form-fill checklist"
                 if target == "visa-registration"
                 else "IVAC form-fill checklist")
        return {"dry_run": True, "target": target, "url": url,
                "plan_markdown": plan_to_markdown(plan, title=title)}

    try:
        from playwright.sync_api import sync_playwright
    except ImportError as exc:
        raise RuntimeError(INSTALL_HINT) from exc

    filled, skipped = [], []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=False)  # headed: human watches
        page = browser.new_page()
        page.goto(url)
        input_fn("Browser open. Log in / solve any CAPTCHA yourself, "
                 "then press Enter to start filling… ")
        for step in plan:
            for f in step["fields"]:
                if not f["present"]:
                    skipped.append(f["field"])
                    continue
                if _fill_field(page, f):
                    filled.append(f["field"])
                else:
                    skipped.append(f["field"])
            if step["human_checkpoint"]:
                input_fn(f"Checkpoint — {step['human_checkpoint']} "
                         "Press Enter when done… ")
        print("Review every field on screen. Screenshots may contain "
              "personal data — redact before sharing.")
        if confirm_submit:
            typed = input_fn("Type SUBMIT to click the final submit button, "
                             "anything else to stop: ")
            if typed.strip() == "SUBMIT":
                _click_submit(page)
                return {"submitted": True, "filled": filled, "skipped": skipped}
        input_fn("Autofill done. Complete payment/submit yourself, "
                 "then press Enter to close… ")
        browser.close()
    return {"submitted": False, "filled": filled, "skipped": skipped}


def _fill_field(page: Any, field: dict[str, Any]) -> bool:
    labels = [field["label"], *field["aliases"]]
    for label in labels:
        try:
            locator = page.get_by_label(label, exact=False)
            if locator.count() > 0:
                locator.first.fill(field["value"])
                return True
        except Exception:
            continue
    key = field["field"].split(".")[-1]
    for selector in (f"input[name*='{key}' i]", f"input[id*='{key}' i]",
                     f"textarea[name*='{key}' i]", f"select[name*='{key}' i]"):
        try:
            locator = page.locator(selector)
            if locator.count() > 0:
                locator.first.fill(field["value"])
                return True
        except Exception:
            continue
    return False


def _click_submit(page: Any) -> None:
    for name in ("Submit", "Book Appointment", "Confirm", "Save & Continue"):
        try:
            button = page.get_by_role("button", name=name, exact=False)
            if button.count() > 0:
                button.first.click()
                return
        except Exception:
            continue
