// SPDX-License-Identifier: MIT
// IVAC Session Guard — background service worker.
//
// Two jobs, both local:
//   1. Session timers: user-started countdowns for the slot-hold and
//      payment deadlines, with toolbar-badge alerts at 5, 2 and 1
//      minutes remaining (chrome.alarms, so they fire even when the
//      popup is closed).
//   2. Tab-discard protection: when the user toggles it on, mark the
//      booking tab autoDiscardable=false so Chrome does not unload
//      it under memory pressure mid-booking.
//
// It makes no network calls, never touches session tokens, never
// pings the server, and never simulates activity. Timers only remind
// the human; nothing is clicked or submitted.

"use strict";

const TIMERS_KEY = "ivacGuardTimers";
const ALERT_KEY = "ivacGuardTimerAlert";
const ALERT_AT_MINUTES = [5, 2, 1];

async function loadTimers() {
  const stored = await chrome.storage.local.get([TIMERS_KEY]);
  return stored[TIMERS_KEY] || [];
}

async function saveTimers(timers) {
  await chrome.storage.local.set({ [TIMERS_KEY]: timers });
}

function badge(text, color) {
  chrome.action.setBadgeText({ text });
  chrome.action.setBadgeBackgroundColor({ color });
}

async function refreshBadge() {
  const now = Date.now();
  const timers = (await loadTimers()).filter((t) => t.endsAt > now);
  if (!timers.length) {
    badge("", "#0A1F44");
    return;
  }
  const soonest = timers.reduce((a, b) => (a.endsAt < b.endsAt ? a : b));
  const minutes = Math.ceil((soonest.endsAt - now) / 60000);
  badge(`${minutes}m`, minutes <= 2 ? "#b91c1c" : "#C9A227");
}

async function scheduleTimer(timer) {
  for (const minutes of ALERT_AT_MINUTES) {
    const when = timer.endsAt - minutes * 60000;
    if (when > Date.now()) {
      chrome.alarms.create(`ivac-timer:${timer.id}:${minutes}`, { when });
    }
  }
  chrome.alarms.create(`ivac-timer:${timer.id}:0`, { when: timer.endsAt });
  chrome.alarms.create("ivac-badge-tick", { periodInMinutes: 1 });
}

chrome.alarms.onAlarm.addListener(async (alarm) => {
  if (alarm.name === "ivac-badge-tick") {
    await refreshBadge();
    return;
  }
  const match = alarm.name.match(/^ivac-timer:([^:]+):(\d+)$/);
  if (!match) return;
  const [, id, minutesText] = match;
  const minutes = Number(minutesText);
  const timers = await loadTimers();
  const timer = timers.find((t) => t.id === id);
  const label = timer ? timer.label : "Session timer";
  const message = minutes === 0
    ? "deadline reached — finish now or the slot may be released."
    : `${minutes} minute${minutes === 1 ? "" : "s"} left.`;
  // The content script shows this as an in-page banner; the popup
  // reads it too. Local storage only — nothing leaves the machine.
  await chrome.storage.local.set({
    [ALERT_KEY]: { label, message, minutes, at: Date.now() }
  });
  badge(minutes === 0 ? "0m" : `${minutes}m`,
        minutes <= 2 ? "#b91c1c" : "#C9A227");
  if (minutes === 0) {
    await saveTimers(timers.filter((t) => t.id !== id));
  }
});

chrome.runtime.onMessage.addListener((message, _sender, sendResponse) => {
  (async () => {
    if (message.type === "ivac-timer-start") {
      const minutes = Math.max(1, Math.min(120,
        Number(message.minutes) || 15));
      const timer = {
        id: `t-${Date.now().toString(36)}`,
        label: String(message.label || "Session timer").slice(0, 60),
        endsAt: Date.now() + minutes * 60000
      };
      const timers = await loadTimers();
      timers.push(timer);
      await saveTimers(timers);
      await scheduleTimer(timer);
      await refreshBadge();
      sendResponse({ ok: true, timer });
    } else if (message.type === "ivac-timer-clear") {
      const timers = await loadTimers();
      for (const timer of timers) {
        for (const minutes of [...ALERT_AT_MINUTES, 0]) {
          chrome.alarms.clear(`ivac-timer:${timer.id}:${minutes}`);
        }
      }
      await saveTimers([]);
      badge("", "#0A1F44");
      sendResponse({ ok: true });
    } else if (message.type === "ivac-tab-protect") {
      // Keep Chrome from discarding (unloading) the booking tab.
      // User-toggleable from the popup; affects only the tab the
      // user is looking at, and is released when toggled off.
      if (message.tabId) {
        await chrome.tabs.update(message.tabId,
          { autoDiscardable: !message.protect });
      }
      sendResponse({ ok: true, protect: Boolean(message.protect) });
    } else {
      sendResponse({ ok: false });
    }
  })();
  return true; // async response
});
