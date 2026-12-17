# SPDX-License-Identifier: MIT
"""Allow ``python -m ivac_auto_appointment``."""

from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
