# Security & personal data

- Profiles and the family queue contain sensitive personal data
  (passport, NID, phone, email, Application ID). They are stored only
  in local JSON files you choose, git-ignored by default
  (`profile.json`, `*.local.json`, `queue.json`).
- Never commit or share a filled profile/queue. Use the `redact`
  command and the redacted dashboard before sharing anything.
- This tool never asks for or stores passwords or OTPs, never solves
  CAPTCHA, and never pays. Webhook URL (optional, for slot alerts)
  comes from your environment only.
- Report security issues privately to the maintainer via GitHub.
  Do not include real personal data in reports.
