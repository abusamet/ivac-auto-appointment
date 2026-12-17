# SPDX-License-Identifier: MIT
"""Command-line interface for ivac-auto-appointment."""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

from . import __version__
from .autofill import fill_form
from .backup import export_backup, read_backup, restore_backup, safe_profile_filename, write_backup
from .ics_export import build_calendar
from .notify import build_reminder, dispatch_reminder
from .photo import validate_photo
from .photo_resize import resize_photo
from .undertaking import generate_undertaking
from .vault import add_document, check_queue
from .webfile import webfile_info
from .checklist import checklist_to_markdown
from .planner import build_fill_plan, plan_to_json, plan_to_markdown
from .dashboard import render_dashboard
from .prep import session_prep_markdown
from .queue import FamilyQueue, QueueEntry
from .runbook import generate_runbook
from .schedule import is_booking_window_open, next_slot_release
from .session_guide import session_guide_text
from .profile import Profile
from .slotcheck import DEFAULT_INTERVAL_SECONDS, DEFAULT_URL, SlotChecker, backoff_delay
from .store import load_profile, redact_profile, save_profile
from .validation import validate_profile


def _load_or_error(path: str) -> Profile:
    if not Path(path).exists():
        raise SystemExit(f"error: profile file not found: {path}")
    try:
        return load_profile(path)
    except (ValueError, KeyError) as exc:
        raise SystemExit(f"error: could not read profile {path}: {exc}") from exc


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ivac-auto-appointment",
        description="Human-in-the-loop IVAC Bangladesh appointment assistant. "
                    "No CAPTCHA bypass, no queue bypass, human confirms submit.",
    )
    parser.add_argument("--version", action="version",
                        version=f"ivac-auto-appointment {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("init-profile", help="write a blank profile JSON to edit")
    p.add_argument("--out", default="profile.json")

    p = sub.add_parser("validate", help="validate a profile and show completeness")
    p.add_argument("--profile", required=True)

    p = sub.add_parser("plan", help="export the form-fill plan/checklist")
    p.add_argument("--profile", required=True)
    p.add_argument("--format", choices=["md", "json"], default="md")
    p.add_argument("--target", choices=["ivac-appointment", "visa-registration"],
                   default="ivac-appointment",
                   help="step 1 visa-registration form, or step 2 IVAC appointment")

    p = sub.add_parser("checklist", help="document checklist by visa type")
    p.add_argument("--visa-type", default="tourist")

    p = sub.add_parser("redact", help="print a redacted copy of a profile")
    p.add_argument("--profile", required=True)

    p = sub.add_parser("fill", help="browser autofill (human-in-the-loop)")
    p.add_argument("--profile", required=True)
    p.add_argument("--url", default=None,
                   help="override the target site URL")
    p.add_argument("--target", choices=["ivac-appointment", "visa-registration"],
                   default="ivac-appointment")
    p.add_argument("--dry-run", action="store_true",
                   help="print the fill plan without opening a browser")
    p.add_argument("--confirm-submit", action="store_true",
                   help="allow final submit after you type SUBMIT in the terminal")

    p = sub.add_parser("schedule", help="booking window + next slot release")
    p.add_argument("--at", default=None,
                   help="ISO datetime to check (default: now, Asia/Dhaka)")

    p = sub.add_parser("prep", help="15-minute booking-session prep sheet")
    p.add_argument("--profile", required=True)

    p = sub.add_parser("queue", help="family queue (max 4 applicants)")
    qsub = p.add_subparsers(dest="queue_command", required=True)
    q = qsub.add_parser("add", help="add an applicant to the family queue")
    q.add_argument("--queue", default="queue.json")
    q.add_argument("--name", required=True)
    q.add_argument("--role", choices=["primary", "secondary"], default="secondary")
    q.add_argument("--profile", default="")
    q.add_argument("--application-id", default="")
    q.add_argument("--registration-date", default="")
    q.add_argument("--passport", default="")
    q.add_argument("--mobile", default="")
    q.add_argument("--status", default="profile-ready")
    q.add_argument("--centres", default="",
                   help="ranked centre preferences, comma-separated")
    q.add_argument("--earliest", default="",
                   help="earliest acceptable appointment date YYYY-MM-DD")
    q.add_argument("--latest", default="",
                   help="latest acceptable appointment date YYYY-MM-DD")
    q = qsub.add_parser("list", help="list queue entries")
    q.add_argument("--queue", default="queue.json")
    q = qsub.add_parser("status", help="queue status summary")
    q.add_argument("--queue", default="queue.json")
    q = qsub.add_parser("update", help="update status / invoice record")
    q.add_argument("--queue", default="queue.json")
    q.add_argument("--name", required=True)
    q.add_argument("--status", default=None)
    q.add_argument("--amount", type=int, default=None, help="fee paid, BDT")
    q.add_argument("--method", default=None)
    q.add_argument("--txn", default=None, help="transaction ref (you type it)")
    q.add_argument("--invoice", default=None, help="invoice file path")

    p = sub.add_parser("runbook", help="booking-day runbook (Markdown)")
    p.add_argument("--queue", default="queue.json")
    p.add_argument("--out", default=None)

    p = sub.add_parser("dashboard", help="export redacted status dashboard HTML")
    p.add_argument("--queue", default="queue.json")
    p.add_argument("--out", default="dashboard.html")

    p = sub.add_parser("photo-check",
                       help="validate applicant photo (JPEG 10-300KB, square)")
    p.add_argument("path", help="photo file to check (local only)")

    p = sub.add_parser("photo-resize",
                       help="crop/resize photo to official spec (Pillow)")
    p.add_argument("path", help="input photo (any common format)")
    p.add_argument("--out", required=True, help="output JPEG path")
    p.add_argument("--size", type=int, default=600,
                   help="square size in px, 350-1000 (default 600)")
    p.add_argument("--crop", choices=["center", "top"], default="top",
                   help="top = face-safe upper-center bias (default)")

    p = sub.add_parser("undertaking",
                       help="generate Visa Undertaking Form (PDF/HTML)")
    p.add_argument("--profile", required=True)
    p.add_argument("--out", default="undertaking.pdf")
    p.add_argument("--format", choices=["pdf", "html"], default="pdf")
    p.add_argument("--place", default="Dhaka")
    p.add_argument("--date", default=None, help="YYYY-MM-DD (default today)")
    p.add_argument("--purpose", default="tourism",
                   help="tourism/medical/business/student/conference "
                        "or free text")

    p = sub.add_parser("webfile-info",
                       help="extract fields from your local webfile PDF")
    p.add_argument("path", help="webfile PDF downloaded from the NIC form")

    p = sub.add_parser("remind",
                       help="next booking-window reminder (dry-run default)")
    p.add_argument("--at", default=None,
                   help="ISO datetime to compute from (default: now Dhaka)")
    p.add_argument("--send", action="store_true",
                   help="actually send via configured webhook/email env vars")

    p = sub.add_parser("calendar",
                       help="export .ics: Thursday releases + booking windows")
    p.add_argument("--out", default="ivac-calendar.ics")
    p.add_argument("--weeks", type=int, default=4)
    p.add_argument("--appointment-date", default=None,
                   help="your appointment date YYYY-MM-DD (optional)")

    p = sub.add_parser("docs", help="document vault checklist (local files)")
    dsub = p.add_subparsers(dest="docs_command", required=True)
    d = dsub.add_parser("add", help="record a document for an applicant")
    d.add_argument("--queue", default="queue.json")
    d.add_argument("--name", required=True)
    d.add_argument("--kind", required=True,
                   help="passport/photo/webfile/nid/bank-statement/...")
    d.add_argument("--path", required=True)
    d.add_argument("--expiry", default="", help="expiry date YYYY-MM-DD")
    d = dsub.add_parser("list", help="list tracked documents")
    d.add_argument("--queue", default="queue.json")
    d = dsub.add_parser("check",
                        help="present/missing/hash/expiry report")
    d.add_argument("--queue", default="queue.json")

    p = sub.add_parser("backup", help="backup queue + profiles to one JSON")
    p.add_argument("--queue", default="queue.json")
    p.add_argument("--profiles", default="",
                   help="comma-separated profile JSON paths to include")
    p.add_argument("--out", default="ivac-backup.json")
    p.add_argument("--redact", action="store_true",
                   help="mask sensitive fields (safe to share, cannot refill)")

    p = sub.add_parser("restore", help="restore queue (+profiles) from backup")
    p.add_argument("--in", dest="in_path", required=True)
    p.add_argument("--queue-out", default="queue.json")
    p.add_argument("--profiles-dir", default=None,
                   help="also write restored profiles into this directory")

    p = sub.add_parser("session-guide",
                       help="peak-time session survival checklist (EN+Bangla)")
    p.add_argument("--lang", choices=["en", "bn", "both"], default="both")

    p = sub.add_parser("watch", help="respectfully watch for slot availability")
    p.add_argument("--url", default=DEFAULT_URL)
    p.add_argument("--interval", type=float, default=DEFAULT_INTERVAL_SECONDS,
                   help="seconds between checks (minimum 60, default 300)")
    p.add_argument("--state", default=".ivac-watch-state.json")
    p.add_argument("--once", action="store_true", help="check once and exit")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    if args.command == "init-profile":
        if Path(args.out).exists():
            print(f"error: {args.out} already exists; not overwriting", file=sys.stderr)
            return 2
        save_profile(Profile(), args.out)
        print(f"Wrote blank profile to {args.out}. Fill it locally; "
              "never commit or share the filled file.")
        return 0

    if args.command == "validate":
        result = validate_profile(_load_or_error(args.profile))
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0 if result["complete"] else 1

    if args.command == "plan":
        plan = build_fill_plan(_load_or_error(args.profile), target=args.target)
        title = ("Indian visa registration form-fill checklist"
                 if args.target == "visa-registration"
                 else "IVAC form-fill checklist")
        print(plan_to_json(plan) if args.format == "json"
              else plan_to_markdown(plan, title=title))
        return 0

    if args.command == "checklist":
        print(checklist_to_markdown(args.visa_type), end="")
        return 0

    if args.command == "redact":
        profile = _load_or_error(args.profile)
        print(json.dumps(redact_profile(profile.to_dict()), indent=2,
                         ensure_ascii=False))
        return 0

    if args.command == "fill":
        profile = _load_or_error(args.profile)
        try:
            result = fill_form(profile, url=args.url, dry_run=args.dry_run,
                               confirm_submit=args.confirm_submit,
                               target=args.target)
        except RuntimeError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        if args.dry_run:
            print(result["plan_markdown"])
        else:
            print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0

    if args.command == "schedule":
        from datetime import datetime
        moment = datetime.fromisoformat(args.at) if args.at else None
        result = is_booking_window_open(moment)
        result["next_slot_release"] = next_slot_release(
            moment.date() if moment else None).isoformat()
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0

    if args.command == "prep":
        print(session_prep_markdown(_load_or_error(args.profile)), end="")
        return 0

    if args.command == "queue":
        queue = FamilyQueue.load(args.queue)
        try:
            if args.queue_command == "add":
                entry = queue.add(QueueEntry(
                    name=args.name, role=args.role, profile_path=args.profile,
                    application_id=args.application_id,
                    registration_date=args.registration_date,
                    passport_no=args.passport, mobile=args.mobile,
                    status=args.status,
                    centre_preferences=[c.strip() for c in
                                        args.centres.split(",") if c.strip()],
                    earliest_date=args.earliest,
                    latest_date=args.latest))
                queue.save(args.queue)
                print(f"Added {entry.name} ({entry.role}) — "
                      f"{len(queue.entries)}/4 in queue")
            elif args.queue_command == "list":
                for e in queue.entries:
                    print(f"{e.name}\t{e.role}\t{e.status}\t"
                          f"webfile:{e.webfile()['status']}")
                if not queue.entries:
                    print("(queue empty)")
            elif args.queue_command == "status":
                print(json.dumps(queue.summary(), indent=2, ensure_ascii=False))
            elif args.queue_command == "update":
                entry = queue.get(args.name)
                if args.status:
                    queue.update_status(args.name, args.status)
                if args.amount is not None:
                    entry.invoice.amount_bdt = args.amount
                if args.method:
                    entry.invoice.method = args.method
                if args.txn:
                    entry.invoice.transaction_ref = args.txn
                if args.invoice:
                    entry.invoice.invoice_path = args.invoice
                queue.save(args.queue)
                print(f"{entry.name}: {entry.status}")
        except (ValueError, KeyError) as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        return 0

    if args.command == "runbook":
        text = generate_runbook(FamilyQueue.load(args.queue))
        if args.out:
            Path(args.out).write_text(text, encoding="utf-8")
            print(f"Wrote runbook to {args.out}")
        else:
            print(text, end="")
        return 0

    if args.command == "dashboard":
        Path(args.out).write_text(
            render_dashboard(FamilyQueue.load(args.queue)), encoding="utf-8")
        print(f"Wrote redacted dashboard to {args.out}")
        return 0

    if args.command == "photo-check":
        try:
            result = validate_photo(args.path)
        except FileNotFoundError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0 if result["ok"] else 1

    if args.command == "photo-resize":
        try:
            result = resize_photo(args.path, args.out, size=args.size,
                                  crop=args.crop)
        except (FileNotFoundError, ValueError, RuntimeError) as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0 if result["ok"] else 1

    if args.command == "undertaking":
        from datetime import date as _date
        profile = _load_or_error(args.profile)
        try:
            target = generate_undertaking(
                profile, args.out, fmt=args.format, place=args.place,
                on_date=_date.fromisoformat(args.date) if args.date else None,
                purpose=args.purpose)
        except ValueError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        print(f"Wrote {args.format.upper()} undertaking to {target}. "
              "Print it and sign by hand — it is intentionally unsigned.")
        return 0

    if args.command == "webfile-info":
        try:
            result = webfile_info(args.path)
        except (FileNotFoundError, ValueError) as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0 if result["webfile"]["status"] != "error" else 1

    if args.command == "remind":
        from datetime import datetime
        moment = datetime.fromisoformat(args.at) if args.at else None
        result = dispatch_reminder(build_reminder(moment), send=args.send)
        print(result["payload"]["message"])
        print(json.dumps({"channels_configured":
                          result["channels_configured"],
                          "sent": result["sent"],
                          "dry_run": result["dry_run"]},
                         indent=2, ensure_ascii=False))
        return 0

    if args.command == "calendar":
        from datetime import date as _date
        appointment = (_date.fromisoformat(args.appointment_date)
                       if args.appointment_date else None)
        Path(args.out).write_text(
            build_calendar(weeks=args.weeks, appointment_date=appointment),
            encoding="utf-8", newline="")
        print(f"Wrote calendar to {args.out} "
              f"({args.weeks} weeks of releases + booking windows)")
        return 0

    if args.command == "docs":
        queue = FamilyQueue.load(args.queue)
        try:
            if args.docs_command == "add":
                record = add_document(queue, args.name, args.kind,
                                      args.path, expiry_date=args.expiry)
                queue.save(args.queue)
                state = "hashed" if record.sha256 else "file not found yet"
                print(f"Recorded {record.kind} for {args.name} ({state})")
                return 0
            if args.docs_command == "list":
                for e in queue.entries:
                    for doc in e.documents:
                        print(f"{e.name}\t{doc.kind}\t{doc.path}\t"
                              f"expiry:{doc.expiry_date or '-'}")
                if not any(e.documents for e in queue.entries):
                    print("(no documents tracked)")
                return 0
            report = check_queue(queue)
            print(json.dumps(report, indent=2, ensure_ascii=False))
            return 0 if report["all_ready"] else 1
        except (ValueError, KeyError) as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2

    if args.command == "backup":
        profiles = {}
        for raw in [x.strip() for x in args.profiles.split(",") if x.strip()]:
            profiles[Path(raw).stem] = _load_or_error(raw).to_dict()
        document = export_backup(FamilyQueue.load(args.queue), profiles,
                                 redact=args.redact)
        write_backup(document, args.out)
        kind = "redacted " if args.redact else ""
        print(f"Wrote {kind}backup to {args.out} "
              f"({len(document['queue']['entries'])} applicants, "
              f"{len(profiles)} profiles). "
              + ("Safe to share." if args.redact else
                 "Contains personal data — keep it local, never commit."))
        return 0

    if args.command == "restore":
        try:
            document = read_backup(args.in_path)
            queue, profiles = restore_backup(document)
        except (FileNotFoundError, ValueError, KeyError) as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        queue.save(args.queue_out)
        written = []
        if args.profiles_dir:
            target_dir = Path(args.profiles_dir)
            target_dir.mkdir(parents=True, exist_ok=True)
            for name, data in profiles.items():
                target = target_dir / safe_profile_filename(name)
                target.write_text(json.dumps(data, indent=2,
                                             ensure_ascii=False) + "\n",
                                  encoding="utf-8")
                written.append(str(target))
        print(f"Restored {len(queue.entries)} applicants to "
              f"{args.queue_out}; profiles in backup: "
              f"{', '.join(profiles) or '(none)'}"
              + (f"; wrote {', '.join(written)}" if written else ""))
        return 0

    if args.command == "session-guide":
        print(session_guide_text(args.lang), end="")
        return 0

    if args.command == "watch":
        try:
            checker = SlotChecker(state_path=args.state, interval=args.interval)
        except ValueError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        attempt = 0
        while True:
            try:
                result = checker.check_once(args.url)
                print(json.dumps(result, ensure_ascii=False))
                attempt = 0
            except Exception as exc:  # network errors: back off, stay polite
                delay = backoff_delay(attempt)
                print(f"check failed ({exc}); backing off {delay:.0f}s",
                      file=sys.stderr)
                attempt += 1
                if args.once:
                    return 1
                time.sleep(delay)
                continue
            if args.once:
                return 0
            time.sleep(checker.interval)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
