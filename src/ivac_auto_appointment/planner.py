# SPDX-License-Identifier: MIT
"""Form-fill planner shared by humans and the optional browser autofill.

The plan is an ordered checklist of sections and fields with the English
label aliases commonly shown on visa application forms. A human can work
through it manually; the Playwright module uses the same aliases for
label-matching heuristics.
"""

from __future__ import annotations

import json
from typing import Any

from .profile import Profile, get_path

# path -> (primary label, [aliases])
FIELD_LABELS: dict[str, tuple[str, list[str]]] = {
    "appointment.application_id": ("Application ID", ["Web File Number", "Application Id"]),
    "appointment.ivac_centre": ("IVAC Centre", ["IVAC Center", "Centre", "Center"]),
    "applicant.surname": ("Surname", ["Last Name", "Family Name"]),
    "applicant.given_name": ("Given Name", ["First Name", "Given Names"]),
    "applicant.gender": ("Gender", ["Sex"]),
    "applicant.marital_status": ("Marital Status", []),
    "applicant.date_of_birth": ("Date of Birth", ["DOB", "Birth Date"]),
    "applicant.religion": ("Religion", []),
    "applicant.place_of_birth": ("Place of Birth", ["Birth Place"]),
    "applicant.country_of_birth": ("Country of Birth", []),
    "applicant.citizenship_national_id": ("Citizenship/National ID No", ["National ID", "NID"]),
    "applicant.education": ("Educational Qualification", ["Education"]),
    "applicant.visible_marks": ("Visible Identification Marks", ["Visible Marks"]),
    "applicant.nationality": ("Nationality", []),
    "passport.passport_no": ("Passport No", ["Passport Number"]),
    "passport.issue_date": ("Date of Issue", ["Issue Date"]),
    "passport.expiry_date": ("Date of Expiry", ["Expiry Date"]),
    "passport.place_of_issue": ("Place of Issue", []),
    "contact.present_address": ("Present Address", ["Current Address"]),
    "contact.permanent_address": ("Permanent Address", []),
    "contact.phone": ("Phone No", ["Phone", "Telephone"]),
    "contact.mobile": ("Mobile No", ["Mobile", "Mobile Number"]),
    "contact.email": ("Email Address", ["Email"]),
    "family.father_name": ("Father's Name", ["Father Name"]),
    "family.mother_name": ("Mother's Name", ["Mother Name"]),
    "family.spouse_name": ("Spouse's Name", ["Spouse Name"]),
    "visa.visa_type": ("Type of Visa", ["Visa Type"]),
    "visa.entries": ("No. of Entries", ["Entries"]),
    "visa.period_months": ("Period of Visa (months)", ["Visa Period"]),
    "visa.expected_journey_date": ("Expected Date of Journey", ["Journey Date"]),
    "visa.port_of_arrival": ("Port of Arrival in India", ["Port of Arrival"]),
    "visa.port_of_exit": ("Port of Exit from India", ["Port of Exit"]),
    "visa.places_to_visit": ("Places to be Visited", ["Places to Visit"]),
    "visa.purpose": ("Purpose of Visit", ["Purpose"]),
    "profession.occupation": ("Present Occupation", ["Occupation"]),
    "profession.designation": ("Designation", []),
    "profession.employer_name": ("Employer Name", ["Name of Employer"]),
    "profession.employer_address": ("Employer Address", []),
    "profession.employer_phone": ("Employer Phone", []),
    "stay.hotel_name": ("Name of Hotel/Place of Stay", ["Hotel Name", "Place of Stay"]),
    "stay.hotel_address": ("Address of Hotel/Place of Stay", ["Hotel Address"]),
    "stay.state": ("State", []),
    "stay.hotel_phone": ("Hotel Phone", []),
    "references.india_reference.name": ("Reference Name in India", ["India Reference Name"]),
    "references.india_reference.address": ("Reference Address in India", []),
    "references.india_reference.phone": ("Reference Phone in India", []),
    "references.bangladesh_reference.name": ("Reference Name in Bangladesh", []),
    "references.bangladesh_reference.address": ("Reference Address in Bangladesh", []),
    "references.bangladesh_reference.phone": ("Reference Phone in Bangladesh", []),
    "appointment.appointment_date_preference": ("Appointment Date", ["Preferred Date"]),
    "family.father_nationality": ("Father's Nationality", []),
    "family.father_place_of_birth": ("Father's Place of Birth", []),
    "family.mother_nationality": ("Mother's Nationality", []),
    "family.mother_place_of_birth": ("Mother's Place of Birth", []),
    "family.spouse_nationality": ("Spouse's Nationality", []),
    "family.spouse_place_of_birth": ("Spouse's Place of Birth", []),
    "previous_visits.visited_india": ("Have you ever visited India before?", ["Visited India Before"]),
    "previous_visits.cities": ("Cities in India Visited", ["Cities Visited"]),
    "previous_visits.previous_visa_type": ("Type of Previous Visa", ["Previous Visa Type"]),
    "previous_visits.previous_visa_number": ("Previous Visa Number", ["Visa Number"]),
    "previous_visits.previous_visa_issue_place": ("Place of Issue of Previous Visa", []),
    "previous_visits.previous_visa_issue_date": ("Date of Issue of Previous Visa", []),
    "previous_visits.countries_visited_10y": ("Countries Visited in Last 10 Years", []),
    "previous_visits.refused_before": ("Has visa ever been refused?", ["Visa Refused Before"]),
    "passport.other_passport_held": ("Any other passport held?", ["Other Passport Held"]),
    "profession.armed_forces": ("Armed Forces / Police / Security", ["Armed Forces"]),
    "family.grandparents_pakistan_national": ("Grandparents Pakistan nationals?", []),
}

IVAC_SECTIONS: list[tuple[str, str, list[str], str]] = [
    ("registration", "Registration / Application ID",
     ["appointment.application_id", "appointment.ivac_centre"],
     "Human checkpoint: solve any CAPTCHA yourself; never share OTPs."),
    ("personal", "Personal details",
     ["applicant.surname", "applicant.given_name", "applicant.gender",
      "applicant.marital_status", "applicant.date_of_birth", "applicant.religion",
      "applicant.place_of_birth", "applicant.country_of_birth",
      "applicant.citizenship_national_id", "applicant.education",
      "applicant.visible_marks", "applicant.nationality"], ""),
    ("passport", "Passport details",
     ["passport.passport_no", "passport.issue_date", "passport.expiry_date",
      "passport.place_of_issue"], ""),
    ("contact", "Contact details",
     ["contact.present_address", "contact.permanent_address", "contact.phone",
      "contact.mobile", "contact.email"], ""),
    ("family", "Family details",
     ["family.father_name", "family.mother_name", "family.spouse_name"], ""),
    ("visa", "Visa sought",
     ["visa.visa_type", "visa.entries", "visa.period_months",
      "visa.expected_journey_date", "visa.port_of_arrival", "visa.port_of_exit",
      "visa.places_to_visit", "visa.purpose"], ""),
    ("profession", "Profession",
     ["profession.occupation", "profession.designation", "profession.employer_name",
      "profession.employer_address", "profession.employer_phone"], ""),
    ("stay", "Place of stay in India",
     ["stay.hotel_name", "stay.hotel_address", "stay.state", "stay.hotel_phone"], ""),
    ("references", "References",
     ["references.india_reference.name", "references.india_reference.address",
      "references.india_reference.phone", "references.bangladesh_reference.name",
      "references.bangladesh_reference.address",
      "references.bangladesh_reference.phone"], ""),
    ("appointment", "Appointment",
     ["appointment.ivac_centre", "appointment.appointment_date_preference"],
     "Human checkpoint: confirm slot, payment and final submit yourself."),
]


REGISTRATION_SECTIONS: list[tuple[str, str, list[str], str]] = [
    ("registration-start", "Registration start",
     ["applicant.nationality", "visa.visa_type", "appointment.ivac_centre"],
     "Human checkpoint: solve any CAPTCHA yourself; never share OTPs."),
    ("personal", "Personal details",
     ["applicant.surname", "applicant.given_name", "applicant.gender",
      "applicant.marital_status", "applicant.date_of_birth", "applicant.religion",
      "applicant.place_of_birth", "applicant.country_of_birth",
      "applicant.citizenship_national_id", "applicant.education",
      "applicant.visible_marks", "applicant.nationality"], ""),
    ("passport", "Passport details",
     ["passport.passport_no", "passport.issue_date", "passport.expiry_date",
      "passport.place_of_issue", "passport.other_passport_held"], ""),
    ("contact", "Contact details",
     ["contact.present_address", "contact.permanent_address", "contact.phone",
      "contact.mobile", "contact.email"], ""),
    ("family", "Family details",
     ["family.father_name", "family.father_nationality",
      "family.father_place_of_birth", "family.mother_name",
      "family.mother_nationality", "family.mother_place_of_birth",
      "family.spouse_name", "family.spouse_nationality",
      "family.spouse_place_of_birth", "family.grandparents_pakistan_national"], ""),
    ("visa", "Visa sought",
     ["visa.visa_type", "visa.entries", "visa.period_months",
      "visa.expected_journey_date", "visa.port_of_arrival", "visa.port_of_exit",
      "visa.places_to_visit", "visa.purpose"], ""),
    ("previous-visits", "Previous visits",
     ["previous_visits.visited_india", "previous_visits.cities",
      "previous_visits.previous_visa_type", "previous_visits.previous_visa_number",
      "previous_visits.previous_visa_issue_place",
      "previous_visits.previous_visa_issue_date",
      "previous_visits.countries_visited_10y",
      "previous_visits.refused_before"], ""),
    ("profession", "Profession",
     ["profession.occupation", "profession.designation", "profession.employer_name",
      "profession.employer_address", "profession.employer_phone",
      "profession.armed_forces"], ""),
    ("stay", "Place of stay in India",
     ["stay.hotel_name", "stay.hotel_address", "stay.state", "stay.hotel_phone"], ""),
    ("references", "References",
     ["references.india_reference.name", "references.india_reference.address",
      "references.india_reference.phone", "references.bangladesh_reference.name",
      "references.bangladesh_reference.address",
      "references.bangladesh_reference.phone"], ""),
    ("review-submit", "Review and submit",
     ["appointment.application_id"],
     "Human checkpoint: review every field, solve CAPTCHA, and submit "
     "yourself. Save the generated Application ID (web file number) — "
     "you need it for the IVAC appointment step."),
]

TARGETS = {
    "ivac-appointment": IVAC_SECTIONS,
    "visa-registration": REGISTRATION_SECTIONS,
}

TARGET_URLS = {
    "ivac-appointment": "https://appointment.ivacbd.com/",
    "visa-registration": "https://indianvisa-bangladesh.nic.in/visa/Registration",
}

# Backwards-compatible alias
SECTIONS = IVAC_SECTIONS


def build_fill_plan(profile: Profile, target: str = "ivac-appointment") -> list[dict[str, Any]]:
    if target not in TARGETS:
        raise ValueError(
            f"unknown target {target!r}; choose from {sorted(TARGETS)}")
    plan: list[dict[str, Any]] = []
    for order, (section_id, title, paths, checkpoint) in enumerate(TARGETS[target], start=1):
        fields = []
        for path in paths:
            label, aliases = FIELD_LABELS.get(path, (path, []))
            value = get_path(profile, path)
            text = "" if value is None else str(value)
            fields.append({
                "field": path,
                "label": label,
                "aliases": aliases,
                "value": text,
                "present": bool(text.strip()) or isinstance(value, bool),
            })
        plan.append({
            "order": order,
            "section": section_id,
            "title": title,
            "human_checkpoint": checkpoint,
            "fields": fields,
        })
    return plan


def plan_to_json(plan: list[dict[str, Any]]) -> str:
    return json.dumps(plan, indent=2, ensure_ascii=False)


def plan_to_markdown(plan: list[dict[str, Any]], redact: bool = True,
                     title: str = "IVAC form-fill checklist") -> str:
    from .store import mask_value

    lines = [f"# {title}", ""]
    for step in plan:
        lines.append(f"## {step['order']}. {step['title']}")
        if step["human_checkpoint"]:
            lines.append(f"> ⚠️ {step['human_checkpoint']}")
        for f in step["fields"]:
            mark = "x" if f["present"] else " "
            value = f["value"]
            if redact and value and any(
                key in f["field"] for key in ("passport_no", "national_id", "mobile", "phone", "email", "application_id")
            ):
                value = mask_value(value)
            suffix = f" — `{value}`" if value else " — _(missing)_"
            lines.append(f"- [{mark}] {f['label']}{suffix}")
        lines.append("")
    return "\n".join(lines)
