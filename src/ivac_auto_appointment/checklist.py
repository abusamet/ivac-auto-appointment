# SPDX-License-Identifier: MIT
"""Document checklist generator by visa type.

General guidance only — requirements, fees and formats change. Always
verify the current list on the official IVAC / Indian visa websites
before your appointment.
"""

from __future__ import annotations

COMMON = [
    "Current passport (original + photocopy of bio page)",
    "Recent photograph: JPEG 10-300KB, square, white background (2x2 inch print)",
    "Printed online visa application form, signed",
    "National ID (NID) copy",
    "Recent bank statement / solvency evidence",
    "Utility bill copy (present address proof)",
    "Appointment confirmation print",
    "Original webfile PDF, under 30 days old (edited PDFs are rejected)",
    "Passport valid 6+ months with at least 2 blank pages",
    "Payment ready: BDT 1,500 IVAC processing fee via card / bKash / "
    "Nagad / internet banking / Bangla QR (verify current fee; no Indian "
    "government visa fee for Bangladeshi nationals per IVAC FAQ)",
    "Correct IVAC centre for your residence district (wrong centre = "
    "rejection risk): Dhaka (2 centres), Chattogram, Rajshahi, Sylhet, Khulna",
]

BY_TYPE: dict[str, list[str]] = {
    "tourist": [
        "Hotel booking or invitation letter from host in India",
        "Travel itinerary / planned places to visit",
    ],
    "medical": [
        "Medical appointment letter from hospital in India",
        "Medical reports / treatment documents",
        "Attendant details if travelling with a patient",
    ],
    "business": [
        "Invitation letter from Indian company",
        "Trade licence / company documents (Bangladesh)",
        "Business card / employer letter",
    ],
    "student": [
        "Admission letter from Indian institution",
        "Academic certificates and transcripts",
        "Financial sponsorship evidence",
    ],
    "conference": [
        "Conference invitation / registration confirmation",
        "Employer or institution letter",
    ],
}


def generate_checklist(visa_type: str) -> dict:
    key = str(visa_type or "").strip().lower()
    items = list(COMMON) + BY_TYPE.get(key, [])
    return {
        "visa_type": key or "general",
        "items": items,
        "note": ("General guidance only — verify current requirements, fees and "
                 "photo specifications on the official IVAC website before "
                 "your appointment."),
    }


def checklist_to_markdown(visa_type: str) -> str:
    data = generate_checklist(visa_type)
    lines = [f"# Document checklist — {data['visa_type']} visa", ""]
    lines += [f"- [ ] {item}" for item in data["items"]]
    lines += ["", f"> {data['note']}"]
    return "\n".join(lines) + "\n"
