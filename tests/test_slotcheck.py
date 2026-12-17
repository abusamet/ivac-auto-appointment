# SPDX-License-Identifier: MIT
import tempfile
import unittest
from pathlib import Path

from ivac_auto_appointment.slotcheck import (
    SlotChecker, backoff_delay, enforce_interval, looks_available,
)


class IntervalTests(unittest.TestCase):
    def test_interval_below_floor_refused(self):
        with self.assertRaises(ValueError):
            enforce_interval(30)

    def test_interval_at_floor_ok(self):
        self.assertEqual(enforce_interval(60), 60.0)

    def test_checker_refuses_fast_interval(self):
        with self.assertRaises(ValueError):
            SlotChecker(fetch=lambda url: "", interval=10)

    def test_backoff_grows_and_caps(self):
        self.assertLess(backoff_delay(0, jitter=0), backoff_delay(2, jitter=0))
        self.assertEqual(backoff_delay(20, jitter=0), 1800.0)


class AvailabilityTests(unittest.TestCase):
    def test_positive_text(self):
        self.assertTrue(looks_available("Slot available — book now"))

    def test_negative_text_wins(self):
        self.assertFalse(looks_available("No slot available right now"))

    def test_neutral_text(self):
        self.assertFalse(looks_available("Welcome to IVAC"))


class CheckerTests(unittest.TestCase):
    def test_alert_once_then_dedupe(self):
        alerts = []
        checker = SlotChecker(
            fetch=lambda url: "Appointment available, select date",
            notify=alerts.append, interval=300)
        first = checker.check_once("https://example.invalid/")
        second = checker.check_once("https://example.invalid/")
        self.assertTrue(first["alerted"])
        self.assertFalse(second["alerted"])
        self.assertEqual(len(alerts), 1)

    def test_no_alert_when_unavailable(self):
        alerts = []
        checker = SlotChecker(fetch=lambda url: "No appointment available",
                              notify=alerts.append, interval=300)
        result = checker.check_once("https://example.invalid/")
        self.assertFalse(result["available"])
        self.assertEqual(alerts, [])

    def test_state_file_persists_dedupe(self):
        with tempfile.TemporaryDirectory() as tmp:
            state = Path(tmp) / "state.json"
            alerts = []
            fetch = lambda url: "Slot available"  # noqa: E731
            SlotChecker(fetch=fetch, notify=alerts.append,
                        state_path=state, interval=300).check_once("https://x.invalid/")
            SlotChecker(fetch=fetch, notify=alerts.append,
                        state_path=state, interval=300).check_once("https://x.invalid/")
            self.assertEqual(len(alerts), 1)


if __name__ == "__main__":
    unittest.main()
