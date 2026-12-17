# SPDX-License-Identifier: MIT
"""Demo with the fictional example profile. Run from the repo root:

    PYTHONPATH=src python examples/demo.py
"""

from pathlib import Path

from ivac_auto_appointment import build_fill_plan, generate_checklist, load_profile
from ivac_auto_appointment.prep import session_prep_markdown
from ivac_auto_appointment.validation import validate_profile

profile = load_profile(Path(__file__).parent / "profile.example.json")
print("Validation:", validate_profile(profile)["score"], "/ 100")
print("Registration plan sections:",
      [s["section"] for s in build_fill_plan(profile, target="visa-registration")])
print("Tourist checklist items:", len(generate_checklist("tourist")["items"]))
print()
print("\n".join(session_prep_markdown(profile).splitlines()[:8]))
