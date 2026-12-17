# SPDX-License-Identifier: MIT
"""Tests for photo/webfile/notify/calendar/vault/backup/extension.

All fixtures are synthetic and fictional, built in-test.
"""

from __future__ import annotations

import hashlib
import io
import json
import struct
import tempfile
import unittest
import zlib
from contextlib import redirect_stdout
from datetime import date, datetime
from pathlib import Path

from ivac_auto_appointment.backup import (
    export_backup, read_backup, restore_backup, safe_profile_filename,
    write_backup,
)
from ivac_auto_appointment.cli import main
from ivac_auto_appointment.dashboard import render_dashboard
from ivac_auto_appointment.ics_export import build_calendar
from ivac_auto_appointment.notify import (
    build_reminder, configured_channels, dispatch_reminder, send_email,
)
from ivac_auto_appointment.photo import jpeg_dimensions, validate_photo_bytes
from ivac_auto_appointment.prep import session_prep_markdown
from ivac_auto_appointment.profile import Profile
from ivac_auto_appointment.queue import FamilyQueue, QueueEntry
from ivac_auto_appointment.runbook import generate_runbook
from ivac_auto_appointment.schedule import DHAKA, next_booking_window
from ivac_auto_appointment.store import load_profile
from ivac_auto_appointment.validation import validate_profile
from ivac_auto_appointment.vault import add_document, check_queue, sha256_file
from ivac_auto_appointment.photo_resize import choose_quality, crop_box, resize_photo
from ivac_auto_appointment.undertaking import (
    generate_undertaking, render_undertaking_html, render_undertaking_pdf,
    undertaking_content,
)
from ivac_auto_appointment.webfile import extract_pdf_text, webfile_info

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = str(ROOT / "examples" / "profile.example.json")
FRI = date(2026, 12, 18)  # Friday: booking closed


def make_jpeg(width: int, height: int, total_bytes: int = 20000) -> bytes:
    """Minimal synthetic JPEG: SOI, APP0 padding, SOF0, EOI."""
    sof_payload = struct.pack(">BHHB", 8, height, width, 3) + bytes(9)
    sof = b"\xff\xc0" + struct.pack(">H", len(sof_payload) + 2) + sof_payload
    fixed = 2 + len(sof) + 2
    pad_len = max(0, total_bytes - fixed)
    app0 = b""
    while pad_len > 0:
        chunk = min(pad_len, 60000)
        payload = b"X" * max(0, chunk - 4)
        app0 += b"\xff\xe0" + struct.pack(">H", len(payload) + 2) + payload
        pad_len -= 4 + len(payload)
    return b"\xff\xd8" + app0 + sof + b"\xff\xd9"


def make_pdf(text: str, compress: bool = True) -> bytes:
    stream = f"BT /F1 12 Tf ({text}) Tj ET".encode()
    blob = zlib.compress(stream) if compress else stream
    filt = " /Filter /FlateDecode" if compress else ""
    return (b"%PDF-1.4\n1 0 obj<</Length " + str(len(blob)).encode()
            + filt.encode() + b">>stream\n" + blob
            + b"\nendstream endobj\n%%EOF")


WEBFILE_TEXT = ("HIGH COMMISSION OF INDIA DHAKA(BANGLADESH) "
                "Application Id : BGD0000000000 "
                "Web Registration Date : 10-DEC-2026 "
                "Type Of Visa Required TOURIST VISA "
                "Indian Mission BANGLADESH-DHAKA")


class PhotoTests(unittest.TestCase):
    def test_dimensions_parsed(self):
        self.assertEqual(jpeg_dimensions(make_jpeg(600, 600)), (600, 600))

    def test_valid_photo_passes_all_rules(self):
        result = validate_photo_bytes(make_jpeg(600, 600, 50000))
        self.assertTrue(result["ok"], result)
        self.assertTrue(all(r["ok"] for r in result["rules"]))

    def test_non_jpeg_fails(self):
        result = validate_photo_bytes(b"\x89PNG" + bytes(20000))
        self.assertFalse(result["ok"])
        self.assertFalse(result["rules"][0]["ok"])

    def test_too_small_file_fails_size_rule(self):
        result = validate_photo_bytes(make_jpeg(600, 600, 2000))
        rule = {r["rule"]: r for r in result["rules"]}
        self.assertFalse(rule["file_size_10_300kb"]["ok"])

    def test_oversize_file_fails_size_rule(self):
        result = validate_photo_bytes(make_jpeg(600, 600, 400000))
        rule = {r["rule"]: r for r in result["rules"]}
        self.assertFalse(rule["file_size_10_300kb"]["ok"])

    def test_non_square_fails(self):
        result = validate_photo_bytes(make_jpeg(600, 400, 50000))
        rule = {r["rule"]: r for r in result["rules"]}
        self.assertFalse(rule["square"]["ok"])

    def test_too_small_dimensions_fail(self):
        result = validate_photo_bytes(make_jpeg(200, 200, 50000))
        rule = {r["rule"]: r for r in result["rules"]}
        self.assertFalse(rule["dimensions_350_1000px"]["ok"])

    def test_cli_photo_check(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "photo.jpg"
            path.write_bytes(make_jpeg(500, 500, 30000))
            out = io.StringIO()
            with redirect_stdout(out):
                code = main(["photo-check", str(path)])
            self.assertEqual(code, 0)
            self.assertTrue(json.loads(out.getvalue())["ok"])


class WebfileTests(unittest.TestCase):
    def _info(self, compress=True):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "webfile.pdf"
            path.write_bytes(make_pdf(WEBFILE_TEXT, compress=compress))
            return webfile_info(path, today=FRI)

    def test_extract_flate_stream(self):
        text = extract_pdf_text(make_pdf(WEBFILE_TEXT))
        self.assertIn("BGD0000000000", text)

    def test_extract_uncompressed_stream(self):
        text = extract_pdf_text(make_pdf(WEBFILE_TEXT, compress=False))
        self.assertIn("TOURIST VISA", text)

    def test_parse_fields_and_deadline(self):
        info = self._info()
        self.assertEqual(info["application_id"], "BGD0000000000")
        self.assertEqual(info["mission"], "BANGLADESH-DHAKA")
        self.assertEqual(info["visa_type"], "Tourist Visa")
        self.assertEqual(info["registration_date"], "2026-12-10")
        self.assertEqual(info["deadline_30_days"], "2027-01-09")
        self.assertEqual(info["webfile"]["age_days"], 8)
        self.assertEqual(info["webfile"]["status"], "ok")

    def test_expired_webfile_errors(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "old.pdf"
            path.write_bytes(make_pdf(
                "Application Id : BGD0000000000 "
                "Web Registration Date : 01-NOV-2026 TOURIST VISA"))
            info = webfile_info(path, today=FRI)
            self.assertEqual(info["webfile"]["status"], "error")

    def test_non_pdf_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "x.pdf"
            path.write_bytes(b"not a pdf")
            with self.assertRaises(ValueError):
                webfile_info(path)

    def test_cli_webfile_info(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "webfile.pdf"
            path.write_bytes(make_pdf(WEBFILE_TEXT))
            out = io.StringIO()
            with redirect_stdout(out):
                code = main(["webfile-info", str(path)])
            self.assertIn(code, (0, 1))  # age depends on run date
            self.assertEqual(json.loads(out.getvalue())["application_id"],
                             "BGD0000000000")


class PreferenceTests(unittest.TestCase):
    def test_example_profile_preferences(self):
        profile = load_profile(EXAMPLE)
        self.assertEqual(profile.appointment.centre_preferences[0],
                         "Dhaka (Jamuna Future Park)")
        self.assertEqual(profile.appointment.earliest_date, "2027-01-05")

    def test_prep_uses_preferences(self):
        md = session_prep_markdown(load_profile(EXAMPLE), today=FRI)
        self.assertIn("Ranked centre preferences", md)
        self.assertIn("Khulna", md)
        self.assertIn("2027-01-05", md)

    def test_runbook_uses_queue_preferences(self):
        queue = FamilyQueue()
        queue.add(QueueEntry(
            name="Example Person", role="primary",
            centre_preferences=["Khulna", "Dhaka (Dhanmondi)"],
            earliest_date="2027-01-05", latest_date="2027-01-20"))
        md = generate_runbook(queue, today=FRI)
        self.assertIn("Khulna, Dhaka (Dhanmondi)", md)
        self.assertIn("2027-01-20", md)

    def test_validation_rejects_inverted_date_range(self):
        profile = load_profile(EXAMPLE)
        profile.appointment.earliest_date = "2027-02-01"
        profile.appointment.latest_date = "2027-01-01"
        result = validate_profile(profile, today=FRI)
        self.assertTrue(any(i["field"] == "appointment.earliest_date"
                            for i in result["invalid"]))

    def test_queue_roundtrip_with_preferences_and_docs(self):
        queue = FamilyQueue()
        queue.add(QueueEntry(name="Example Person", role="primary",
                             centre_preferences=["Sylhet"],
                             earliest_date="2027-01-05"))
        restored = FamilyQueue.from_dict(queue.to_dict())
        self.assertEqual(restored.entries[0].centre_preferences, ["Sylhet"])


class NotifyCalendarTests(unittest.TestCase):
    def test_next_window_skips_friday(self):
        moment = datetime(2026, 12, 18, 9, 0, tzinfo=DHAKA)  # Friday
        window = next_booking_window(moment)
        self.assertFalse(window["open_now"])
        self.assertTrue(window["opens_at"].startswith("2026-12-19T10:00"))

    def test_next_window_open_now(self):
        moment = datetime(2026, 12, 19, 11, 0, tzinfo=DHAKA)  # Saturday
        window = next_booking_window(moment)
        self.assertTrue(window["open_now"])
        self.assertEqual(window["seconds_until_open"], 0)

    def test_reminder_payload(self):
        payload = build_reminder(datetime(2026, 12, 18, 9, 0, tzinfo=DHAKA))
        self.assertIn("2026-12-19", payload["message"])
        self.assertEqual(payload["next_slot_release"], "2026-12-24")

    def test_remind_dry_run_sends_nothing(self):
        env = {"IVAC_NOTIFY_WEBHOOK_URL": "https://example.com/hook"}
        result = dispatch_reminder(build_reminder(), send=False, env=env)
        self.assertTrue(result["dry_run"])
        self.assertFalse(result["sent"]["webhook"])
        self.assertTrue(result["channels_configured"]["webhook"])

    def test_channels_unconfigured_by_default(self):
        channels = configured_channels({})
        self.assertEqual(channels, {"console": True, "webhook": False,
                                    "email": False})

    def test_email_uses_env_and_fake_smtp(self):
        sent = {}

        class FakeSMTP:
            def __init__(self, host, port, timeout=None):
                sent["host"], sent["port"] = host, port

            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return False

            def starttls(self):
                sent["tls"] = True

            def login(self, user, password):
                sent["user"] = user

            def send_message(self, msg):
                sent["subject"] = msg["Subject"]

        env = {"IVAC_SMTP_HOST": "smtp.example.com", "IVAC_SMTP_PORT": "587",
               "IVAC_SMTP_USER": "you@example.com",
               "IVAC_SMTP_PASSWORD": "app-password",
               "IVAC_SMTP_TO": "you@example.com"}
        ok = send_email(build_reminder(), env=env, smtp_factory=FakeSMTP)
        self.assertTrue(ok)
        self.assertEqual(sent["host"], "smtp.example.com")
        self.assertTrue(sent["tls"])

    def test_calendar_contents(self):
        ics = build_calendar(start=FRI, weeks=2,
                             appointment_date=date(2027, 1, 12))
        self.assertIn("BEGIN:VCALENDAR", ics)
        self.assertIn("TZID:Asia/Dhaka", ics)
        self.assertIn("IVAC slot release (Thursday)", ics)
        self.assertIn("IVAC booking window", ics)
        self.assertIn("IVAC appointment", ics)
        self.assertIn("\r\n", ics)
        # Friday 2026-12-18 has no booking window event.
        self.assertNotIn("DTSTART;TZID=Asia/Dhaka:20261218", ics)

    def test_cli_calendar_and_remind(self):
        with tempfile.TemporaryDirectory() as tmp:
            out_path = str(Path(tmp) / "cal.ics")
            out = io.StringIO()
            with redirect_stdout(out):
                self.assertEqual(main(["calendar", "--out", out_path,
                                       "--weeks", "1"]), 0)
                self.assertEqual(
                    main(["remind", "--at", "2026-12-18T09:00+06:00"]), 0)
            self.assertIn("BEGIN:VCALENDAR", Path(out_path).read_text())
            self.assertIn("dry_run", out.getvalue())


class VaultBackupTests(unittest.TestCase):
    def _queue_with_doc(self, tmp: str):
        queue = FamilyQueue()
        queue.add(QueueEntry(name="Example Person", role="primary"))
        doc = Path(tmp) / "passport.txt"
        doc.write_text("fictional passport scan", encoding="utf-8")
        add_document(queue, "Example Person", "passport", str(doc),
                     expiry_date="2032-01-09")
        return queue, doc

    def test_sha256_and_present(self):
        with tempfile.TemporaryDirectory() as tmp:
            queue, doc = self._queue_with_doc(tmp)
            self.assertEqual(sha256_file(doc),
                             hashlib.sha256(doc.read_bytes()).hexdigest())
            report = check_queue(queue, today=FRI)
            entry = report["entries"][0]
            self.assertTrue(entry["documents"][0]["present"])
            self.assertTrue(entry["documents"][0]["hash_ok"])
            self.assertIn("photo", entry["missing_kinds"])
            self.assertFalse(report["all_ready"])

    def test_changed_file_detected(self):
        with tempfile.TemporaryDirectory() as tmp:
            queue, doc = self._queue_with_doc(tmp)
            doc.write_text("tampered", encoding="utf-8")
            entry = check_queue(queue, today=FRI)["entries"][0]
            self.assertFalse(entry["documents"][0]["hash_ok"])
            self.assertTrue(any("sha256" in p for p in entry["problems"]))

    def test_expiry_warnings(self):
        with tempfile.TemporaryDirectory() as tmp:
            queue = FamilyQueue()
            queue.add(QueueEntry(name="Example Person", role="primary"))
            doc = Path(tmp) / "passport.txt"
            doc.write_text("x", encoding="utf-8")
            add_document(queue, "Example Person", "passport", str(doc),
                         expiry_date="2027-02-01")
            entry = check_queue(queue, today=FRI)["entries"][0]
            self.assertEqual(entry["documents"][0]["expiry_status"],
                             "under-6-months")

    def test_backup_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            queue, _doc = self._queue_with_doc(tmp)
            profile = load_profile(EXAMPLE)
            document = export_backup(
                queue, {"example": profile.to_dict()})
            path = write_backup(document, Path(tmp) / "backup.json")
            restored_queue, profiles = restore_backup(read_backup(path))
            self.assertEqual(restored_queue.entries[0].name,
                             "Example Person")
            self.assertEqual(len(restored_queue.entries[0].documents), 1)
            self.assertIn("example", profiles)

    def test_backup_redacted_masks_secrets(self):
        queue = FamilyQueue()
        queue.add(QueueEntry(name="Example Person", role="primary",
                             passport_no="A00000000", mobile="01700000000"))
        document = export_backup(queue, {}, redact=True)
        blob = json.dumps(document)
        self.assertNotIn("A00000000", blob)
        self.assertNotIn("01700000000", blob)
        self.assertTrue(document["redacted"])

    def test_safe_profile_filename(self):
        self.assertEqual(safe_profile_filename("Example Person!"),
                         "example-person.profile.json")

    def test_cli_backup_restore_docs(self):
        with tempfile.TemporaryDirectory() as tmp:
            queue_path = str(Path(tmp) / "queue.json")
            backup_path = str(Path(tmp) / "backup.json")
            doc = Path(tmp) / "photo.jpg"
            doc.write_bytes(make_jpeg(500, 500, 30000))
            out = io.StringIO()
            with redirect_stdout(out):
                self.assertEqual(main(
                    ["queue", "add", "--queue", queue_path,
                     "--name", "Example Person", "--role", "primary",
                     "--centres", "Khulna,Dhaka (Dhanmondi)",
                     "--earliest", "2027-01-05"]), 0)
                self.assertEqual(main(
                    ["docs", "add", "--queue", queue_path,
                     "--name", "Example Person", "--kind", "photo",
                     "--path", str(doc)]), 0)
                self.assertEqual(main(
                    ["docs", "list", "--queue", queue_path]), 0)
                self.assertEqual(main(
                    ["backup", "--queue", queue_path,
                     "--profiles", EXAMPLE, "--out", backup_path]), 0)
                self.assertEqual(main(
                    ["restore", "--in", backup_path,
                     "--queue-out", str(Path(tmp) / "restored.json"),
                     "--profiles-dir", str(Path(tmp) / "profiles")]), 0)
            self.assertTrue((Path(tmp) / "restored.json").exists())
            self.assertTrue(any((Path(tmp) / "profiles").glob("*.json")))


class DashboardExtensionTests(unittest.TestCase):
    def _queue(self):
        queue = FamilyQueue()
        queue.add(QueueEntry(
            name="Example Person", role="primary", status="webfile-ready",
            passport_no="A00000000", mobile="01700000000",
            application_id="BGD0000000000", registration_date="2026-12-10",
            centre_preferences=["Khulna"], earliest_date="2027-01-05",
            latest_date="2027-01-20"))
        return queue

    def test_dashboard_design_and_redaction(self):
        page = render_dashboard(
            self._queue(), today=FRI,
            now=datetime(2026, 12, 18, 9, 0, tzinfo=DHAKA))
        for marker in ["#0A1F44", "#C9A227", "Next booking window",
                       "in 1d 1h 0m", "deadline 2027-01-09", "Khulna",
                       "progress", "pill", "viewport", "@media"]:
            self.assertIn(marker, page)
        self.assertNotIn("A00000000", page)
        self.assertNotIn("01700000000", page)
        self.assertNotIn("http://", page.replace(
            "ivacbd.com/faq/appointment", ""))
        self.assertNotIn("<script", page)

    def test_dashboard_empty_queue(self):
        page = render_dashboard(FamilyQueue(), today=FRI)
        self.assertIn("Queue is empty", page)

    def test_extension_files_and_manifest(self):
        ext = ROOT / "extension"
        for name in ["manifest.json", "content.js", "popup.html",
                     "popup.js", "README.md"]:
            self.assertTrue((ext / name).exists(), name)
        manifest = json.loads((ext / "manifest.json").read_text())
        self.assertEqual(manifest["manifest_version"], 3)
        matches = manifest["content_scripts"][0]["matches"]
        self.assertTrue(any("indianvisa-bangladesh" in m for m in matches))
        self.assertTrue(any("appointment.ivacbd" in m for m in matches))

    def test_extension_never_submits_or_calls_network(self):
        ext = ROOT / "extension"
        for name in ["content.js", "popup.js"]:
            code = (ext / name).read_text()
            for banned in [".submit(", "requestSubmit", "fetch(",
                           "XMLHttpRequest", "WebSocket"]:
                self.assertNotIn(banned, code, f"{name}: {banned}")
        popup = (ext / "popup.html").read_text()
        self.assertIn("#0A1F44", popup)
        self.assertIn("#C9A227", popup)
        self.assertIn("Fill this page", popup)


class PhotoResizeTests(unittest.TestCase):
    def test_crop_box_center_and_top(self):
        self.assertEqual(crop_box(800, 1200, "center"), (0, 200, 800, 1000))
        top = crop_box(800, 1200, "top")
        self.assertLess(top[1], 200)  # face-safe: biased upward
        self.assertEqual(top[3] - top[1], 800)

    def test_crop_box_rejects_bad_mode(self):
        with self.assertRaises(ValueError):
            crop_box(800, 800, "bottom")

    def test_choose_quality_lands_in_window(self):
        def fake(quality):
            return bytes(int(quality * 4000))  # 95->380KB, 75->300KB
        quality, data = choose_quality(fake)
        self.assertLessEqual(len(data), 300 * 1024)
        self.assertGreaterEqual(len(data), 10 * 1024)
        self.assertEqual(quality, 75)

    def test_choose_quality_too_small_keeps_best(self):
        quality, data = choose_quality(lambda q: bytes(1000))
        self.assertEqual(quality, 95)
        self.assertEqual(len(data), 1000)

    def test_resize_with_pillow(self):
        try:
            from PIL import Image
        except ImportError:
            self.skipTest("Pillow not installed")
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "in.png"
            # Fictional gradient portrait with transparency.
            image = Image.new("RGBA", (900, 1400), (10, 31, 68, 128))
            for x in range(0, 900, 30):
                for y in range(0, 1400, 30):
                    image.putpixel((x, y), (201, 162, 39, 255))
            image.save(source)
            out = Path(tmp) / "photo.jpg"
            report = resize_photo(source, out, size=600, crop="top")
            self.assertEqual((report["width"], report["height"]), (600, 600))
            self.assertTrue(10 * 1024 <= report["size_bytes"] <= 300 * 1024,
                            report)
            self.assertTrue(report["ok"], report)

    def test_resize_rejects_out_of_spec_size(self):
        with self.assertRaises(ValueError):
            resize_photo("x.png", "y.jpg", size=200)


class UndertakingTests(unittest.TestCase):
    def setUp(self):
        self.profile = load_profile(EXAMPLE)
        self.content = undertaking_content(
            self.profile, place="Dhaka", on_date=FRI, purpose="tourism")

    def test_content_sections_and_fields(self):
        headings = [h for h, _ in self.content["sections"]]
        self.assertEqual(headings, [
            "1. Personal Details", "2. Purpose of Visit",
            "3. Return to Home Country", "4. Compliance with Indian Laws",
            "5. Acknowledgment and Declaration"])
        details = dict(self.content["personal_details"])
        self.assertEqual(details["Name as per passport"],
                         "Example Applicant")
        self.assertEqual(details["Passport No"], "A00000000")
        self.assertIn("both parents", self.content["signature_note"])

    def test_pdf_bytes_and_text(self):
        pdf = render_undertaking_pdf(self.content)
        self.assertTrue(pdf.startswith(b"%PDF"))
        text = extract_pdf_text(pdf)
        for needle in ["VISA UNDERTAKING FORM", "Example Applicant",
                       "A00000000", "Purpose of Visit",
                       "Return to Home Country", "Bangladesh",
                       "Compliance with Indian Laws",
                       "Acknowledgment and Declaration",
                       "Signature of Applicant", "Place: Dhaka",
                       "Date: 2026-12-18"]:
            self.assertIn(needle, text)

    def test_html_fields_and_print_css(self):
        page = render_undertaking_html(self.content)
        for needle in ["VISA UNDERTAKING FORM", "Example Applicant",
                       "A00000000", "#0A1F44", "#C9A227",
                       "@media print", "@page", "size:A4",
                       "both parents must sign", "Place:", "Dhaka"]:
            self.assertIn(needle, page)

    def test_cli_undertaking_both_formats(self):
        with tempfile.TemporaryDirectory() as tmp:
            pdf_path = str(Path(tmp) / "u.pdf")
            html_path = str(Path(tmp) / "u.html")
            out = io.StringIO()
            with redirect_stdout(out):
                self.assertEqual(main(
                    ["undertaking", "--profile", EXAMPLE,
                     "--out", pdf_path, "--date", "2026-12-18"]), 0)
                self.assertEqual(main(
                    ["undertaking", "--profile", EXAMPLE,
                     "--out", html_path, "--format", "html",
                     "--purpose", "medical"]), 0)
            self.assertTrue(Path(pdf_path).read_bytes().startswith(b"%PDF"))
            self.assertIn("Medical treatment",
                          Path(html_path).read_text())
            self.assertIn("unsigned", out.getvalue())


if __name__ == "__main__":
    unittest.main()
