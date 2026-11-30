"""Validate the trial-import packages in examples/trial-imports.

Every finding, also a warning, fails the check. These packages are large, so
this runs as its own step and not in the unit tests. Run:

    python -m tests.trial_imports            (from tools/python)
"""

from __future__ import annotations

import sys
from pathlib import Path

from osmf_validator import Validator

REPO = Path(__file__).resolve().parents[3]
FOLDER = REPO / "examples" / "trial-imports"


def main() -> int:
    validator = Validator(REPO / "schemas")
    failed = 0
    for smf in sorted(FOLDER.glob("*.smf")):
        report = validator.validate_paths([smf])
        print(f"{smf.name}: {report.to_text()}")
        failed += bool(report.findings)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
