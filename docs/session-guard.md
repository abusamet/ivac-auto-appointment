# Session Guard — keeping your IVAC session alive at peak time

At slot-release time thousands of applicants hit the IVAC server at
once. Pages hang, spinners spin, and the booking session/token is
easily lost. Session Guard (in the Chrome extension) plus the
`session-guide` CLI checklist help you protect the one session you
already have, in the one tab you are booking in — legitimately.

## Why tokens get lost

| Cause | What happens |
|---|---|
| **Refresh / Back button** | The portal treats it as abandoning the flow; the held slot and session state can be invalidated. |
| **Duplicate tab or login** | A second tab/device logging in with the same account commonly invalidates the first session's token. |
| **Network drop / switching** | The connection (and sometimes the IP) changes mid-flow; payment state becomes unknown. |
| **Session / slot-hold expiry** | Booking sessions are short (slot hold and payment have their own deadlines); miss one and the slot is released. |
| **Tab discarded by Chrome** | Under memory pressure Chrome unloads background tabs; returning reloads the page and can kill the session. |
| **Server overload** | The server itself times out or drops sessions under load. No client tool can resurrect a server-dropped session. |

## What Session Guard does

All of it is local to your browser; the extension makes **zero
network calls** (test-enforced in this repo).

- **Refresh warning** — if you have entered anything, refreshing or
  navigating away asks for confirmation first (toggleable).
- **Autosave + restore** — non-sensitive form entries are saved to
  `chrome.storage.local` every few seconds. After a reload or crash,
  one click in the popup restores them, gold-highlighted for review.
  Password, OTP, CAPTCHA, payment, card and file fields are
  **never** saved or restored (explicit exclusion list in code).
- **Single-tab guard** — a local heartbeat (tab IDs in local storage
  only) detects the appointment site open in another tab and warns
  that duplicate sessions can invalidate the token.
- **Session timers** — start a slot-hold / booking-session / payment
  countdown from the popup; the toolbar badge counts down and alerts
  fire at **5, 2 and 1 minutes** (badge + in-page banner), even with
  the popup closed.
- **Connection indicator** — online/offline banner with guidance:
  don't refresh during payment; afterwards check payment status
  before ever paying again.
- **Tab-discard protection** — optional toggle sets
  `autoDiscardable=false` on the booking tab so Chrome does not
  unload it mid-booking. Guidance: keep the tab open and in front,
  plug the laptop in, disable sleep during the window.

## What Session Guard deliberately does not do

- ❌ Extract, copy, export or reuse session tokens across browsers
- ❌ Ping/keep-alive the server or simulate clicks/keystrokes to
  evade idle timeouts
- ❌ Farm multiple tabs/sessions/accounts
- ❌ Read or type CAPTCHA, OTP, password or payment details
- ❌ Click buttons or submit anything

If the server drops your session anyway, log in again in the same
single tab and re-enter fairly. Anyone selling "token protection" or
guaranteed slots is exactly who IVAC warns against.

## Permissions, justified

| Permission | Why |
|---|---|
| `storage` | Profile JSON, guard settings, autosaved entries, tab heartbeat, timers — all local. |
| `activeTab` | Popup messages the tab you are looking at (fill / restore). |
| `alarms` | Timer alerts at 5/2/1 minutes while the popup is closed. |
| `tabs` | Set `autoDiscardable` on the booking tab when you toggle protection on. No tab URLs/titles are read or stored. |

Content scripts run only on `indianvisa-bangladesh.nic.in` and
`appointment.ivacbd.com`.

## CLI companion

```bash
ivac-auto-appointment session-guide          # English + Bangla
ivac-auto-appointment session-guide --lang bn
```

prints the peak-time survival checklist: one tab only, don't refresh,
stable connection, payment ready, timers running, and what to do if
the page hangs (wait — don't resubmit payment; check payment status).
