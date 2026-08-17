"""Parsing and rule checks for prompt markdown files."""

from __future__ import annotations

from pathlib import Path

from .model import Finding, Heading, PromptDocument, Section

MAX_HEADING_LEVEL = 6
DEFAULT_MAX_TOKENS = 800
DEFAULT_MAX_LINE = 200


def parse_document(path: str, text: str) -> PromptDocument:
    """Split a prompt file into headings and the sections they open."""
    lines = text.splitlines()
    document = PromptDocument(path=path, lines=lines)
    current: Section | None = None
    for number, raw in enumerate(lines, start=1):
        stripped = raw.strip()
        if stripped.startswith("#"):
            level = len(stripped) - len(stripped.lstrip("#"))
            title = stripped[level:].strip()
            if 1 <= level <= MAX_HEADING_LEVEL and title:
                heading = Heading(level=level, text=title, line=number)
                document.headings.append(heading)
                current = Section(heading=heading)
                document.sections.append(current)
                continue
        if current is not None:
            current.body_lines.append(raw)
    return document


def check_empty_sections(document: PromptDocument) -> list[Finding]:
    findings: list[Finding] = []
    for section in document.sections:
        if section.is_empty:
            findings.append(
                Finding(
                    rule="empty-section",
                    line=section.heading.line,
                    message=f"section '{section.heading.text}' has no body",
                )
            )
    return findings


def check_duplicate_headings(document: PromptDocument) -> list[Finding]:
    seen: dict[str, int] = {}
    findings: list[Finding] = []
    for heading in document.headings:
        key = heading.key
        if key in seen:
            findings.append(
                Finding(
                    rule="duplicate-heading",
                    line=heading.line,
                    message=f"heading '{heading.text}' repeats line {seen[key]}",
                )
            )
        else:
            seen[key] = heading.line
    return findings


def check_long_lines(document: PromptDocument, max_line: int) -> list[Finding]:
    findings: list[Finding] = []
    for number, raw in enumerate(document.lines, start=1):
        if len(raw) > max_line:
            findings.append(
                Finding(
                    rule="long-line",
                    line=number,
                    message=f"line is {len(raw)} chars (limit {max_line})",
                )
            )
    return findings


def check_token_budget(document: PromptDocument, max_tokens: int) -> list[Finding]:
    total = document.estimate_tokens()
    if total <= max_tokens:
        return []
    return [
        Finding(
            rule="token-budget",
            line=0,
            message=f"estimated {total} tokens exceeds budget {max_tokens}",
        )
    ]


def lint_document(
    document: PromptDocument,
    max_tokens: int = DEFAULT_MAX_TOKENS,
    max_line: int = DEFAULT_MAX_LINE,
) -> list[Finding]:
    """Run every rule and return findings in stable order."""
    findings: list[Finding] = []
    findings.extend(check_empty_sections(document))
    findings.extend(check_duplicate_headings(document))
    findings.extend(check_long_lines(document, max_line))
    findings.extend(check_token_budget(document, max_tokens))
    findings.sort(key=lambda finding: (finding.line, finding.rule))
    return findings


def lint_path(
    path: Path,
    max_tokens: int = DEFAULT_MAX_TOKENS,
    max_line: int = DEFAULT_MAX_LINE,
) -> tuple[PromptDocument, list[Finding]]:
    """Read one file from disk and lint it."""
    text = path.read_text(encoding="utf-8")
    document = parse_document(str(path), text)
    return document, lint_document(document, max_tokens=max_tokens, max_line=max_line)
