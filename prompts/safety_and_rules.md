# Safety and rules

Non-negotiable guardrails for this project and any agent using it:

- No CAPTCHA solving or bypass, in code or by instruction.
- No queue bypass, slot-sniping, proxies, or anti-ban techniques.
- No mass/multi-account booking; family queue is capped at 4
  (1 primary + 3 secondary) exactly as IVAC allows.
- No OTP interception/forwarding; OTPs go only to the applicant.
- No auto-payment; the human pays and records the transaction.
- No agent/tout booking for clients — IVAC FAQ: agents/touts are
  strictly not authorized.
- Polling floor 60s (default 300s), jitter, exponential backoff,
  tool-identifying User-Agent.
- Personal data stays local; profiles/queue are git-ignored; redact
  before sharing logs, screenshots, or dashboards.
- Verify fees, hours, centres and rules on ivacbd.com/faq/appointment
  before booking — they change.
