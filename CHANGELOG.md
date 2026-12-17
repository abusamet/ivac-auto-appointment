# Changelog

## 0.1.0 — 2026-12-18

- Initial release: profile model + validation (Bangla/English),
  two fill-plan targets (visa registration, IVAC appointment),
  document checklist, schedule/booking-window module, webfile-age
  checks, 15-minute session prep, family queue (max 4), booking-day
  runbook, invoice tracker, redacted HTML dashboard, respectful slot
  watcher, optional Playwright human-in-the-loop autofill.
- Ranked centre preferences + earliest/latest acceptable dates in
  profile and queue; prep, runbook and dashboard use them.
- Photo validator (JPEG magic/SOF parsing, 10-300 KB, square
  350-1000 px) and photo resizer (optional Pillow `[photo]` extra:
  face-safe crop, white flattening, quality targeting, validator
  re-check on output).
- Local webfile PDF extractor (uncompressed/FlateDecode streams):
  Application ID, registration date, mission, visa type, 30-day
  deadline — nothing uploaded.
- Visa Undertaking Form generator from profile: professional A4 PDF
  (stdlib writer, navy/gold) and print-ready HTML; signature line
  always blank for hand signing.
- Booking-window reminders (console/webhook/email via env vars,
  dry-run default) and `.ics` calendar export (Thursday slot
  releases, booking windows, appointment date).
- Document vault checklist per applicant: present/missing, sha256
  integrity, expiry tracking; backup/restore of queue + profiles
  with optional redaction.
- Chrome extension (Manifest V3, `extension/`): paste profile JSON,
  fill + gold-highlight official form fields, never submits, no
  network calls.
- Session Guard (extension + CLI): peak-time session protection —
  refresh/navigation warning, local autosave + one-click restore of
  non-sensitive entries (password/OTP/CAPTCHA/payment excluded),
  single-tab duplicate-session warning, slot-hold/payment timers
  with 5/2/1-minute badge+banner alerts, online/offline guidance,
  optional tab-discard protection; `session-guide` checklist in
  English + Bangla and docs/session-guard.md. No token copying, no
  server pinging, no simulated activity, zero extension network
  calls (test-enforced).
- Dashboard redesign: navy/gold identity, countdown hero, cards,
  status pills, progress bars, webfile deadline badges, responsive.
