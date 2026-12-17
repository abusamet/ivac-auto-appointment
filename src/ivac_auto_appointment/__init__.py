# SPDX-License-Identifier: MIT
"""Human-in-the-loop IVAC Bangladesh appointment assistant.

Unofficial tool, not affiliated with IVAC or the Indian High Commission.
No CAPTCHA bypass, no queue bypass, no mass booking — the human always
confirms CAPTCHA, OTP, payment and final submit.
"""

from .backup import export_backup, read_backup, restore_backup
from .checklist import generate_checklist
from .ics_export import build_calendar
from .notify import build_reminder, dispatch_reminder
from .photo import validate_photo
from .photo_resize import resize_photo
from .undertaking import generate_undertaking, undertaking_content
from .vault import add_document, check_queue
from .webfile import webfile_info
from .planner import TARGET_URLS, build_fill_plan
from .profile import Profile
from .store import load_profile, redact_profile, save_profile
from .validation import validate_profile

__version__ = "0.1.0"
__all__ = [
    "Profile",
    "add_document",
    "build_calendar",
    "build_reminder",
    "check_queue",
    "dispatch_reminder",
    "export_backup",
    "read_backup",
    "restore_backup",
    "generate_undertaking",
    "resize_photo",
    "undertaking_content",
    "validate_photo",
    "webfile_info",
    "TARGET_URLS",
    "build_fill_plan",
    "generate_checklist",
    "load_profile",
    "redact_profile",
    "save_profile",
    "validate_profile",
    "__version__",
]
