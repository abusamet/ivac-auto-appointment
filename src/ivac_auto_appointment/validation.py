# SPDX-License-Identifier: MIT
"""Profile validation with English + Bangla explanations."""

from __future__ import annotations

import re
from datetime import date
from typing import Any

from .profile import Profile, get_path

BD_MOBILE_RE = re.compile(r"^(?:\+880|880|0)1[3-9]\d{8}$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PASSPORT_RE = re.compile(r"^[A-Z0-9]{8,9}$")
APPLICATION_ID_RE = re.compile(r"^BGD[A-Z0-9]{6,}$")

# (path, English label, Bangla label)
REQUIRED_FIELDS: list[tuple[str, str, str]] = [
    ("applicant.surname", "Surname", "পদবি (Surname)"),
    ("applicant.given_name", "Given name", "নামের প্রথম অংশ (Given name)"),
    ("applicant.gender", "Gender", "লিঙ্গ"),
    ("applicant.marital_status", "Marital status", "বৈবাহিক অবস্থা"),
    ("applicant.date_of_birth", "Date of birth", "জন্ম তারিখ"),
    ("applicant.place_of_birth", "Place of birth", "জন্মস্থান"),
    ("applicant.country_of_birth", "Country of birth", "জন্মের দেশ"),
    ("applicant.citizenship_national_id", "Citizenship / National ID", "জাতীয় পরিচয়পত্র নম্বর"),
    ("applicant.nationality", "Nationality", "জাতীয়তা"),
    ("passport.passport_no", "Passport number", "পাসপোর্ট নম্বর"),
    ("passport.issue_date", "Passport issue date", "পাসপোর্ট ইস্যুর তারিখ"),
    ("passport.expiry_date", "Passport expiry date", "পাসপোর্টের মেয়াদ শেষের তারিখ"),
    ("passport.place_of_issue", "Passport place of issue", "পাসপোর্ট ইস্যুর স্থান"),
    ("contact.present_address", "Present address", "বর্তমান ঠিকানা"),
    ("contact.permanent_address", "Permanent address", "স্থায়ী ঠিকানা"),
    ("contact.mobile", "Mobile number", "মোবাইল নম্বর"),
    ("contact.email", "Email", "ইমেইল"),
    ("family.father_name", "Father's name", "পিতার নাম"),
    ("family.mother_name", "Mother's name", "মাতার নাম"),
    ("visa.visa_type", "Visa type", "ভিসার ধরন"),
    ("visa.entries", "Entries (single/double/multiple)", "এন্ট্রি (সিঙ্গেল/ডাবল/মাল্টিপল)"),
    ("visa.expected_journey_date", "Expected journey date", "সম্ভাব্য ভ্রমণের তারিখ"),
    ("visa.port_of_arrival", "Port of arrival in India", "ভারতে প্রবেশের বন্দর"),
    ("profession.occupation", "Occupation", "পেশা"),
    ("stay.hotel_name", "Hotel / place of stay name", "হোটেল / অবস্থানের নাম"),
    ("stay.hotel_address", "Hotel / place of stay address", "হোটেল / অবস্থানের ঠিকানা"),
    ("references.india_reference.name", "Reference in India (name)", "ভারতে রেফারেন্স (নাম)"),
    ("references.bangladesh_reference.name", "Reference in Bangladesh (name)", "বাংলাদেশে রেফারেন্স (নাম)"),
    ("appointment.ivac_centre", "IVAC centre", "IVAC সেন্টার"),
]


def _parse_date(value: str) -> date | None:
    try:
        return date.fromisoformat(str(value).strip())
    except (ValueError, TypeError):
        return None


def _issue(path: str, en: str, bn: str) -> dict[str, str]:
    return {"field": path, "en": en, "bn": bn}


def validate_profile(profile: Profile, today: date | None = None) -> dict[str, Any]:
    """Validate a profile; return score, missing, invalid and warnings."""
    today = today or date.today()
    missing: list[dict[str, str]] = []
    invalid: list[dict[str, str]] = []
    warnings: list[dict[str, str]] = []

    required = list(REQUIRED_FIELDS)
    if str(profile.applicant.marital_status).strip().lower() == "married":
        required.append(("family.spouse_name", "Spouse name", "স্বামী/স্ত্রীর নাম"))
    if profile.previous_visits.visited_india:
        required.append(
            ("previous_visits.previous_visa_number", "Previous visa number", "আগের ভিসার নম্বর")
        )

    present = 0
    for path, en, bn in required:
        value = get_path(profile, path)
        if value is None or (isinstance(value, str) and not value.strip()):
            missing.append(_issue(path, f"Missing: {en}", f"দেওয়া হয়নি: {bn}"))
        else:
            present += 1

    dob = _parse_date(profile.applicant.date_of_birth)
    if profile.applicant.date_of_birth and dob is None:
        invalid.append(_issue("applicant.date_of_birth",
                              "Date of birth must be YYYY-MM-DD",
                              "জন্ম তারিখ YYYY-MM-DD ফরম্যাটে হতে হবে"))
    elif dob and dob >= today:
        invalid.append(_issue("applicant.date_of_birth",
                              "Date of birth must be in the past",
                              "জন্ম তারিখ অতীতে হতে হবে"))

    journey = _parse_date(profile.visa.expected_journey_date)
    if profile.visa.expected_journey_date and journey is None:
        invalid.append(_issue("visa.expected_journey_date",
                              "Journey date must be YYYY-MM-DD",
                              "ভ্রমণের তারিখ YYYY-MM-DD ফরম্যাটে হতে হবে"))
    elif journey and journey < today:
        warnings.append(_issue("visa.expected_journey_date",
                               "Expected journey date is in the past",
                               "সম্ভাব্য ভ্রমণের তারিখ অতীতে আছে"))

    expiry = _parse_date(profile.passport.expiry_date)
    issue = _parse_date(profile.passport.issue_date)
    if profile.passport.expiry_date and expiry is None:
        invalid.append(_issue("passport.expiry_date",
                              "Passport expiry must be YYYY-MM-DD",
                              "পাসপোর্টের মেয়াদ YYYY-MM-DD ফরম্যাটে হতে হবে"))
    if expiry and journey and expiry <= journey:
        invalid.append(_issue("passport.expiry_date",
                              "Passport expires on/before the journey date",
                              "ভ্রমণের তারিখের আগেই পাসপোর্টের মেয়াদ শেষ"))
    if issue and expiry and issue >= expiry:
        invalid.append(_issue("passport.issue_date",
                              "Passport issue date must be before expiry",
                              "ইস্যুর তারিখ মেয়াদ শেষের আগে হতে হবে"))

    for path, label_en, label_bn in [
        ("contact.mobile", "Mobile", "মোবাইল"),
        ("contact.phone", "Phone", "ফোন"),
    ]:
        value = str(get_path(profile, path) or "").replace(" ", "").replace("-", "")
        if value and not BD_MOBILE_RE.match(value):
            invalid.append(_issue(path,
                                  f"{label_en} is not a valid Bangladesh mobile (01XXXXXXXXX)",
                                  f"{label_bn} নম্বর সঠিক বাংলাদেশি মোবাইল নয় (01XXXXXXXXX)"))

    email = str(profile.contact.email or "").strip()
    if email and not EMAIL_RE.match(email):
        invalid.append(_issue("contact.email", "Email format looks invalid",
                              "ইমেইলের ফরম্যাট সঠিক মনে হচ্ছে না"))

    passport_no = str(profile.passport.passport_no or "").strip().upper()
    if passport_no and not PASSPORT_RE.match(passport_no):
        invalid.append(_issue("passport.passport_no",
                              "Passport number should be 8-9 alphanumeric characters",
                              "পাসপোর্ট নম্বর ৮-৯ অক্ষরের আলফানিউমেরিক হওয়া উচিত"))

    app_id = str(profile.appointment.application_id or "").strip().upper()
    if app_id and not APPLICATION_ID_RE.match(app_id):
        invalid.append(_issue("appointment.application_id",
                              "Application ID should look like BGD followed by letters/digits",
                              "Application ID BGD দিয়ে শুরু হওয়া উচিত"))

    months = profile.visa.period_months
    if months is not None and (not isinstance(months, int) or months <= 0):
        invalid.append(_issue("visa.period_months",
                              "Visa period must be a positive number of months",
                              "ভিসার মেয়াদ ধনাত্মক মাসের সংখ্যা হতে হবে"))

    if profile.appointment.registration_date:
        from .schedule import webfile_age
        age = webfile_age(profile.appointment.registration_date, today=today)
        if age["status"] == "error":
            invalid.append(_issue("appointment.registration_date",
                                  age["message"],
                                  "ওয়েবফাইল ৩০ দিনের বেশি পুরনো — আবার রেজিস্ট্রেশন করুন"))
        elif age["status"] == "warning":
            warnings.append(_issue("appointment.registration_date",
                                   age["message"],
                                   "ওয়েবফাইলের বয়স ২৫ দিনের বেশি — দ্রুত বুক করুন"))

    earliest = _parse_date(profile.appointment.earliest_date)
    latest = _parse_date(profile.appointment.latest_date)
    for path, value, parsed in [
        ("appointment.earliest_date", profile.appointment.earliest_date, earliest),
        ("appointment.latest_date", profile.appointment.latest_date, latest),
    ]:
        if value and parsed is None:
            invalid.append(_issue(path, "Date must be YYYY-MM-DD",
                                  "তারিখ YYYY-MM-DD ফরম্যাটে হতে হবে"))
    if earliest and latest and earliest > latest:
        invalid.append(_issue(
            "appointment.earliest_date",
            "Earliest acceptable date is after the latest acceptable date",
            "সবচেয়ে আগের তারিখ সবচেয়ে পরের তারিখের পরে হতে পারে না"))
    if profile.appointment.centre_preferences and not any(
            str(c).strip() for c in profile.appointment.centre_preferences):
        warnings.append(_issue(
            "appointment.centre_preferences",
            "Centre preferences list is empty — rank fallbacks before booking",
            "সেন্টার পছন্দের তালিকা খালি — বুকিংয়ের আগে ঠিক করুন"))

    total = len(required)
    score = round(100 * present / total) if total else 100
    if invalid:
        score = max(0, score - 5 * len(invalid))
    return {
        "score": score,
        "complete": not missing and not invalid,
        "missing": missing,
        "invalid": invalid,
        "warnings": warnings,
        "required_total": total,
        "required_present": present,
    }
