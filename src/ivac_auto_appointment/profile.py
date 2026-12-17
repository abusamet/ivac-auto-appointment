# SPDX-License-Identifier: MIT
"""Applicant profile model for IVAC appointment preparation.

The profile mirrors the generic sections of an Indian visa application
form plus IVAC appointment details. It is stored locally as JSON by the
applicant; nothing in this module sends data anywhere.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field, fields, is_dataclass
from typing import Any


@dataclass
class Applicant:
    surname: str = ""
    given_name: str = ""
    gender: str = ""
    marital_status: str = ""
    date_of_birth: str = ""  # YYYY-MM-DD
    religion: str = ""
    place_of_birth: str = ""
    country_of_birth: str = ""
    citizenship_national_id: str = ""
    education: str = ""
    visible_marks: str = ""
    nationality: str = ""


@dataclass
class Passport:
    passport_no: str = ""
    issue_date: str = ""
    expiry_date: str = ""
    place_of_issue: str = ""
    other_passport_held: bool = False


@dataclass
class Contact:
    present_address: str = ""
    permanent_address: str = ""
    phone: str = ""
    mobile: str = ""
    email: str = ""


@dataclass
class Family:
    father_name: str = ""
    father_nationality: str = ""
    father_place_of_birth: str = ""
    mother_name: str = ""
    mother_nationality: str = ""
    mother_place_of_birth: str = ""
    spouse_name: str = ""
    spouse_nationality: str = ""
    spouse_place_of_birth: str = ""
    grandparents_pakistan_national: bool = False


@dataclass
class VisaSought:
    visa_type: str = ""  # tourist / medical / business / student / ...
    entries: str = ""  # single / double / multiple
    period_months: int | None = None
    expected_journey_date: str = ""
    port_of_arrival: str = ""
    port_of_exit: str = ""
    places_to_visit: str = ""
    purpose: str = ""


@dataclass
class PreviousVisits:
    visited_india: bool = False
    cities: str = ""
    previous_visa_type: str = ""
    previous_visa_number: str = ""
    previous_visa_issue_place: str = ""
    previous_visa_issue_date: str = ""
    countries_visited_10y: str = ""
    refused_before: bool = False


@dataclass
class Profession:
    occupation: str = ""
    designation: str = ""
    employer_name: str = ""
    employer_address: str = ""
    employer_phone: str = ""
    armed_forces: bool = False


@dataclass
class Stay:
    hotel_name: str = ""
    hotel_address: str = ""
    state: str = ""
    hotel_phone: str = ""


@dataclass
class Reference:
    name: str = ""
    address: str = ""
    phone: str = ""


@dataclass
class References:
    india_reference: Reference = field(default_factory=Reference)
    bangladesh_reference: Reference = field(default_factory=Reference)


@dataclass
class Appointment:
    ivac_centre: str = ""
    appointment_date_preference: str = ""
    application_id: str = ""  # web file number, e.g. BGDxxxxxxxxxx
    temporary_application_id: str = ""  # partial-form resume ID; save it
    registration_date: str = ""  # webfile date; must be <30 days at booking
    payment_method: str = ""  # card / bKash / Nagad / internet banking / Bangla QR
    payment_status: str = ""
    # Ranked preferences decided BEFORE the 15-minute session starts.
    centre_preferences: list[str] = field(default_factory=list)
    earliest_date: str = ""  # earliest acceptable appointment date
    latest_date: str = ""  # latest acceptable appointment date


@dataclass
class Profile:
    applicant: Applicant = field(default_factory=Applicant)
    passport: Passport = field(default_factory=Passport)
    contact: Contact = field(default_factory=Contact)
    family: Family = field(default_factory=Family)
    visa: VisaSought = field(default_factory=VisaSought)
    previous_visits: PreviousVisits = field(default_factory=PreviousVisits)
    profession: Profession = field(default_factory=Profession)
    stay: Stay = field(default_factory=Stay)
    references: References = field(default_factory=References)
    appointment: Appointment = field(default_factory=Appointment)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Profile":
        if not isinstance(data, dict):
            raise ValueError("profile must be a JSON object")
        kwargs: dict[str, Any] = {}
        for f in fields(cls):
            raw = data.get(f.name, {})
            if not isinstance(raw, dict):
                raise ValueError(f"profile section '{f.name}' must be an object")
            kwargs[f.name] = _build(f.type, raw) if isinstance(f.type, type) else raw
        # f.type may be a string under __future__ annotations; rebuild safely.
        return cls(**{name: _coerce_section(name, data.get(name, {})) for name in kwargs})


_SECTION_TYPES: dict[str, type] = {
    "applicant": Applicant,
    "passport": Passport,
    "contact": Contact,
    "family": Family,
    "visa": VisaSought,
    "previous_visits": PreviousVisits,
    "profession": Profession,
    "stay": Stay,
    "references": References,
    "appointment": Appointment,
}


def _build(cls: type, raw: dict[str, Any]) -> Any:
    known = {f.name for f in fields(cls)}
    return cls(**{k: v for k, v in raw.items() if k in known})


def _coerce_section(name: str, raw: dict[str, Any]) -> Any:
    cls = _SECTION_TYPES[name]
    if cls is References:
        return References(
            india_reference=_build(Reference, raw.get("india_reference", {}) or {}),
            bangladesh_reference=_build(
                Reference, raw.get("bangladesh_reference", {}) or {}
            ),
        )
    return _build(cls, raw)


def get_path(profile: Profile, path: str) -> Any:
    """Return a dotted field value, e.g. ``applicant.surname``."""
    obj: Any = profile
    for part in path.split("."):
        if is_dataclass(obj):
            obj = getattr(obj, part, "")
        elif isinstance(obj, dict):
            obj = obj.get(part, "")
        else:
            return ""
    return obj
