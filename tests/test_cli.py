# SPDX-License-Identifier: MIT
import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from ivac_auto_appointment.autofill import fill_form
from ivac_auto_appointment.cli import main
from ivac_auto_appointment.store import load_profile

EXAMPLE = str(Path(__file__).parent.parent / "examples" / "profile.example.json")


def run_cli(argv):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = main(argv)
    return code, out.getvalue(), err.getvalue()


class CliTests(unittest.TestCase):
    def test_init_profile(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = str(Path(tmp) / "profile.json")
            code, out, _ = run_cli(["init-profile", "--out", target])
            self.assertEqual(code, 0)
            self.assertTrue(Path(target).exists())
            code2, _, err2 = run_cli(["init-profile", "--out", target])
            self.assertEqual(code2, 2)
            self.assertIn("already exists", err2)

    def test_validate_example(self):
        code, out, _ = run_cli(["validate", "--profile", EXAMPLE])
        self.assertIn('"score"', out)
        self.assertIn(code, (0, 1))  # journey-date warning depends on run date

    def test_validate_missing_file(self):
        with self.assertRaises(SystemExit):
            run_cli(["validate", "--profile", "/nonexistent/profile.json"])

    def test_plan_markdown(self):
        code, out, _ = run_cli(["plan", "--profile", EXAMPLE])
        self.assertEqual(code, 0)
        self.assertIn("form-fill checklist", out)
        self.assertNotIn("A00000000", out)

    def test_plan_json(self):
        code, out, _ = run_cli(["plan", "--profile", EXAMPLE, "--format", "json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)[0]["section"], "registration")

    def test_checklist(self):
        code, out, _ = run_cli(["checklist", "--visa-type", "medical"])
        self.assertEqual(code, 0)
        self.assertIn("medical", out)

    def test_redact(self):
        code, out, _ = run_cli(["redact", "--profile", EXAMPLE])
        self.assertEqual(code, 0)
        self.assertNotIn("A00000000", out)
        self.assertIn("***00", out)

    def test_fill_dry_run(self):
        code, out, _ = run_cli(["fill", "--profile", EXAMPLE, "--dry-run"])
        self.assertEqual(code, 0)
        self.assertIn("checklist", out)

    def test_watch_interval_floor(self):
        code, _, err = run_cli(["watch", "--interval", "10", "--once"])
        self.assertEqual(code, 2)
        self.assertIn("minimum", err)

    def test_fill_form_dry_run_api(self):
        result = fill_form(load_profile(EXAMPLE), dry_run=True)
        self.assertTrue(result["dry_run"])
        self.assertIn("CAPTCHA", result["plan_markdown"])


if __name__ == "__main__":
    unittest.main()
