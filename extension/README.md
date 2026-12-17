# IVAC Autofill Assistant — Chrome extension

A small, human-in-the-loop companion to
[ivac-auto-appointment](../README.md). It fills the visible fields of
the official Indian visa registration form
(`indianvisa-bangladesh.nic.in`) and the IVAC appointment portal
(`appointment.ivacbd.com`) from a profile JSON **you** paste in,
highlights every filled field in gold for review — and stops there.

## What it deliberately does not do

- ❌ Never clicks buttons and never submits a form
- ❌ Never reads or types CAPTCHA answers, OTPs, passwords or payment
  details (those fields are explicitly skipped)
- ❌ No network calls, no analytics, no remote code
- ❌ No slot-sniping, proxy or anti-ban behaviour of any kind

Verification codes, payment and the final submit always stay with you.
A submitted visa form cannot be edited, so review every highlighted
field before continuing.

## Install (load unpacked)

1. Open `chrome://extensions` in Chrome (or any Chromium browser).
2. Turn on **Developer mode** (top-right toggle).
3. Click **Load unpacked** and select this `extension/` folder.
4. Pin **IVAC Autofill Assistant** to the toolbar for easy access.

## Use

1. Prepare your profile with the CLI (`init-profile`, then edit
   `profile.json` locally) or copy
   [`../examples/profile.example.json`](../examples/profile.example.json)
   and replace the fictional values with your own.
2. Open the official form page and navigate to the step you want to
   fill.
3. Click the extension icon, paste your profile JSON, and press
   **Fill this page**.
4. Fields that matched are filled and outlined in gold. The popup
   reports how many fields were filled and lists any profile fields it
   could not match — fill those by hand.
5. Review everything, complete the CAPTCHA / OTP / payment steps
   yourself, and submit when ready.
6. Press **Clear** any time to remove the saved profile from the
   browser and clear the highlights.

## Session Guard (peak-time token protection)

At slot-release time thousands of applicants try at once, pages hang,
and the session/token is easily lost. The popup's **Session Guard**
section helps you keep the session you have, in the same tab:

- **Warn before refresh / leaving** — confirmation prompt once you
  have entered anything (toggleable).
- **Autosave + Restore saved entries** — non-sensitive entries saved
  locally every few seconds; one click restores them after a reload
  or crash, gold-highlighted. Password/OTP/CAPTCHA/payment/file
  fields are never saved.
- **Single-tab warning** — local heartbeat detects this site open in
  another tab; duplicate sessions can invalidate the token, so book
  in one tab only.
- **Session timers** — booking-session (15 min), slot-hold (30 min)
  and payment (10 min) presets; badge countdown with alerts at
  5 / 2 / 1 minutes, even with the popup closed.
- **Connection status** — offline banner: do not refresh during
  payment; when back online, check payment status before paying again.
- **Protect this tab** — stops Chrome discarding (unloading) the
  booking tab under memory pressure. Keep it open and in front, plug
  the laptop in, disable sleep during the window.

It never extracts/copies tokens, pings the server, simulates clicks
or keystrokes, or farms tabs. Full explanation:
[../docs/session-guard.md](../docs/session-guard.md); the companion
checklist is `ivac-auto-appointment session-guide` (English + Bangla).

### Permissions, justified

| Permission | Why |
|---|---|
| `storage` | Profile, guard settings, autosaved entries, tab heartbeat, timers — all local |
| `activeTab` | Popup messages the tab you are looking at (fill / restore) |
| `alarms` | Timer alerts at 5/2/1 minutes while the popup is closed |
| `tabs` | Set `autoDiscardable` on the booking tab when protection is toggled on; no tab URLs/titles read or stored |

## Privacy

The pasted profile is stored only in `chrome.storage.local` on your
own machine. It is never transmitted anywhere — the extension contains
no network code at all, which you can verify by reading the four short JS files
(`content.js`, `session-guard.js`, `background.js`, `popup.js`) —
the test suite also enforces it.
Treat the pasted JSON like the profile file itself: do not share it.

## How matching works

Fields are matched by their visible labels (with a small alias list,
e.g. "Passport No" / "Passport Number"), `aria-label`, `name`, `id` and
placeholder text. Site markup changes over time, so a field may
occasionally not match — the popup tells you exactly which ones to
fill manually. Dropdowns are matched by option text/value.

## Files

| File | Purpose |
|---|---|
| `manifest.json` | Manifest V3 declaration; runs only on the two official domains |
| `content.js` | Label-based field matching, gold highlighting, safety skips |
| `session-guard.js` | Refresh warning, autosave/restore, single-tab + connection banners |
| `background.js` | Session timers (badge/alarms), tab-discard protection |
| `popup.html` / `popup.js` | Navy/gold popup: paste profile, Fill / Clear, status feedback |

MIT © 2026 Abu Samet Ibna Haque. Unofficial tool — not affiliated with
IVAC, the Indian High Commission, or any government body.
