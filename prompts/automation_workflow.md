# Automation workflow

1. **Profile** — `init-profile`, fill locally, `validate` until complete.
2. **Step 1: visa registration** — `plan --target visa-registration`,
   complete the form at indianvisa-bangladesh.nic.in/visa/Registration
   (human solves CAPTCHA, saves Temporary Application ID, submits,
   prints + signs, preserves web file number). Record
   `registration_date` — the webfile must be under 30 days at booking.
3. **Family queue** — `queue add` each applicant (1 primary + up to 3
   secondary), track status as they progress.
4. **Schedule** — `schedule` for booking window and next Thursday slot
   release; optionally `watch --interval 300` for polite alerts.
5. **Booking day** — `runbook` + `prep`; human signs in, uploads
   webfile PDF(s), selects centre/date, pays, downloads invoice —
   inside the 15-minute session.
6. **After** — `queue update` with payment method/transaction ref/
   invoice path, `checklist` for documents, `dashboard` for status.
7. **Throughout** — `photo-check`/`photo-resize` for the applicant
   photo, `webfile-info` for the 30-day deadline, `undertaking` for
   the Visa Undertaking Form (print + hand-sign), `docs check` for
   the document vault, `remind`/`calendar` for window awareness,
   `backup` before changing machines.

At every step the human confirms CAPTCHA, OTP, payment and submit.
