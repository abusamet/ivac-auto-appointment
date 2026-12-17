// SPDX-License-Identifier: MIT
// IVAC Session Guard — content script (runs only on the two official
// domains declared in manifest.json).
//
// Peak-time reality: thousands of applicants hit the IVAC server at
// once, pages hang, and a refresh, a second tab, or a dropped
// connection can invalidate the booking session/token. This guard
// helps you keep the session you already have, in this same tab:
//
//   * warns before an accidental refresh / navigation away
//   * autosaves non-sensitive form entries locally and offers
//     one-click restore after a reload or crash
//   * warns if the appointment site is open in another tab
//     (duplicate sessions can invalidate the token)
//   * shows slot-hold / payment countdown alerts (5 / 2 / 1 minutes)
//   * shows online/offline status with "do not refresh" guidance
//
// Hard boundary — it NEVER: extracts, copies or reuses session
// tokens; pings or keep-alives the server; simulates clicks or
// keystrokes to evade timeouts; farms multiple tabs/sessions; or
// reads/types CAPTCHA, OTP, password or payment fields.
// No network calls of any kind. Everything stays in
// chrome.storage.local on this machine.

"use strict";

const GUARD_SETTINGS_KEY = "ivacGuardSettings";
const GUARD_DRAFT_KEY = "ivacGuardDraft";
const GUARD_HEARTBEAT_KEY = "ivacGuardTabHeartbeats";
const GUARD_ALERT_KEY = "ivacGuardTimerAlert";
const GUARD_CONNECTION_KEY = "ivacGuardConnection";

const GUARD_DEFAULTS = {
  warnUnload: true,
  autosave: true,
  singleTab: true
};

// Field types that are never autosaved or restored.
const GUARD_EXCLUDED_TYPES = ["password", "file", "hidden", "checkbox",
  "radio", "submit", "button", "image", "reset"];

// Label/name/id/autocomplete hints that mark a field as sensitive:
// passwords, one-time codes, CAPTCHA, and every payment instrument.
const GUARD_SENSITIVE_HINT =
  /(captcha|otp|one[- ]time|verification|password|passwd|card|cvv|cvc|pin|payment|bkash|nagad|rocket|bank|account[- ]?no|secret|token)/i;

let guardSettings = { ...GUARD_DEFAULTS };
let guardDirty = false;

// --- settings -------------------------------------------------------

function guardLoadSettings() {
  chrome.storage.local.get([GUARD_SETTINGS_KEY], (stored) => {
    guardSettings = { ...GUARD_DEFAULTS, ...(stored[GUARD_SETTINGS_KEY] || {}) };
  });
}
guardLoadSettings();
chrome.storage.onChanged.addListener((changes, area) => {
  if (area !== "local") return;
  if (changes[GUARD_SETTINGS_KEY]) {
    guardSettings = { ...GUARD_DEFAULTS,
      ...(changes[GUARD_SETTINGS_KEY].newValue || {}) };
  }
  if (changes[GUARD_ALERT_KEY] && changes[GUARD_ALERT_KEY].newValue) {
    const alert = changes[GUARD_ALERT_KEY].newValue;
    guardBanner(`⏰ ${alert.label}: ${alert.message}`, "#7f1d1d");
  }
});

// --- small in-page banner (guidance only, never clicks for you) ------

let guardBannerEl = null;
function guardBanner(text, background) {
  if (!guardBannerEl) {
    guardBannerEl = document.createElement("div");
    guardBannerEl.id = "ivac-session-guard-banner";
    guardBannerEl.style.cssText =
      "position:fixed;top:0;left:0;right:0;z-index:2147483647;" +
      "color:#fff;font:600 13px/1.45 system-ui,sans-serif;" +
      "padding:9px 14px;text-align:center;box-shadow:0 2px 10px rgba(0,0,0,.35)";
    document.documentElement.appendChild(guardBannerEl);
  }
  guardBannerEl.style.background = background || "#0A1F44";
  guardBannerEl.textContent = text;
}
function guardHideBanner() {
  if (guardBannerEl) guardBannerEl.remove();
  guardBannerEl = null;
}

// --- (a) refresh / navigation-away warning --------------------------

window.addEventListener("beforeunload", (event) => {
  if (!guardSettings.warnUnload || !guardDirty) return;
  // Ask the browser to show its "Leave site?" prompt. Refreshing or
  // navigating away mid-booking can lose the session/token.
  event.preventDefault();
  event.returnValue = "";
});

// --- (b) autosave + one-click restore of non-sensitive entries ------

function guardFieldHint(el) {
  const parts = [el.name || "", el.id || "", el.placeholder || "",
    el.getAttribute("aria-label") || "",
    el.getAttribute("autocomplete") || ""];
  if (el.id) {
    const label = document.querySelector(`label[for="${CSS.escape(el.id)}"]`);
    if (label) parts.push(label.textContent);
  }
  const wrap = el.closest("label");
  if (wrap) parts.push(wrap.textContent);
  return parts.join(" ");
}

function guardIsSensitive(el) {
  const type = (el.type || "").toLowerCase();
  if (GUARD_EXCLUDED_TYPES.includes(type)) return true;
  const autocomplete = (el.getAttribute("autocomplete") || "").toLowerCase();
  if (autocomplete.startsWith("cc-") ||
      autocomplete === "one-time-code" ||
      autocomplete.includes("password")) return true;
  return GUARD_SENSITIVE_HINT.test(guardFieldHint(el));
}

function guardFieldKey(el, index) {
  return el.name || el.id || `field-${index}`;
}

function guardCollectDraft() {
  const values = {};
  document.querySelectorAll("input, select, textarea").forEach((el, i) => {
    if (guardIsSensitive(el)) return;
    const value = (el.value || "").trim();
    if (value) values[guardFieldKey(el, i)] = value;
  });
  return values;
}

function guardAutosave() {
  if (!guardSettings.autosave) return;
  const values = guardCollectDraft();
  guardDirty = Object.keys(values).length > 0;
  if (!guardDirty) return;
  chrome.storage.local.set({
    [GUARD_DRAFT_KEY]: {
      origin: location.origin,
      path: location.pathname,
      savedAt: Date.now(),
      values
    }
  });
}
setInterval(guardAutosave, 4000);
document.addEventListener("input", () => { guardDirty = true; }, true);

function guardRestoreDraft(draft) {
  let restored = 0;
  document.querySelectorAll("input, select, textarea").forEach((el, i) => {
    if (guardIsSensitive(el)) return;
    const value = draft.values[guardFieldKey(el, i)];
    if (!value) return;
    el.value = value;
    el.dispatchEvent(new Event("input", { bubbles: true }));
    el.dispatchEvent(new Event("change", { bubbles: true }));
    el.style.outline = "3px solid #C9A227";
    el.style.backgroundColor = "#fdf6dd";
    restored += 1;
  });
  return restored;
}

function guardOfferRestore() {
  chrome.storage.local.get([GUARD_DRAFT_KEY], (stored) => {
    const draft = stored[GUARD_DRAFT_KEY];
    if (!draft || draft.origin !== location.origin ||
        draft.path !== location.pathname) return;
    const count = Object.keys(draft.values || {}).length;
    if (!count) return;
    guardBanner(
      `Session Guard: ${count} saved entr${count === 1 ? "y" : "ies"} ` +
      "from before the reload. Click the extension icon and press " +
      "\"Restore saved entries\" to put them back — then review " +
      "everything before continuing.", "#0A1F44");
  });
}

// --- (c) single-tab guard (local heartbeat only) ---------------------

const guardTabId = (() => {
  let id = sessionStorage.getItem("ivacGuardTabId");
  if (!id) {
    id = `tab-${Math.random().toString(36).slice(2, 10)}`;
    sessionStorage.setItem("ivacGuardTabId", id);
  }
  return id;
})();

function guardHeartbeat() {
  if (!guardSettings.singleTab) return;
  chrome.storage.local.get([GUARD_HEARTBEAT_KEY], (stored) => {
    const now = Date.now();
    const beats = stored[GUARD_HEARTBEAT_KEY] || {};
    beats[guardTabId] = { at: now, origin: location.origin };
    for (const [id, beat] of Object.entries(beats)) {
      if (now - beat.at > 15000) delete beats[id]; // stale tab, prune
    }
    chrome.storage.local.set({ [GUARD_HEARTBEAT_KEY]: beats });
    const others = Object.entries(beats).filter(
      ([id, beat]) => id !== guardTabId && beat.origin === location.origin);
    if (others.length > 0) {
      guardBanner(
        "⚠️ Session Guard: this site is open in another tab too. " +
        "Duplicate sessions can invalidate your booking token — " +
        "close the other tab(s) and keep booking in this one tab only.",
        "#7f1d1d");
    }
  });
}
setInterval(guardHeartbeat, 5000);
guardHeartbeat();
window.addEventListener("pagehide", () => {
  chrome.storage.local.get([GUARD_HEARTBEAT_KEY], (stored) => {
    const beats = stored[GUARD_HEARTBEAT_KEY] || {};
    delete beats[guardTabId];
    chrome.storage.local.set({ [GUARD_HEARTBEAT_KEY]: beats });
  });
});

// --- (e) connection status ------------------------------------------

function guardConnection(online) {
  chrome.storage.local.set({
    [GUARD_CONNECTION_KEY]: { online, at: Date.now() }
  });
  if (!online) {
    guardBanner(
      "🔌 You are offline. Do NOT refresh this tab — wait for the " +
      "connection to return. Refreshing during payment can lose the " +
      "session and leave the payment state unknown.", "#7f1d1d");
  } else {
    guardBanner(
      "✅ Back online. If a payment was in progress, check the " +
      "payment status on the portal before paying again — never " +
      "submit a second payment blindly.", "#14532d");
    setTimeout(guardHideBanner, 12000);
  }
}
window.addEventListener("offline", () => guardConnection(false));
window.addEventListener("online", () => guardConnection(true));

// --- popup messages ---------------------------------------------------

chrome.runtime.onMessage.addListener((message, _sender, sendResponse) => {
  if (message.type === "ivac-guard-restore") {
    chrome.storage.local.get([GUARD_DRAFT_KEY], (stored) => {
      const draft = stored[GUARD_DRAFT_KEY];
      if (!draft || draft.origin !== location.origin) {
        sendResponse({ ok: false,
          error: "No saved entries for this site yet." });
        return;
      }
      const restored = guardRestoreDraft(draft);
      sendResponse({ ok: true, restored });
    });
    return true; // async response
  }
  if (message.type === "ivac-guard-status") {
    sendResponse({ ok: true, dirty: guardDirty,
      online: navigator.onLine, settings: guardSettings });
  }
  return false;
});

guardOfferRestore();
