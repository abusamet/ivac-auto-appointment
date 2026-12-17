# SPDX-License-Identifier: MIT
"""Local status dashboard export — one self-contained HTML file.

Navy (#0A1F44) + gold (#C9A227) identity, cards, status pills,
progress bars and a booking-window countdown hero. Generated locally,
no server, no external assets. Passport, phone and Application ID are
redacted before rendering.
"""

from __future__ import annotations

import html
from datetime import date, datetime

from .queue import STATUS_PIPELINE, FamilyQueue
from .schedule import (
    DHAKA, next_booking_window, next_slot_release, webfile_deadline,
)
from .store import mask_value

_CSS = """
:root{--navy:#0A1F44;--navy-2:#12294d;--gold:#C9A227;--gold-soft:#e8cf7a;
--ink:#f5f1e6;--muted:#b9c4d8;--ok:#2e9e6b;--warn:#d9930d;--bad:#c0392b;
--card:#ffffff;--card-ink:#16233c;--line:#e4e0d2}
*{box-sizing:border-box}
body{margin:0;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,
"Helvetica Neue",Arial,sans-serif;background:linear-gradient(180deg,#eef1f7,
#f7f5ee);color:var(--card-ink)}
header{background:linear-gradient(135deg,var(--navy),var(--navy-2));
color:var(--ink);padding:2rem 1.5rem 1.5rem;border-bottom:4px solid var(--gold)}
header h1{margin:0 0 .35rem;font-size:1.7rem;letter-spacing:.02em}
header h1 .accent{color:var(--gold)}
header p{margin:0;color:var(--muted);max-width:60rem;line-height:1.5}
main{max-width:72rem;margin:0 auto;padding:1.5rem}
.hero{display:grid;grid-template-columns:repeat(auto-fit,minmax(15rem,1fr));
gap:1rem;margin-bottom:1.5rem}
.hero .card{background:linear-gradient(150deg,var(--navy),#17325e);
color:var(--ink);border:1px solid rgba(201,162,39,.45)}
.card{background:var(--card);border-radius:14px;padding:1.1rem 1.25rem;
box-shadow:0 6px 24px rgba(10,31,68,.10),0 1px 4px rgba(10,31,68,.08)}
.card h2{margin:0 0 .4rem;font-size:.8rem;text-transform:uppercase;
letter-spacing:.12em;color:var(--gold)}
.hero .big{font-size:1.55rem;font-weight:700;line-height:1.2}
.hero .sub{color:var(--muted);margin-top:.35rem;line-height:1.45}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(20rem,1fr));
gap:1rem}
.applicant h3{margin:0;font-size:1.15rem;color:var(--navy)}
.applicant .role{color:#6b7690;font-size:.85rem;text-transform:capitalize}
.row{display:flex;justify-content:space-between;gap:1rem;padding:.45rem 0;
border-bottom:1px solid var(--line);font-size:.92rem}
.row:last-child{border-bottom:none}
.row .k{color:#6b7690}.row .v{font-weight:600;text-align:right}
.pill{display:inline-block;padding:.18rem .6rem;border-radius:999px;
font-size:.78rem;font-weight:700;color:#fff;background:var(--navy)}
.pill.ok{background:var(--ok)}.pill.warn{background:var(--warn)}
.pill.bad{background:var(--bad)}.pill.gold{background:var(--gold);
color:var(--navy)}
.progress{height:.55rem;border-radius:999px;background:#e9e6da;overflow:hidden;
margin:.5rem 0 .25rem}
.progress>div{height:100%;border-radius:999px;
background:linear-gradient(90deg,var(--gold),var(--gold-soft))}
.note{color:#5a657d;font-size:.88rem;line-height:1.55;margin-top:1.5rem}
.empty{grid-column:1/-1;text-align:center;color:#6b7690;padding:2.5rem}
footer{max-width:72rem;margin:0 auto;padding:0 1.5rem 2rem;color:#8a93a8;
font-size:.82rem}
@media (max-width:640px){header h1{font-size:1.35rem}main{padding:1rem}}
"""

_STATUS_PILL = {"ok": "ok", "warning": "warn", "error": "bad", "unknown": ""}


def _countdown_text(seconds: int) -> str:
    if seconds <= 0:
        return "open now"
    days, rem = divmod(seconds, 86400)
    hours, rem = divmod(rem, 3600)
    minutes = rem // 60
    parts = []
    if days:
        parts.append(f"{days}d")
    if hours or days:
        parts.append(f"{hours}h")
    parts.append(f"{minutes}m")
    return "in " + " ".join(parts)


def render_dashboard(queue: FamilyQueue, today: date | None = None,
                     now: datetime | None = None) -> str:
    now = now or datetime.now(DHAKA)
    today = today or now.astimezone(DHAKA).date()
    window = next_booking_window(now)
    release = next_slot_release(today)
    countdown = _countdown_text(window["seconds_until_open"])
    opens = window["opens_at"].replace("T", " ")[:16]
    closes = window["closes_at"].replace("T", " ")[:16]

    cards = []
    for e in queue.entries:
        age = e.webfile(today=today)
        deadline = webfile_deadline(e.registration_date)
        step = STATUS_PIPELINE.index(e.status) + 1
        pct = round(100 * step / len(STATUS_PIPELINE))
        pill = _STATUS_PILL.get(age["status"], "")
        badge = (f'<span class="pill {pill}">webfile '
                 f'{html.escape(age["status"])}'
                 + ("" if age["age_days"] is None
                    else f' · {age["age_days"]}d')
                 + "</span>")
        if deadline:
            badge += (f' <span class="pill gold">deadline '
                      f'{html.escape(deadline)}</span>')
        centres = ", ".join(e.centre_preferences) or "—"
        dates = (f"{e.earliest_date or '…'} → {e.latest_date or '…'}"
                 if (e.earliest_date or e.latest_date) else "—")
        cards.append(f"""
<article class="card applicant">
  <h3>{html.escape(e.name)}</h3>
  <div class="role">{html.escape(e.role)} applicant</div>
  <div class="progress" role="progressbar" aria-valuenow="{pct}"
       aria-valuemin="0" aria-valuemax="100"><div style="width:{pct}%"></div></div>
  <div class="row"><span class="k">Status</span>
    <span class="v"><span class="pill">{html.escape(e.status)}</span>
    {step}/{len(STATUS_PIPELINE)}</span></div>
  <div class="row"><span class="k">Webfile</span>
    <span class="v">{badge}</span></div>
  <div class="row"><span class="k">Passport</span>
    <span class="v">{html.escape(mask_value(e.passport_no) or '—')}</span></div>
  <div class="row"><span class="k">Mobile</span>
    <span class="v">{html.escape(mask_value(e.mobile) or '—')}</span></div>
  <div class="row"><span class="k">Application ID</span>
    <span class="v">{html.escape(mask_value(e.application_id) or '—')}</span></div>
  <div class="row"><span class="k">Centre preferences</span>
    <span class="v">{html.escape(centres)}</span></div>
  <div class="row"><span class="k">Acceptable dates</span>
    <span class="v">{html.escape(dates)}</span></div>
  <div class="row"><span class="k">Documents tracked</span>
    <span class="v">{len(e.documents)}</span></div>
  <div class="row"><span class="k">Payment</span>
    <span class="v">{html.escape(e.invoice.method or '—')}</span></div>
  <div class="row"><span class="k">Invoice</span>
    <span class="v">{'saved' if e.invoice.invoice_path else '—'}</span></div>
</article>""")
    body = "\n".join(cards) or (
        '<div class="card empty">Queue is empty — add applicants with '
        '<code>queue add</code>.</div>')
    generated = now.astimezone(DHAKA).strftime("%Y-%m-%d %H:%M")

    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>IVAC family queue status</title>
<style>{_CSS}</style></head><body>
<header>
  <h1>IVAC family queue <span class="accent">status</span></h1>
  <p>Personal/family assistant only — not an agent booking bot. Agents and
  touts are strictly not authorized by IVAC. Sensitive fields are redacted.
  Verify rules, hours and fees on ivacbd.com/faq/appointment.</p>
</header>
<main>
  <section class="hero">
    <div class="card"><h2>Next booking window</h2>
      <div class="big">{html.escape(countdown)}</div>
      <div class="sub">{html.escape(opens)} → {html.escape(closes)}
      (Asia/Dhaka). No same-day booking.</div></div>
    <div class="card"><h2>Next slot release</h2>
      <div class="big">{release.isoformat()}</div>
      <div class="sub">Thursday release for the next two weeks
      (IVAC FAQ). Session limit: 15 minutes.</div></div>
    <div class="card"><h2>Applicants</h2>
      <div class="big">{len(queue.entries)} of 4</div>
      <div class="sub">1 primary + up to 3 secondary per booking.</div></div>
  </section>
  <section class="grid">
{body}
  </section>
  <p class="note">Webfile PDFs must be the originals and under 30 days old
  at booking; edited PDFs are rejected. Confirmed appointments cannot be
  cancelled, rescheduled or transferred. This page was generated locally —
  no data left your machine.</p>
</main>
<footer>ivac-auto-appointment · unofficial tool, not affiliated with IVAC or
the Indian High Commission · generated {generated} Asia/Dhaka</footer>
</body></html>
"""
