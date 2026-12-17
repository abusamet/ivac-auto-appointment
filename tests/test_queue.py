# SPDX-License-Identifier: MIT
import io
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import date
from pathlib import Path

from ivac_auto_appointment.cli import main
from ivac_auto_appointment.dashboard import render_dashboard
from ivac_auto_appointment.queue import FamilyQueue, QueueEntry
from ivac_auto_appointment.runbook import generate_runbook

TODAY = date(2026, 12, 18)


def entry(name, role="secondary", **kw):
    return QueueEntry(name=name, role=role, **kw)


class QueueTests(unittest.TestCase):
    def test_max_four_applicants(self):
        q = FamilyQueue()
        q.add(entry("Primary Person", "primary"))
        for i in range(3):
            q.add(entry(f"Family Member {i}"))
        with self.assertRaises(ValueError):
            q.add(entry("Fifth Person"))

    def test_only_one_primary(self):
        q = FamilyQueue()
        q.add(entry("Primary Person", "primary"))
        with self.assertRaises(ValueError):
            q.add(entry("Second Primary", "primary"))

    def test_duplicate_name_rejected(self):
        q = FamilyQueue()
        q.add(entry("Example Person", "primary"))
        with self.assertRaises(ValueError):
            q.add(entry("example person"))

    def test_status_forward_transition(self):
        q = FamilyQueue()
        q.add(entry("Example Person", "primary"))
        q.update_status("Example Person", "registered")
        q.update_status("Example Person", "paid")
        self.assertEqual(q.get("Example Person").status, "paid")

    def test_status_backwards_rejected(self):
        q = FamilyQueue()
        q.add(entry("Example Person", "primary", status="booked"))
        with self.assertRaises(ValueError):
            q.update_status("Example Person", "registered")

    def test_unknown_status_rejected(self):
        q = FamilyQueue()
        q.add(entry("Example Person", "primary"))
        with self.assertRaises(ValueError):
            q.update_status("Example Person", "sniped")

    def test_invoice_defaults(self):
        e = entry("Example Person", "primary")
        self.assertEqual(e.invoice.amount_bdt, 1500)
        self.assertEqual(e.invoice.transaction_ref, "")

    def test_queue_round_trip(self):
        q = FamilyQueue()
        q.add(entry("Example Person", "primary",
                    registration_date="2026-12-10"))
        with tempfile.TemporaryDirectory() as tmp:
            path = q.save(Path(tmp) / "queue.json")
            loaded = FamilyQueue.load(path)
        self.assertEqual(loaded.entries[0].name, "Example Person")
        self.assertEqual(loaded.entries[0].webfile(today=TODAY)["status"], "ok")

    def test_summary_counts(self):
        q = FamilyQueue()
        q.add(entry("Example Person", "primary"))
        summary = q.summary(today=TODAY)
        self.assertEqual(summary["total"], 1)
        self.assertEqual(summary["by_status"]["profile-ready"], 1)


class RunbookDashboardTests(unittest.TestCase):
    def setUp(self):
        self.q = FamilyQueue()
        self.q.add(entry("Example Person", "primary",
                         application_id="BGD0000000000",
                         registration_date="2026-12-10",
                         passport_no="A00000000", mobile="01700000000"))

    def test_runbook_content(self):
        md = generate_runbook(self.q, today=TODAY)
        self.assertIn("15-minute", md)
        self.assertIn("Before the window opens", md)
        self.assertIn("not authorized", md)
        self.assertNotIn("BGD0000000000", md)

    def test_dashboard_redaction(self):
        html = render_dashboard(self.q, today=TODAY)
        self.assertNotIn("A00000000", html)
        self.assertNotIn("01700000000", html)
        self.assertNotIn("BGD0000000000", html)
        self.assertIn("***00", html)
        self.assertIn("not an agent booking bot", html)

    def test_dashboard_escapes_html(self):
        q = FamilyQueue()
        q.add(entry("<script>alert(1)</script>", "primary"))
        self.assertNotIn("<script>alert", render_dashboard(q))

    def test_cli_queue_flow(self):
        with tempfile.TemporaryDirectory() as tmp:
            queue_path = str(Path(tmp) / "queue.json")
            out = io.StringIO()
            with redirect_stdout(out):
                self.assertEqual(main([
                    "queue", "add", "--queue", queue_path,
                    "--name", "Example Person", "--role", "primary"]), 0)
                self.assertEqual(main([
                    "queue", "update", "--queue", queue_path,
                    "--name", "Example Person", "--status", "paid",
                    "--method", "bKash", "--txn", "EXAMPLETXN",
                    "--invoice", "invoice.pdf"]), 0)
                self.assertEqual(main([
                    "queue", "status", "--queue", queue_path]), 0)
            self.assertIn("paid", out.getvalue())
            err = io.StringIO()
            with redirect_stderr(err):
                self.assertEqual(main([
                    "queue", "add", "--queue", queue_path,
                    "--name", "Second Primary", "--role", "primary"]), 2)


if __name__ == "__main__":
    unittest.main()
