// SPDX-License-Identifier: MIT
// IVAC Autofill Assistant — content script.
//
// Fills visible form fields from the profile JSON the user pasted into
// the popup (stored only in chrome.storage.local on this machine),
// highlights every filled field gold for review, and stops there.
// It NEVER clicks buttons, never submits a form, and never reads or
// types verification codes or payment details — those stay human.
// No network calls of any kind.

"use strict";

// Profile path -> label aliases as they appear on the official forms.
const FIELD_ALIASES = {
  "applicant.surname": ["Surname"],
  "applicant.given_name": ["Given Name", "Given name"],
  "applicant.gender": ["Gender"],
  "applicant.marital_status": ["Marital Status"],
  "applicant.date_of_birth": ["Date of Birth"],
  "applicant.place_of_birth": ["Place of Birth", "Town/City"],
  "applicant.country_of_birth": ["Country of Birth"],
  "applicant.citizenship_national_id": ["Citizenship", "National ID"],
  "applicant.nationality": ["Nationality"],
  "passport.passport_no": ["Passport No", "Passport Number"],
  "passport.issue_date": ["Date of Issue"],
  "passport.expiry_date": ["Date of Expiry"],
  "passport.place_of_issue": ["Place of Issue"],
  "contact.present_address": ["Present Address"],
  "contact.permanent_address": ["Permanent Address"],
  "contact.mobile": ["Mobile", "Mobile /Cell No"],
  "contact.email": ["Email", "Email Id", "Email address"],
  "family.father_name": ["Father's Name", "Father"],
  "family.mother_name": ["Mother's Name", "Mother"],
  "family.spouse_name": ["Spouse Name", "Spouse"],
  "visa.visa_type": ["Visa Type", "Type Of Visa"],
  "visa.expected_journey_date": ["Expected Date of Journey",
                                 "Expected Date of Arrival"],
  "visa.port_of_arrival": ["Port Of Arrival", "Port of Arrival"],
  "visa.port_of_exit": ["Port of Exit"],
  "profession.occupation": ["Present Occupation", "Occupation"],
  "profession.employer_name": ["Employer name", "Employer"],
  "stay.hotel_name": ["Place/Hotel Name", "Hotel Name"],
  "stay.hotel_address": ["Address of Place / Hotel", "Hotel Address"],
  "appointment.ivac_centre": ["IVAC Centre", "Indian Mission", "Centre"],
  "appointment.application_id": ["Application Id", "Web File Number"]
};

function getPath(profile, path) {
  return path.split(".").reduce(
    (node, key) => (node && typeof node === "object" ? node[key] : ""),
    profile) || "";
}

function labelTextFor(el) {
  const parts = [];
  if (el.id) {
    const label = document.querySelector(`label[for="${CSS.escape(el.id)}"]`);
    if (label) parts.push(label.textContent);
  }
  const wrap = el.closest("label");
  if (wrap) parts.push(wrap.textContent);
  parts.push(el.getAttribute("aria-label") || "");
  parts.push(el.name || "");
  parts.push(el.id || "");
  parts.push(el.placeholder || "");
  return parts.join(" ").toLowerCase();
}

function isFillable(el) {
  if (el.disabled || el.readOnly) return false;
  const type = (el.type || "").toLowerCase();
  // Never touch verification, password, payment or file fields.
  if (["password", "file", "hidden", "checkbox", "radio",
       "submit", "button", "image"].includes(type)) return false;
  const hint = labelTextFor(el);
  if (/(captcha|otp|one[- ]time|verification code|card|cvv|pin)/.test(hint)) {
    return false;
  }
  return true;
}

function setValue(el, value) {
  if (el.tagName === "SELECT") {
    const wanted = String(value).trim().toLowerCase();
    const option = [...el.options].find(
      (o) => o.text.trim().toLowerCase() === wanted ||
             o.value.trim().toLowerCase() === wanted ||
             o.text.trim().toLowerCase().includes(wanted));
    if (!option) return false;
    el.value = option.value;
  } else {
    el.value = value;
  }
  el.dispatchEvent(new Event("input", { bubbles: true }));
  el.dispatchEvent(new Event("change", { bubbles: true }));
  el.style.outline = "3px solid #C9A227";
  el.style.backgroundColor = "#fdf6dd";
  el.dataset.ivacFilled = "1";
  return true;
}

function fillFromProfile(profile) {
  const fields = [...document.querySelectorAll("input, select, textarea")]
    .filter(isFillable);
  let filled = 0;
  const missed = [];
  for (const [path, aliases] of Object.entries(FIELD_ALIASES)) {
    const value = getPath(profile, path);
    if (value === "" || value === null || value === undefined) continue;
    const target = fields.find((el) => {
      const hint = labelTextFor(el);
      return aliases.some((a) => hint.includes(a.toLowerCase()));
    });
    if (target && setValue(target, value)) filled += 1;
    else missed.push(path);
  }
  return { filled, missed };
}

function clearHighlights() {
  document.querySelectorAll("[data-ivac-filled]").forEach((el) => {
    el.style.outline = "";
    el.style.backgroundColor = "";
    delete el.dataset.ivacFilled;
  });
}

chrome.runtime.onMessage.addListener((message, _sender, sendResponse) => {
  if (message.type === "ivac-fill") {
    chrome.storage.local.get(["ivacProfile"], (stored) => {
      if (!stored.ivacProfile) {
        sendResponse({ ok: false, error: "No profile saved yet." });
        return;
      }
      const result = fillFromProfile(stored.ivacProfile);
      sendResponse({ ok: true, ...result });
    });
    return true; // async response
  }
  if (message.type === "ivac-clear") {
    clearHighlights();
    sendResponse({ ok: true });
  }
  return false;
});
