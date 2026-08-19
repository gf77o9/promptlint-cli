"""Command line entry point for the prompt linter."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .lint import DEFAULT_MAX_LINE, DEFAULT_MAX_TOKENS, lint_path


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="promptlint",
        description="Lint prompt markdown files for structural problems.",
    )
    parser.add_argument("paths", nargs="+", type=Path, help="prompt files or directories")
    parser.add_argument("--max-tokens", type=int, default=DEFAULT_MAX_TOKENS)
    parser.add_argument("--max-line", type=int, default=DEFAULT_MAX_LINE)
    parser.add_argument("--json", action="store_true", dest="as_json", help="emit a JSON report")
    return parser


def expand(paths: list[Path]) -> list[Path]:
    collected: list[Path] = []
    for path in paths:
        if path.is_dir():
            collected.extend(sorted(path.glob("*.md")))
        else:
            collected.append(path)
    return collected


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.max_tokens < 1 or args.max_line < 1:
        print("limits must be positive integers", file=sys.stderr)
        return 2
    report: dict[str, dict[str, object]] = {}
    failures = 0
    for path in expand(args.paths):
        if not path.exists():
            print(f"missing file: {path}", file=sys.stderr)
            return 2
        document, findings = lint_path(path, max_tokens=args.max_tokens, max_line=args.max_line)
        report[str(path)] = {
            "tokens": document.estimate_tokens(),
            "findings": [finding.as_dict() for finding in findings],
        }
        failures += len(findings)
    if args.as_json:
        print(json.dumps(report, indent=2, sort_keys=True))
    else:
        for name, entry in report.items():
            findings = entry["findings"]
            print(f"{name}: ~{entry['tokens']} tokens, {len(findings)} finding(s)")
            for finding in findings:
                print(f"  {finding['line']:>4}  {finding['rule']:<17} {finding['message']}")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
