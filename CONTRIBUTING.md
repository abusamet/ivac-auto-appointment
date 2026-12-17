# Contributing

Thanks for helping applicants prepare better.

- Fictional data only in tests, fixtures and examples — never real
  passport, NID, phone, email or application IDs.
- No CAPTCHA bypass, queue bypass, slot-sniping, proxy/anti-ban,
  OTP interception, auto-payment, or agent/tout booking features.
  PRs adding those will be closed.
- Keep polling respectful: 60s floor stays.
- Run tests before submitting: `PYTHONPATH=src python -m unittest discover -s tests`
- Cite official sources (ivacbd.com/faq/appointment) for rule changes,
  and mark schedules/fees as changeable config.
