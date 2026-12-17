// SPDX-License-Identifier: MIT
// IVAC Autofill Assistant — popup logic.
// Saves the pasted profile JSON to chrome.storage.local (this browser
// only) and asks the content script to fill the current official form
// page. No network calls, no submission, ever.

"use strict";

const textarea = document.getElementById("profile");
const statusBox = document.getElementById("status");

function showStatus(kind, text) {
  statusBox.className = kind;
  statusBox.textContent = text;
}

chrome.storage.local.get(["ivacProfile"], (stored) => {
  if (stored.ivacProfile) {
    textarea.value = JSON.stringify(stored.ivacProfile, null, 2);
    showStatus("info", "Saved profile loaded. Open the official form " +
      "page, then press Fill this page.");
  }
});

document.getElementById("fill").addEventListener("click", async () => {
  let profile;
  try {
    profile = JSON.parse(textarea.value);
  } catch (error) {
    showStatus("err", "That is not valid JSON. Paste the contents of " +
      "your profile.json and try again.");
    return;
  }
  await chrome.storage.local.set({ ivacProfile: profile });
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  if (!tab || !tab.id) {
    showStatus("err", "No active tab found.");
    return;
  }
  try {
    const reply = await chrome.tabs.sendMessage(tab.id, { type: "ivac-fill" });
    if (reply && reply.ok) {
      const missed = reply.missed && reply.missed.length
        ? ` Not matched (fill by hand): ${reply.missed.join(", ")}.`
        : "";
      showStatus("ok", `Filled ${reply.filled} field(s), highlighted ` +
        `gold.${missed} Review everything, then continue yourself — ` +
        "verification code, payment and submit stay with you.");
    } else {
      showStatus("err", (reply && reply.error) ||
        "Could not fill this page. Is it the official registration or " +
        "IVAC appointment form?");
    }
  } catch (error) {
    showStatus("err", "Extension is not active on this page. Open " +
      "indianvisa-bangladesh.nic.in or appointment.ivacbd.com first.");
  }
});

document.getElementById("clear").addEventListener("click", async () => {
  textarea.value = "";
  await chrome.storage.local.remove(["ivacProfile"]);
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  if (tab && tab.id) {
    try {
      await chrome.tabs.sendMessage(tab.id, { type: "ivac-clear" });
    } catch (error) { /* page without content script: nothing to clear */ }
  }
  showStatus("info", "Saved profile removed from this browser and " +
    "highlights cleared.");
});

// --- Session Guard controls ------------------------------------------
// Toggles persist in chrome.storage.local; the content script and
// background worker read them. No network calls.

const guardStatus = document.getElementById("guard-status");
const guardToggles = {
  warnUnload: document.getElementById("guard-warn"),
  autosave: document.getElementById("guard-autosave"),
  singleTab: document.getElementById("guard-single-tab")
};
const protectToggle = document.getElementById("guard-protect-tab");

function guardSay(text) {
  guardStatus.textContent = text;
}

async function guardRefreshStatus() {
  const stored = await chrome.storage.local.get(
    ["ivacGuardSettings", "ivacGuardTimers", "ivacGuardConnection",
     "ivacGuardProtectTab"]);
  const settings = { warnUnload: true, autosave: true, singleTab: true,
    ...(stored.ivacGuardSettings || {}) };
  for (const [key, box] of Object.entries(guardToggles)) {
    box.checked = Boolean(settings[key]);
  }
  protectToggle.checked = Boolean(stored.ivacGuardProtectTab);
  const timers = (stored.ivacGuardTimers || [])
    .filter((t) => t.endsAt > Date.now());
  const connection = stored.ivacGuardConnection;
  const parts = [navigator.onLine ? "🟢 Online" : "🔴 Offline"];
  if (connection && !connection.online) {
    parts.push("connection dropped earlier — do not refresh mid-payment");
  }
  for (const timer of timers) {
    const minutes = Math.ceil((timer.endsAt - Date.now()) / 60000);
    parts.push(`⏰ ${timer.label}: ~${minutes} min left`);
  }
  guardSay(parts.join(" · "));
}

for (const [key, box] of Object.entries(guardToggles)) {
  box.addEventListener("change", async () => {
    const stored = await chrome.storage.local.get(["ivacGuardSettings"]);
    const settings = { warnUnload: true, autosave: true, singleTab: true,
      ...(stored.ivacGuardSettings || {}) };
    settings[key] = box.checked;
    await chrome.storage.local.set({ ivacGuardSettings: settings });
    guardSay("Session Guard setting saved.");
  });
}

protectToggle.addEventListener("change", async () => {
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  await chrome.storage.local.set(
    { ivacGuardProtectTab: protectToggle.checked });
  if (tab && tab.id) {
    await chrome.runtime.sendMessage({ type: "ivac-tab-protect",
      tabId: tab.id, protect: protectToggle.checked });
  }
  guardSay(protectToggle.checked
    ? "This tab is protected from Chrome discarding it. Keep it open " +
      "and in front during booking."
    : "Tab-discard protection off.");
});

document.getElementById("restore").addEventListener("click", async () => {
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  if (!tab || !tab.id) return;
  try {
    const reply = await chrome.tabs.sendMessage(
      tab.id, { type: "ivac-guard-restore" });
    guardSay(reply && reply.ok
      ? `Restored ${reply.restored} saved entr` +
        `${reply.restored === 1 ? "y" : "ies"}, highlighted gold. ` +
        "Review everything before continuing."
      : (reply && reply.error) || "Nothing to restore on this page.");
  } catch (error) {
    guardSay("Open the official form page first, then restore.");
  }
});

document.getElementById("timer-start").addEventListener("click", async () => {
  const [minutes, label] =
    document.getElementById("timer-preset").value.split("|");
  const reply = await chrome.runtime.sendMessage(
    { type: "ivac-timer-start", minutes: Number(minutes), label });
  guardSay(reply && reply.ok
    ? `⏰ ${label} timer started (${minutes} min). Alerts at 5 / 2 / 1 ` +
      "minutes — watch the badge and page banner."
    : "Could not start the timer.");
  guardRefreshStatus();
});

document.getElementById("timer-clear").addEventListener("click", async () => {
  await chrome.runtime.sendMessage({ type: "ivac-timer-clear" });
  guardSay("Timers cleared.");
  guardRefreshStatus();
});

guardRefreshStatus();
