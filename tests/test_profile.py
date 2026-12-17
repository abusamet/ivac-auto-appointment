# SPDX-License-Identifier: MIT
import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

from ivac_auto_appointment.profile import Profile
from ivac_auto_appointment.store import load_profile, mask_value, redact_profile, save_profile
from ivac_auto_appointment.validation import validate_profile

EXAMPLE = Path(__file__).parent.parent / "examples" / "profile.example.json"
TODAY = date(2026, 12, 18)


def example_profile() -> Profile:
    return load_profile(EXAMPLE)


class ValidationTests(unittest.TestCase):
    def test_example_profile_complete(self):
        result = validate_profile(example_profile(), today=TODAY)
        self.assertTrue(result["complete"], result)
        self.assertEqual(result["score"], 100)

    def test_blank_profile_missing_many(self):
        result = validate_profile(Profile(), today=TODAY)
        self.assertFalse(result["complete"])
        self.assertGreater(len(result["missing"]), 20)
        self.assertEqual(result["score"], 0)

    def test_missing_has_bangla_and_english(self):
        result = validate_profile(Profile(), today=TODAY)
        first = result["missing"][0]
        self.assertIn("Missing", first["en"])
        self.assertTrue(any("\u0980" <= ch <= "\u09ff" for ch in first["bn"]))

    def test_dob_in_future_invalid(self):
        p = example_profile(); p.applicant.date_of_birth = "2999-01-01"
        result = validate_profile(p, today=TODAY)
        self.assertTrue(any(i["field"] == "applicant.date_of_birth" for i in result["invalid"]))

    def test_dob_bad_format_invalid(self):
        p = example_profile(); p.applicant.date_of_birth = "15/01/1990"
        result = validate_profile(p, today=TODAY)
        self.assertTrue(any(i["field"] == "applicant.date_of_birth" for i in result["invalid"]))

    def test_passport_expiry_before_journey_invalid(self):
        p = example_profile(); p.passport.expiry_date = "2027-01-01"
        result = validate_profile(p, today=TODAY)
        self.assertTrue(any(i["field"] == "passport.expiry_date" for i in result["invalid"]))

    def test_journey_in_past_warning(self):
        p = example_profile(); p.visa.expected_journey_date = "2020-01-01"
        result = validate_profile(p, today=TODAY)
        self.assertTrue(result["warnings"])

    def test_invalid_mobile(self):
        p = example_profile(); p.contact.mobile = "012345"
        result = validate_profile(p, today=TODAY)
        self.assertTrue(any(i["field"] == "contact.mobile" for i in result["invalid"]))

    def test_valid_mobile_plus880(self):
        p = example_profile(); p.contact.mobile = "+8801700000000"
        result = validate_profile(p, today=TODAY)
        self.assertFalse(any(i["field"] == "contact.mobile" for i in result["invalid"]))

    def test_invalid_email(self):
        p = example_profile(); p.contact.email = "not-an-email"
        result = validate_profile(p, today=TODAY)
        self.assertTrue(any(i["field"] == "contact.email" for i in result["invalid"]))

    def test_invalid_passport_number(self):
        p = example_profile(); p.passport.passport_no = "A1"
        result = validate_profile(p, today=TODAY)
        self.assertTrue(any(i["field"] == "passport.passport_no" for i in result["invalid"]))

    def test_invalid_application_id(self):
        p = example_profile(); p.appointment.application_id = "XYZ123"
        result = validate_profile(p, today=TODAY)
        self.assertTrue(any(i["field"] == "appointment.application_id" for i in result["invalid"]))

    def test_married_requires_spouse(self):
        p = example_profile(); p.applicant.marital_status = "Married"
        result = validate_profile(p, today=TODAY)
        self.assertTrue(any(m["field"] == "family.spouse_name" for m in result["missing"]))

    def test_visited_india_requires_previous_visa(self):
        p = example_profile(); p.previous_visits.visited_india = True
        result = validate_profile(p, today=TODAY)
        self.assertTrue(any("previous_visa" in m["field"] for m in result["missing"]))

    def test_negative_period_invalid(self):
        p = example_profile(); p.visa.period_months = -3
        result = validate_profile(p, today=TODAY)
        self.assertTrue(any(i["field"] == "visa.period_months" for i in result["invalid"]))


class StoreTests(unittest.TestCase):
    def test_profile_round_trip(self):
        p = example_profile()
        with tempfile.TemporaryDirectory() as tmp:
            path = save_profile(p, Path(tmp) / "profile.json")
            loaded = load_profile(path)
        self.assertEqual(loaded.to_dict(), p.to_dict())

    def test_from_dict_ignores_unknown_keys(self):
        data = json.loads(EXAMPLE.read_text(encoding="utf-8"))
        data["applicant"]["unknown_field"] = "x"
        self.assertEqual(Profile.from_dict(data).applicant.surname, "Applicant")

    def test_mask_value_keeps_last_two(self):
        self.assertEqual(mask_value("A00000000"), "***00")
        self.assertEqual(mask_value(""), "")

    def test_mask_email(self):
        self.assertEqual(mask_value("applicant@example.com"), "a***@example.com")

    def test_redaction_masks_sensitive(self):
        redacted = redact_profile(example_profile().to_dict())
        self.assertEqual(redacted["passport"]["passport_no"], "***00")
        self.assertTrue(redacted["contact"]["mobile"].startswith("***"))
        self.assertEqual(redacted["applicant"]["surname"], "Applicant")
        self.assertNotIn("A00000000", json.dumps(redacted))


if __name__ == "__main__":
    unittest.main()
