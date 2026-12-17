# SPDX-License-Identifier: MIT
import json
import unittest
from pathlib import Path

from ivac_auto_appointment.checklist import checklist_to_markdown, generate_checklist
from ivac_auto_appointment.planner import build_fill_plan, plan_to_json, plan_to_markdown
from ivac_auto_appointment.store import load_profile

EXAMPLE = Path(__file__).parent.parent / "examples" / "profile.example.json"


class PlannerTests(unittest.TestCase):
    def setUp(self):
        self.plan = build_fill_plan(load_profile(EXAMPLE))

    def test_section_order(self):
        self.assertEqual(
            [s["section"] for s in self.plan],
            ["registration", "personal", "passport", "contact", "family",
             "visa", "profession", "stay", "references", "appointment"],
        )

    def test_orders_sequential(self):
        self.assertEqual([s["order"] for s in self.plan], list(range(1, 11)))

    def test_fields_have_labels_and_aliases(self):
        personal = self.plan[1]["fields"]
        surname = personal[0]
        self.assertEqual(surname["label"], "Surname")
        self.assertIn("Last Name", surname["aliases"])
        self.assertTrue(surname["present"])

    def test_human_checkpoints_present(self):
        checkpoints = " ".join(s["human_checkpoint"] for s in self.plan)
        self.assertIn("CAPTCHA", checkpoints)
        self.assertIn("payment", checkpoints)

    def test_plan_json_round_trip(self):
        parsed = json.loads(plan_to_json(self.plan))
        self.assertEqual(parsed[0]["section"], "registration")

    def test_plan_markdown_redacts_by_default(self):
        md = plan_to_markdown(self.plan)
        self.assertIn("# IVAC form-fill checklist", md)
        self.assertNotIn("A00000000", md)
        self.assertNotIn("01700000000", md)

    def test_plan_markdown_unredacted_opt_in(self):
        md = plan_to_markdown(self.plan, redact=False)
        self.assertIn("A00000000", md)


class ChecklistTests(unittest.TestCase):
    def test_tourist_checklist(self):
        data = generate_checklist("tourist")
        self.assertTrue(any("Hotel booking" in i for i in data["items"]))
        self.assertTrue(any("passport" in i.lower() for i in data["items"]))

    def test_medical_checklist(self):
        data = generate_checklist("medical")
        self.assertTrue(any("hospital" in i.lower() for i in data["items"]))

    def test_business_checklist(self):
        data = generate_checklist("business")
        self.assertTrue(any("Trade licence" in i for i in data["items"]))

    def test_unknown_type_gets_common_only(self):
        data = generate_checklist("other")
        self.assertEqual(data["visa_type"], "other")
        self.assertTrue(data["items"])

    def test_checklist_markdown_has_checkboxes_and_note(self):
        md = checklist_to_markdown("tourist")
        self.assertIn("- [ ]", md)
        self.assertIn("verify", md.lower())


if __name__ == "__main__":
    unittest.main()
