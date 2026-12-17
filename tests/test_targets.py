# SPDX-License-Identifier: MIT
import io
import json
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from ivac_auto_appointment.autofill import fill_form
from ivac_auto_appointment.cli import main
from ivac_auto_appointment.planner import TARGET_URLS, build_fill_plan
from ivac_auto_appointment.store import load_profile

EXAMPLE = str(Path(__file__).parent.parent / "examples" / "profile.example.json")


class TargetTests(unittest.TestCase):
    def setUp(self):
        self.profile = load_profile(EXAMPLE)

    def test_default_target_is_ivac(self):
        plan = build_fill_plan(self.profile)
        self.assertEqual(plan[0]["section"], "registration")
        self.assertEqual(plan[-1]["section"], "appointment")

    def test_registration_plan_sections(self):
        plan = build_fill_plan(self.profile, target="visa-registration")
        self.assertEqual(
            [s["section"] for s in plan],
            ["registration-start", "personal", "passport", "contact",
             "family", "visa", "previous-visits", "profession", "stay",
             "references", "review-submit"],
        )

    def test_registration_plan_completeness(self):
        plan = build_fill_plan(self.profile, target="visa-registration")
        fields = [f for s in plan for f in s["fields"]]
        self.assertGreaterEqual(len(fields), 45)
        paths = {f["field"] for f in fields}
        for expected in ("applicant.surname", "passport.passport_no",
                         "family.father_name", "visa.visa_type",
                         "previous_visits.visited_india",
                         "profession.occupation", "stay.hotel_name",
                         "references.india_reference.name"):
            self.assertIn(expected, paths)
        present = [f for f in fields if f["present"]]
        self.assertGreater(len(present), 35)

    def test_registration_checkpoints_human(self):
        plan = build_fill_plan(self.profile, target="visa-registration")
        text = " ".join(s["human_checkpoint"] for s in plan)
        self.assertIn("CAPTCHA", text)
        self.assertIn("Application ID", text)

    def test_unknown_target_rejected(self):
        with self.assertRaises(ValueError):
            build_fill_plan(self.profile, target="nope")

    def test_target_urls(self):
        self.assertEqual(TARGET_URLS["ivac-appointment"],
                         "https://appointment.ivacbd.com/")
        self.assertEqual(TARGET_URLS["visa-registration"],
                         "https://indianvisa-bangladesh.nic.in/visa/Registration")

    def test_cli_plan_target(self):
        out = io.StringIO()
        with redirect_stdout(out):
            code = main(["plan", "--profile", EXAMPLE,
                         "--target", "visa-registration", "--format", "json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out.getvalue())[0]["section"],
                         "registration-start")

    def test_cli_fill_dry_run_target(self):
        out = io.StringIO()
        with redirect_stdout(out):
            code = main(["fill", "--profile", EXAMPLE, "--dry-run",
                         "--target", "visa-registration"])
        self.assertEqual(code, 0)
        self.assertIn("Indian visa registration", out.getvalue())

    def test_fill_form_dry_run_target_url(self):
        result = fill_form(self.profile, dry_run=True, target="visa-registration")
        self.assertEqual(result["url"],
                         "https://indianvisa-bangladesh.nic.in/visa/Registration")


if __name__ == "__main__":
    unittest.main()
