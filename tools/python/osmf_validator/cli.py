"""Command line: osmf-validate PATH [PATH ...]"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .validate import SUPPORTED_VERSION, Validator


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="osmf-validate",
        description=(
            "Validate OSMF packages (.smf or an unpacked folder with manifest.json), "
            "loose domain JSON files and .smr result files. Loose JSON files are checked "
            "together as one model."
        ),
    )
    parser.add_argument("paths", nargs="+", type=Path)
    parser.add_argument("--format", choices=("text", "json"), default="text")
    parser.add_argument("--schemas", type=Path, help="folder with the *.schema.json files")
    parser.add_argument(
        "--strict-refs",
        action="store_true",
        help="report unresolved references in loose JSON files as errors, not warnings",
    )
    parser.add_argument("--quiet", action="store_true", help="show errors only")
    parser.add_argument("--version", action="version", version=f"osmf-validate for OSMF {SUPPORTED_VERSION}")
    args = parser.parse_args(argv)

    for p in args.paths:
        if not p.exists():
            parser.error(f"{p} does not exist")

    validator = Validator(args.schemas, strict_refs=True if args.strict_refs else None)
    report = validator.validate_paths(args.paths)
    if args.quiet:
        report.findings = [f for f in report.findings if f.severity == "error"]
    print(report.to_json() if args.format == "json" else report.to_text())
    return 1 if report.has_errors else 0


if __name__ == "__main__":
    sys.exit(main())
