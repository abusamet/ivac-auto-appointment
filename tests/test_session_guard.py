# SPDX-License-Identifier: MIT
"""Tests for Session Guard: extension static checks + session-guide CLI."""

import io
import json
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from ivac_auto_appointment.cli import main
from ivac_auto_appointment.session_guide import session_guide_text

ROOT = Path(__file__).resolve().parents[1]
EXT = ROOT / "extension"
JS_FILES = ["content.js", "session-guard.js", "background.js", "popup.js"]


class ExtensionSessionGuardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.guard = (EXT / "session-guard.js").read_text()
        cls.background = (EXT / "background.js").read_text()
        cls.popup_js = (EXT / "popup.js").read_text()
        cls.popup_html = (EXT / "popup.html").read_text()
        cls.manifest = json.loads((EXT / "manifest.json").read_text())

    def test_files_exist_and_wired_in_manifest(self):
        for name in JS_FILES:
            self.assertTrue((EXT / name).exists(), name)
        scripts = self.manifest["content_scripts"][0]["js"]
        self.assertIn("session-guard.js", scripts)
        self.assertEqual(
            self.manifest["background"]["service_worker"], "background.js")

    def test_manifest_permissions_minimal_and_justified(self):
        self.assertEqual(sorted(self.manifest["permissions"]),
                         ["activeTab", "alarms", "storage", "tabs"])
        readme = (EXT / "README.md").read_text()
        for permission in self.manifest["permissions"]:
            self.assertIn(f"`{permission}`", readme)

    def test_beforeunload_warning_present_and_toggleable(self):
        self.assertIn("beforeunload", self.guard)
        self.assertIn("warnUnload", self.guard)
        self.assertIn("guard-warn", self.popup_html)

    def test_sensitive_fields_excluded_from_autosave(self):
        for token in ['"password"', '"file"', "one-time-code", "cc-",
                      "captcha", "otp", "cvv", "bkash", "nagad",
                      "GUARD_SENSITIVE_HINT", "GUARD_EXCLUDED_TYPES"]:
            self.assertIn(token, self.guard)
        self.assertIn("guardIsSensitive", self.guard)

    def test_autosave_restore_storage_keys(self):
        for key in ["ivacGuardDraft", "ivacGuardSettings",
                    "ivacGuardTabHeartbeats", "ivacGuardTimers"]:
            self.assertIn(key, self.guard + self.background + self.popup_js)
        self.assertIn("ivac-guard-restore", self.guard)
        self.assertIn("Restore saved entries", self.popup_html)

    def test_single_tab_and_connection_guards(self):
        self.assertIn("another tab", self.guard)
        self.assertIn("invalidate your booking token", self.guard)
        self.assertIn('"offline"', self.guard)
        self.assertIn('"online"', self.guard)
        self.assertIn("Do NOT refresh", self.guard)

    def test_timers_alert_at_5_2_1_and_badge(self):
        self.assertIn("[5, 2, 1]", self.background)
        self.assertIn("chrome.alarms", self.background)
        self.assertIn("setBadgeText", self.background)
        self.assertIn("ivac-timer-start", self.background)
        self.assertIn("timer-preset", self.popup_html)

    def test_tab_discard_protection_toggleable(self):
        self.assertIn("autoDiscardable", self.background)
        self.assertIn("ivac-tab-protect", self.background)
        self.assertIn("guard-protect-tab", self.popup_html)

    def test_zero_network_and_no_submit_in_all_extension_js(self):
        for name in JS_FILES:
            code = (EXT / name).read_text()
            for banned in [".submit(", "requestSubmit", "fetch(",
                           "XMLHttpRequest", "WebSocket", "sendBeacon",
                           ".click("]:
                self.assertNotIn(banned, code, f"{name}: {banned}")

    def test_no_token_handling_or_simulated_activity(self):
        combined = self.guard + self.background
        for banned in ["document.cookie", "localStorage.getItem(\"token",
                       "dispatchEvent(new KeyboardEvent",
                       "dispatchEvent(new MouseEvent"]:
            self.assertNotIn(banned, combined)

    def test_popup_session_guard_ui_navy_gold(self):
        self.assertIn("Session Guard", self.popup_html)
        self.assertIn("#0A1F44", self.popup_html)
        self.assertIn("#C9A227", self.popup_html)
        for element_id in ["guard-warn", "guard-autosave",
                           "guard-single-tab", "guard-protect-tab",
                           "restore", "timer-start", "timer-clear"]:
            self.assertIn(element_id, self.popup_html)
            self.assertIn(element_id, self.popup_js)


class SessionGuideTests(unittest.TestCase):
    def test_english_key_warnings(self):
        text = session_guide_text("en")
        for phrase in ["ONE tab only", "Do NOT refresh",
                       "duplicate sessions can invalidate the token",
                       "check", "payment-status", "5 / 2 / 1",
                       "never copies or reuses tokens"]:
            self.assertIn(phrase, text)

    def test_bangla_key_warnings(self):
        text = session_guide_text("bn")
        for phrase in ["একটাই ট্যাব", "রিফ্রেশ করবেন না",
                       "টোকেন হারায়", "পেমেন্ট-স্ট্যাটাস",
                       "৫ / ২ / ১"]:
            self.assertIn(phrase, text)

    def test_both_is_default_and_bad_lang_rejected(self):
        both = session_guide_text()
        self.assertIn("Session Guard", both)
        self.assertIn("সেশন গার্ড", both)
        with self.assertRaises(ValueError):
            session_guide_text("fr")

    def test_cli_session_guide(self):
        out = io.StringIO()
        with redirect_stdout(out):
            code = main(["session-guide", "--lang", "bn"])
        self.assertEqual(code, 0)
        self.assertIn("রিফ্রেশ করবেন না", out.getvalue())

    def test_docs_exist(self):
        doc = (ROOT / "docs" / "session-guard.md").read_text()
        for phrase in ["Why tokens get lost", "Duplicate tab",
                       "zero\nnetwork calls", "Permissions, justified"]:
            self.assertIn(phrase, doc)


if __name__ == "__main__":
    unittest.main()
