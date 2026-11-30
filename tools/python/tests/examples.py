"""Validate the examples of the repository.

Each example is checked against the schemas that examples/README.md names for
it, and all examples are then checked together as one model. Together they
form one bridge, so every finding, also a warning, fails the check. Run:

    python -m tests.examples            (from tools/python)
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

from osmf_validator import Validator
from osmf_validator.findings import Report

REPO = Path(__file__).resolve().parents[3]
EXAMPLES = REPO / "examples"


def schema_map() -> dict[Path, list[str]]:
    """Read the Example and Schema columns of examples/README.md."""
    out: dict[Path, list[str]] = {}
    for line in (EXAMPLES / "README.md").read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 3:
            continue
        target = re.search(r"\]\(([^)]+)\)", cells[0])
        schemas = re.findall(r"([a-z-]+)\.schema\.json", cells[-1])
        if not target or not schemas:
            continue
        path = EXAMPLES / target.group(1)
        if path.is_dir():
            for f in sorted(path.glob("*.json")):
                name = f.stem
                out[f] = [s for s in schemas if s == name] or schemas
        else:
            out[path] = schemas
    return out


def validate_examples() -> Report:
    mapping = schema_map()
    files = sorted(EXAMPLES.rglob("*.json"))
    unmapped = [f for f in files if f not in mapping]
    report = Report()
    for f in unmapped:
        report.error("EXAMPLE_UNMAPPED", "example is not listed in examples/README.md", file=str(f.relative_to(REPO)))
    Validator(REPO / "schemas").validate_fragments(files, report, schema_map=mapping)
    for finding in report.findings:
        if finding.file and finding.file.startswith(str(REPO)):
            finding.file = str(Path(finding.file).relative_to(REPO))
    return report


if __name__ == "__main__":
    r = validate_examples()
    print(r.to_text())
    sys.exit(1 if r.findings else 0)
