<p align="center">
  <img src="assets/banner.svg" alt="ivac-auto-appointment banner" width="100%">
</p>

# ivac-auto-appointment

**Human-in-the-loop assistant for the two-step Indian visa journey from Bangladesh: visa registration form → IVAC appointment — prepared calmly, booked by you.**

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![CI](https://github.com/abusamet/ivac-auto-appointment/actions/workflows/ci.yml/badge.svg)](https://github.com/abusamet/ivac-auto-appointment/actions/workflows/ci.yml)
[![Version](https://img.shields.io/badge/version-0.1.0-blue.svg)](CHANGELOG.md)
[![Python](https://img.shields.io/badge/python-3.11%2B-blue.svg)](pyproject.toml)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](CONTRIBUTING.md)

> ⚠️ **Unofficial tool.** Not affiliated with IVAC, the Indian High Commission, or any government body. Rules, fees, hours and centres change — always verify on the official sites: [indianvisa-bangladesh.nic.in](https://indianvisa-bangladesh.nic.in/visa/Registration) and [appointment.ivacbd.com](https://appointment.ivacbd.com/) / [ivacbd.com/faq/appointment](https://www.ivacbd.com/faq/appointment).

## The two-step journey

1. **Visa registration** at [indianvisa-bangladesh.nic.in/visa/Registration](https://indianvisa-bangladesh.nic.in/visa/Registration) — mission/visa type/expected arrival + CAPTCHA first, a Temporary Application ID is issued (save it to resume a partial form), then personal/passport/contact/family/visa/previous-visits/profession/stay/references sections. Photo must be JPEG 10–300 KB, square (350–1000 px), white background. Submit is final (no edits afterwards) — print and sign, and preserve the web file number (Application ID, e.g. `BGD…`). The webfile PDF must be used within **30 days**.
2. **IVAC appointment + payment** at [appointment.ivacbd.com](https://appointment.ivacbd.com/) — sign up (mobile + email, both OTP-verified; use the same email as the visa application), sign in, *Book Your Appointment*, upload the primary webfile PDF (plus up to 3 secondary, max 4 applicants), select centre and date, pay, download the invoice. **The whole session must finish in 15 minutes or the slot is released.** Slots for the next two weeks open on **Thursday**; booking hours per the IVAC FAQ are Sun–Thu 12:00–17:00 and Sat 10:00–12:00 (Asia/Dhaka) — a site notice on 17 Dec 2026 showed 12:30–17:00, so hours are configurable here and must be verified officially. No same-day booking.

## Why this exists

Slots are scarce, booking windows are short, and the 15-minute session clock punishes anyone who starts unprepared: an expired webfile (over 30 days), a photo that fails the spec, the wrong centre for your district, or a payment method that isn't ready can cost you the slot. This tool helps you prepare *everything* before the clock starts — validated profile, fill checklists and autofill for both forms, photo check/resize, webfile deadline tracking, document vault, schedule awareness, reminders, calendar export and a minute-by-minute session prep sheet — while keeping you firmly in control of CAPTCHA, OTP, payment and submit.

## Positioning: personal/family assistant, not an agent booking bot

This is a preparation assistant for **yourself and your family** (max 4 applicants: 1 primary + 3 secondary, as IVAC allows). It is explicitly **not** slot-sniping, proxy/anti-ban tooling, CAPTCHA bypass, OTP interception, auto-payment checkout, or multi-client agent booking. The IVAC FAQ states agents and touts are **strictly not authorized** — book only for yourself/your family, and never pay anyone who promises slots.

## Safety & rules (built in, not bolted on)

- 🚫 **No CAPTCHA solving/bypass. No queue bypass. No mass or multi-account booking. No credential harvesting. No proxy/anti-ban or rate-limit evasion.**
- 🧑 **Human-in-the-loop:** headed browser by default; pauses at CAPTCHA/OTP/payment; final submit only with `--confirm-submit` **and** you typing `SUBMIT`. The Chrome extension never clicks or submits at all.
- 🐌 **Respectful polling:** slot checks refuse intervals under 60 s (default 5 minutes, jitter, exponential backoff, tool-identifying User-Agent, no login automation).
- 🔒 **Your data stays local:** profile, queue, documents and backups are files on your machine, git-ignored by default, with redaction helpers for safe sharing. Photo/webfile tools read local files and upload nothing.
- ✍️ **Never pre-signed:** the generated Visa Undertaking Form leaves the signature line blank for hand signing.

## Feature table

| Area | What you get | Command |
|---|---|---|
| Profile | Full form-section model, validation with Bangla + English explanations, completeness score, date/phone/email/passport/Application-ID checks | `init-profile`, `validate`, `redact` |
| Fill plans | One profile mapped to both forms (label aliases), Markdown/JSON checklists | `plan --target visa-registration\|ivac-appointment` |
| Autofill (CLI) | Optional Playwright, headed, label heuristics, human checkpoints | `fill [--dry-run]` |
| Autofill (browser) | Manifest V3 Chrome extension, gold-highlighted fields, never submits | [`extension/`](extension/README.md) |
| Photo | Spec validator (JPEG, 10–300 KB, square 350–1000 px) + resizer with face-safe crop and quality targeting (optional Pillow) | `photo-check`, `photo-resize` |
| Webfile | Local PDF field extraction (Application ID, registration date, mission, visa type) + 30-day deadline | `webfile-info` |
| Undertaking | Visa Undertaking Form from profile: professional A4 PDF or print-ready HTML, blank signature | `undertaking` |
| Schedule | Booking-window check, next Thursday slot release, configurable hours (Asia/Dhaka) | `schedule` |
| Reminders | Next-window reminder to console / webhook / email (env-configured, dry-run default) | `remind [--send]` |
| Calendar | `.ics` export: Thursday releases, booking windows, your appointment | `calendar` |
| Session prep | 15-minute prep sheet with ranked centre/date preferences | `prep` |
| Family queue | Max 4 applicants, status pipeline, centre/date preferences, invoice tracker (record-only) | `queue add\|list\|status\|update` |
| Runbook | Booking-day minute-by-minute Markdown checklist | `runbook` |
| Dashboard | Self-contained navy/gold HTML: countdown hero, cards, status pills, progress bars, redacted | `dashboard` |
| Document vault | Per-applicant local document tracking: present/missing, sha256 integrity, expiry | `docs add\|list\|check` |
| Backup | Queue + profiles to one JSON, optional redaction; restore | `backup`, `restore` |
| Checklist | Documents by visa type with fee/centre notes | `checklist` |
| Slot watcher | Polite availability checks, de-duplicated console/webhook alerts | `watch` |
| Session Guard | Peak-time session protection in the extension: refresh warning, autosave/restore, single-tab warning, 5/2/1-min timers, offline guidance, tab-discard protection + EN/Bangla checklist | `session-guide`, [`extension/`](extension/README.md) |

## Architecture

![Architecture](assets/architecture.svg)

Profile JSON → validation → fill plans (both targets) / checklist / session prep / undertaking → optional headed-browser or extension autofill with human checkpoints. The family queue, document vault, dashboard, reminders and calendar all read the same local state. The slot watcher is a separate, rate-limited path that only alerts; it never books.

## Quick start

Not on PyPI yet — install from git:

```bash
pip install "git+https://github.com/abusamet/ivac-auto-appointment.git"
# optional browser autofill:
pip install "ivac-auto-appointment[browser] @ git+https://github.com/abusamet/ivac-auto-appointment.git"
playwright install chromium
# optional photo resizing:
pip install "ivac-auto-appointment[photo] @ git+https://github.com/abusamet/ivac-auto-appointment.git"
```

Every command below runs as-is against the bundled fictional example profile:

```bash
ivac-auto-appointment validate --profile examples/profile.example.json
ivac-auto-appointment plan --profile examples/profile.example.json --target visa-registration
ivac-auto-appointment plan --profile examples/profile.example.json --target ivac-appointment
ivac-auto-appointment checklist --visa-type tourist
ivac-auto-appointment schedule --at 2026-12-19T11:00+06:00
ivac-auto-appointment prep --profile examples/profile.example.json
ivac-auto-appointment fill --profile examples/profile.example.json --target visa-registration --dry-run
ivac-auto-appointment remind --at 2026-12-18T09:00+06:00
ivac-auto-appointment calendar --out /tmp/ivac-calendar.ics --weeks 2
ivac-auto-appointment undertaking --profile examples/profile.example.json --out /tmp/undertaking.pdf --date 2026-12-18
ivac-auto-appointment undertaking --profile examples/profile.example.json --out /tmp/undertaking.html --format html
ivac-auto-appointment queue add --queue /tmp/queue.json --name "Example Person" --role primary --centres "Khulna,Dhaka (Dhanmondi)" --earliest 2027-01-05 --latest 2027-01-20
ivac-auto-appointment queue status --queue /tmp/queue.json
ivac-auto-appointment runbook --queue /tmp/queue.json
ivac-auto-appointment dashboard --queue /tmp/queue.json --out /tmp/dashboard.html
ivac-auto-appointment backup --queue /tmp/queue.json --profiles examples/profile.example.json --out /tmp/ivac-backup.json --redact
ivac-auto-appointment restore --in /tmp/ivac-backup.json --queue-out /tmp/queue-restored.json
```

For your own application: `ivac-auto-appointment init-profile --out profile.json`, fill it locally (never commit it), then use the same commands with `--profile profile.json`. Photo and webfile helpers take your local files:

```bash
ivac-auto-appointment photo-check photo.jpg
ivac-auto-appointment photo-resize photo.png --out photo.jpg --size 600 --crop top
ivac-auto-appointment webfile-info webfile.pdf
ivac-auto-appointment docs add --queue /tmp/queue.json --name "Example Person" --kind passport --path passport.pdf --expiry 2032-01-09
ivac-auto-appointment docs check --queue /tmp/queue.json   # exit 1 until every expected document is tracked
ivac-auto-appointment watch --interval 300
```

### Real outputs (fictional example data)

```text
$ ivac-auto-appointment validate --profile examples/profile.example.json
{
  "score": 100,
  "complete": true,
  "missing": [],
  "invalid": [],
  "warnings": [],
  "required_total": 29,
  "required_present": 29
}
```

```text
$ ivac-auto-appointment schedule --at 2026-12-19T11:00+06:00
{
  "open": true,
  "local_time": "2026-12-19T11:00:00+06:00",
  "window": "10:00-12:00",
  "same_day_booking": false,
  "next_slot_release": "2026-12-24"
}
```

```text
$ ivac-auto-appointment remind --at 2026-12-18T09:00+06:00
IVAC booking window opens 2026-12-19T10:00:00+06:00 (closes
2026-12-19T12:00:00+06:00, Asia/Dhaka). Next Thursday slot release:
2026-12-24. Before signing in: original webfile PDF(s) ready (under 30
days), centre/date preferences decided, payment ready (BDT 1,500,
verify fee). The session limit is 15 minutes. Verify hours on
ivacbd.com — they change.
```

```text
$ ivac-auto-appointment webfile-info webfile.pdf
{
  "application_id": "BGD0000000000",
  "mission": "BANGLADESH-DHAKA",
  "visa_type": "Tourist Visa",
  "registration_date": "2026-12-10",
  "webfile": { "status": "ok", "age_days": 8,
               "message": "Webfile is 8 days old (limit 30)." },
  "deadline_30_days": "2027-01-09"
}
```

## Chrome extension

[`extension/`](extension/README.md) is a Manifest V3 extension in the same navy/gold identity: paste your profile JSON into the popup, press **Fill this page** on either official form, and matched fields are filled and highlighted gold for review. It never clicks, submits, or touches CAPTCHA/OTP/payment fields, and makes no network calls. Load it unpacked via `chrome://extensions` → Developer mode → **Load unpacked**.

## Session Guard (peak-time token protection)

When slots drop, thousands try at once, pages hang, and the session/token is easily lost to a refresh, a second tab, a network drop or a missed payment deadline. The extension's **Session Guard** protects the one session you have, in the same tab: warn-before-refresh, autosave + one-click restore of non-sensitive entries (never password/OTP/CAPTCHA/payment), duplicate-tab warning, slot-hold/payment countdowns alerting at 5/2/1 minutes, online/offline guidance, and optional tab-discard protection. It never copies tokens, pings the server, simulates activity, or farms tabs — see [docs/session-guard.md](docs/session-guard.md). The companion checklist prints in English + Bangla:

```bash
ivac-auto-appointment session-guide --lang bn
```

## Fees, centres and rules (verify officially)

Per the IVAC Appointment FAQ (effective 16 Aug 2026, ivacbd.com/faq/appointment): processing fee **BDT 1,500** (from 10 Aug 2025), no Indian government visa fee for Bangladeshi nationals; payment by card, MFS (bKash/Nagad), internet banking or Bangla QR; appointment confirmed only after successful payment; confirmed appointments **cannot be cancelled, rescheduled or transferred**; payment success with unconfirmed slot is refunded via reconciliation (no invoice). Centres: Dhaka (2), Chattogram, Rajshahi, Sylhet, Khulna — jurisdiction by residence district, wrong centre risks rejection. Webfile PDF must be original, under 30 days old; edited PDFs are rejected. Passport should have 6+ months validity and 2 blank pages. Live-checked site behaviour and rule discrepancies are recorded in [docs/live-site-notes.md](docs/live-site-notes.md). **All of this can change — verify on the official site before booking.**

## FAQ

**Is this a booking bot?** No. It prepares you and your family (max 4 applicants) and fills forms under your supervision. It does not snipe slots, bypass queues/CAPTCHA, intercept OTPs, auto-pay, or book for clients. IVAC states agents/touts are strictly not authorized.

**Does my data leave my machine?** No. Profiles, queue, documents, photo/webfile checks, dashboard and backups are local files. The only outbound paths are ones you configure yourself: a webhook URL or SMTP server for reminders, and the polite public-page slot check in `watch`.

**What if autofill misses a field?** Site markup changes; matching is label-based and heuristic. The fill plan, extension popup and CLI all report unmatched fields so you can complete them by hand. Always review every field — a submitted visa form cannot be edited.

**My photo is the wrong size/format. What now?** `photo-resize` center/top-crops to square, resizes to 350–1000 px, flattens transparency onto white, and targets 10–300 KB JPEG, then validates the result. Background and face quality remain your responsibility.

**My webfile is older than 30 days.** Register again on the NIC form to get a fresh webfile before booking; `webfile-info` and the queue/dashboard warn at 25+ days and error at 30+.

**Can I book for my parents/spouse together?** Yes — one primary plus up to three secondary webfiles in a single booking, which is exactly what the family queue models.

**Why did the booking hours in the tool differ from the site?** IVAC changes hours by notice (the FAQ says 12:00, a Dec 2026 notice said 12:30). Hours are configurable in `schedule.BookingHours`; always trust the live site.

## Agentic prompts & automation

See [`prompts/`](prompts/): `system_agent.md` (assistant that helps an applicant prepare, never invents data, human confirms), `automation_workflow.md` (profile → validate → register → prep → book), and `safety_and_rules.md` (the non-negotiable guardrails).

## Roadmap

- Bangla UI strings for the CLI
- More centre/jurisdiction guidance as official data is published
- Optional local encrypted profile storage
- Live IVAC field-label re-check during an open booking window

## Contributing

Issues and PRs welcome — see [CONTRIBUTING.md](CONTRIBUTING.md). Never include real personal data (passport/NID/phone) in issues, tests or fixtures; fictional examples only.

## License

MIT © 2026 Abu Samet Ibna Haque — see [LICENSE](LICENSE).
