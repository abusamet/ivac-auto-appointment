# SPDX-License-Identifier: MIT
"""Visa Undertaking Form generator (PDF + print-ready HTML).

Builds the undertaking document from the applicant's local profile:
personal details, purpose of visit, return to home country,
compliance with Indian laws, and acknowledgment/declaration.
The signature line is always left blank for hand signing — this tool
never pre-signs anything. PDF output uses a small stdlib-only writer;
HTML output is a self-contained navy/gold A4 print page.
"""

from __future__ import annotations

import html
import textwrap
from datetime import date
from pathlib import Path
from typing import Any

from .profile import Profile

NAVY = (10 / 255, 31 / 255, 68 / 255)   # #0A1F44
GOLD = (201 / 255, 162 / 255, 39 / 255)  # #C9A227
INK = (0.09, 0.13, 0.24)

PURPOSE_TEXTS = {
    "tourism": "Tourism and sightseeing, including casual visits to "
               "friends or relatives and short-term recreational travel.",
    "medical": "Medical treatment, including consultation and follow-up "
               "care at the hospital named in the application.",
    "business": "Business meetings and related commercial activities "
                "as described in the application.",
    "student": "Study at the institution named in the application.",
    "conference": "Attending the conference/seminar named in the "
                  "application.",
}


def undertaking_content(profile: Profile, place: str = "Dhaka",
                        on_date: date | None = None,
                        purpose: str = "tourism") -> dict[str, Any]:
    """Structured undertaking content shared by PDF and HTML renderers."""
    on_date = on_date or date.today()
    name = " ".join(part for part in [
        profile.applicant.given_name.strip(),
        profile.applicant.surname.strip()] if part).strip()
    purpose_text = PURPOSE_TEXTS.get(
        purpose.strip().lower(),
        purpose.strip() or PURPOSE_TEXTS["tourism"])
    return {
        "title": "VISA UNDERTAKING FORM",
        "name": name,
        "intro": (
            f"I, {name or 'the undersigned'}, hereby undertake and declare "
            "as follows in connection with my application for an Indian "
            "visa submitted through the Indian Visa Application Centre "
            "(IVAC), Bangladesh."),
        "personal_details": [
            ("Name as per passport", name),
            ("Passport No", profile.passport.passport_no),
            ("Nationality", profile.applicant.nationality),
            ("Date of Birth", profile.applicant.date_of_birth),
            ("Address in Dhaka", profile.contact.present_address),
        ],
        "sections": [
            ("1. Personal Details", None),
            ("2. Purpose of Visit", purpose_text),
            ("3. Return to Home Country",
             "I undertake to return to Bangladesh, my home country, "
             "before the expiry of the visa granted to me, and not to "
             "overstay in India under any circumstances."),
            ("4. Compliance with Indian Laws",
             "I undertake to abide by the laws, rules and regulations "
             "of India during my stay, to engage only in the activities "
             "permitted by the visa category granted, and not to take "
             "up employment or any other activity inconsistent with "
             "the purpose of my visit."),
            ("5. Acknowledgment and Declaration",
             "I acknowledge that the information provided in my visa "
             "application is true and correct to the best of my "
             "knowledge. I understand that any false statement or "
             "concealment of facts may lead to refusal of the visa, "
             "cancellation of a visa already granted, and/or other "
             "penalties under Indian law."),
        ],
        "signature_note": "Signature of Applicant "
                          "(for minor applicants, both parents must sign)",
        "place": place,
        "date": on_date.isoformat(),
    }


# --- Minimal stdlib PDF writer (A4) ---------------------------------------

def _pdf_escape(text: str) -> str:
    return (text.encode("latin-1", errors="replace").decode("latin-1")
            .replace("\\", r"\\").replace("(", r"\(").replace(")", r"\)"))


def _wrap(text: str, size: float, width_pt: float = 495) -> list[str]:
    chars = max(20, int(width_pt / (size * 0.52)))
    return textwrap.wrap(text, width=chars) or [""]


def render_undertaking_pdf(content: dict[str, Any]) -> bytes:
    """Render the undertaking as a clean one-page A4 PDF (bytes)."""
    ops: list[str] = []
    y = 800.0

    def text(line: str, size: float = 11, bold: bool = False,
             color: tuple = INK, x: float = 50, leading: float = 15):
        nonlocal y
        font = "F2" if bold else "F1"
        ops.append(f"BT /{font} {size} Tf {color[0]:.3f} {color[1]:.3f} "
                   f"{color[2]:.3f} rg {x} {y:.1f} Td "
                   f"({_pdf_escape(line)}) Tj ET")
        y -= leading

    def gap(points: float):
        nonlocal y
        y -= points

    text(content["title"], size=19, bold=True, color=NAVY, leading=8)
    gap(10)
    ops.append(f"{GOLD[0]:.3f} {GOLD[1]:.3f} {GOLD[2]:.3f} rg "
               f"50 {y:.1f} 495 2.5 re f")
    gap(22)
    for line in _wrap(content["intro"], 11):
        text(line)
    gap(8)

    for heading, body in content["sections"]:
        text(heading, size=12.5, bold=True, color=NAVY, leading=17)
        if body is None:  # Personal Details table
            for label, value in content["personal_details"]:
                text(f"{label}:", size=11, bold=True, x=62, leading=0)
                text(str(value or ""), size=11, x=225, leading=16)
        else:
            for line in _wrap(body, 11):
                text(line, x=62)
        gap(8)

    gap(18)
    text("______________________________", size=11, leading=16)
    text(content["signature_note"], size=10, leading=22)
    text(f"Place: {content['place']}", size=11, leading=16)
    text(f"Date: {content['date']}", size=11, leading=16)

    stream = "\n".join(ops).encode("latin-1", errors="replace")
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        (b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
         b"/Resources << /Font << /F1 4 0 R /F2 5 0 R >> >> "
         b"/Contents 6 0 R >>"),
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>",
        b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n"
        + stream + b"\nendstream",
    ]
    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for i, obj in enumerate(objects, start=1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n".encode() + obj + b"\nendobj\n"
    xref_at = len(out)
    out += f"xref\n0 {len(objects) + 1}\n".encode()
    out += b"0000000000 65535 f \n"
    for offset in offsets:
        out += f"{offset:010d} 00000 n \n".encode()
    out += (f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
            f"startxref\n{xref_at}\n%%EOF\n").encode()
    return bytes(out)


def render_undertaking_html(content: dict[str, Any]) -> str:
    """Render the undertaking as beautiful print-ready A4 HTML."""
    rows = "\n".join(
        f"<tr><th>{html.escape(label)}</th>"
        f"<td>{html.escape(str(value or ''))}</td></tr>"
        for label, value in content["personal_details"])
    sections = []
    for heading, body in content["sections"]:
        if body is None:
            sections.append(
                f"<h2>{html.escape(heading)}</h2>"
                f"<table>{rows}</table>")
        else:
            sections.append(
                f"<h2>{html.escape(heading)}</h2>"
                f"<p>{html.escape(body)}</p>")
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(content['title'])}</title>
<style>
:root{{--navy:#0A1F44;--gold:#C9A227;--ink:#16233c}}
*{{box-sizing:border-box}}
body{{margin:0;background:#eef1f7;font-family:-apple-system,
BlinkMacSystemFont,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif;
color:var(--ink)}}
.page{{max-width:210mm;margin:24px auto;background:#fff;
padding:20mm 18mm;box-shadow:0 10px 36px rgba(10,31,68,.16);
border-top:6px solid var(--gold)}}
h1{{margin:0;color:var(--navy);font-size:24px;letter-spacing:.06em;
text-align:center}}
.rule{{height:3px;background:linear-gradient(90deg,var(--gold),#e8cf7a);
margin:14px 0 20px;border-radius:2px}}
h2{{color:var(--navy);font-size:15px;margin:22px 0 8px;
border-bottom:1px solid #e4e0d2;padding-bottom:5px}}
p{{line-height:1.65;margin:0 0 10px;text-align:justify}}
table{{width:100%;border-collapse:collapse}}
th,td{{text-align:left;padding:8px 10px;border:1px solid #e4e0d2;
font-size:14px;vertical-align:top}}
th{{width:38%;background:#f4f1e4;color:var(--navy)}}
.sign{{margin-top:44px}}
.sign .line{{width:280px;border-bottom:1.5px solid var(--ink);
height:34px}}
.sign .note{{font-size:12.5px;color:#5a657d;margin-top:7px}}
.place-date{{display:flex;gap:48px;margin-top:30px;font-size:14px}}
@media print{{
  body{{background:#fff}}
  .page{{box-shadow:none;margin:0;max-width:none;padding:14mm 12mm}}
  @page{{size:A4;margin:0}}
}}
</style></head><body>
<div class="page">
<h1>{html.escape(content['title'])}</h1>
<div class="rule"></div>
<p>{html.escape(content['intro'])}</p>
{''.join(sections)}
<div class="sign">
  <div class="line"></div>
  <div class="note">{html.escape(content['signature_note'])}</div>
</div>
<div class="place-date">
  <span><strong>Place:</strong> {html.escape(content['place'])}</span>
  <span><strong>Date:</strong> {html.escape(content['date'])}</span>
</div>
</div>
</body></html>
"""


def generate_undertaking(profile: Profile, out_path: str | Path,
                         fmt: str = "pdf", place: str = "Dhaka",
                         on_date: date | None = None,
                         purpose: str = "tourism") -> Path:
    """Write the undertaking PDF/HTML; signature stays blank."""
    content = undertaking_content(profile, place=place, on_date=on_date,
                                  purpose=purpose)
    target = Path(out_path)
    if fmt == "pdf":
        target.write_bytes(render_undertaking_pdf(content))
    elif fmt == "html":
        target.write_text(render_undertaking_html(content),
                          encoding="utf-8")
    else:
        raise ValueError("format must be 'pdf' or 'html'")
    return target
