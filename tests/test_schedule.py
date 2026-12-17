# SPDX-License-Identifier: MIT
import io
import json
import unittest
from contextlib import redirect_stdout
from datetime import date, datetime, time
from pathlib import Path

from ivac_auto_appointment.cli import main
from ivac_auto_appointment.prep import build_session_prep, session_prep_markdown
from ivac_auto_appointment.schedule import (
    CENTRES, BookingHours, is_booking_window_open, next_slot_release,
    webfile_age,
)
from ivac_auto_appointment.store import load_profile
from ivac_auto_appointment.validation import validate_profile

EXAMPLE = str(Path(__file__).parent.parent / "examples" / "profile.example.json")
# 18 Dec 2026 is a Friday; 19 Sat, 20 Sun, 24 Thu.
FRI = date(2026, 12, 18)


class ScheduleTests(unittest.TestCase):
    def test_next_release_from_friday(self):
        self.assertEqual(next_slot_release(FRI), date(2026, 12, 24))

    def test_next_release_on_thursday_is_today(self):
        self.assertEqual(next_slot_release(date(2026, 12, 24)), date(2026, 12, 24))

    def test_sunday_afternoon_open(self):
        result = is_booking_window_open(datetime(2026, 12, 20, 13, 0))
        self.assertTrue(result["open"])
        self.assertEqual(result["window"], "12:00-17:00")

    def test_sunday_morning_closed(self):
        self.assertFalse(is_booking_window_open(
            datetime(2026, 12, 20, 10, 0))["open"])

    def test_saturday_window(self):
        self.assertTrue(is_booking_window_open(
            datetime(2026, 12, 19, 11, 0))["open"])
        self.assertFalse(is_booking_window_open(
            datetime(2026, 12, 19, 13, 0))["open"])

    def test_friday_closed_by_default(self):
        result = is_booking_window_open(datetime(2026, 12, 18, 13, 0))
        self.assertFalse(result["open"])
        self.assertEqual(result["window"], "closed")

    def test_configurable_hours(self):
        hours = BookingHours(sun_thu=(time(12, 30), time(17, 0)))
        self.assertFalse(is_booking_window_open(
            datetime(2026, 12, 20, 12, 15), hours=hours)["open"])
        self.assertTrue(is_booking_window_open(
            datetime(2026, 12, 20, 12, 45), hours=hours)["open"])

    def test_centres_listed(self):
        names = " ".join(c["name"] for c in CENTRES)
        for city in ("Dhaka", "Chattogram", "Rajshahi", "Sylhet", "Khulna"):
            self.assertIn(city, names)


class WebfileAgeTests(unittest.TestCase):
    def test_fresh_webfile_ok(self):
        self.assertEqual(webfile_age("2026-12-10", today=FRI)["status"], "ok")

    def test_warning_at_25_days(self):
        result = webfile_age("2026-11-20", today=FRI)
        self.assertEqual(result["status"], "warning")
        self.assertEqual(result["age_days"], 28)

    def test_error_over_30_days(self):
        self.assertEqual(webfile_age("2026-11-01", today=FRI)["status"], "error")

    def test_unknown_without_date(self):
        self.assertEqual(webfile_age("", today=FRI)["status"], "unknown")

    def test_validation_flags_old_webfile(self):
        profile = load_profile(EXAMPLE)
        profile.appointment.registration_date = "2026-11-01"
        result = validate_profile(profile, today=FRI)
        self.assertTrue(any(
            i["field"] == "appointment.registration_date"
            for i in result["invalid"]))


class PrepTests(unittest.TestCase):
    def test_session_prep_contents(self):
        prep = build_session_prep(load_profile(EXAMPLE), today=FRI)
        self.assertEqual(prep["session_limit_minutes"], 15)
        self.assertEqual(prep["fee_bdt"], 1500)
        self.assertIn("bKash", prep["payment_methods"])

    def test_prep_markdown(self):
        md = session_prep_markdown(load_profile(EXAMPLE), today=FRI)
        self.assertIn("15-minute", md)
        self.assertIn("Minute-by-minute", md)
        self.assertIn("cannot be cancelled", md)
        self.assertNotIn("BGD0000000000", md)

    def test_cli_schedule_and_prep(self):
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(main(
                ["schedule", "--at", "2026-12-20T13:00:00+06:00"]), 0)
        self.assertTrue(json.loads(out.getvalue())["open"])
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(main(["prep", "--profile", EXAMPLE]), 0)
        self.assertIn("prep", out.getvalue().lower())


if __name__ == "__main__":
    unittest.main()
