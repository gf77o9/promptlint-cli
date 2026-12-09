"""Tests for the prompt linter."""

import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from promptlint.cli import main
from promptlint.lint import lint_document, parse_document


CLEAN = """# Zone file

Short body.

## Records

A record maps a name to an address.
"""

DIRTY = """# Zone file

## Records

## Records

xxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
"""


def lint(text, **kwargs):
    return lint_document(parse_document("prompt.md", text), **kwargs)


class ParserTest(unittest.TestCase):
    def test_collects_headings(self):
        document = parse_document("prompt.md", CLEAN)
        self.assertEqual([h.text for h in document.headings], ["Zone file", "Records"])

    def test_heading_levels(self):
        document = parse_document("prompt.md", "# One\n\n### Three\n\nbody\n")
        self.assertEqual([h.level for h in document.headings], [1, 3])

    def test_token_estimate_rounds_up(self):
        document = parse_document("prompt.md", "abcde")
        self.assertEqual(document.estimate_tokens(), 2)


class RuleTest(unittest.TestCase):
    def test_empty_section(self):
        rules = [f.rule for f in lint("# Title\n\n## Empty\n\n## Full\n\nbody\n")]
        self.assertIn("empty-section", rules)

    def test_duplicate_heading(self):
        findings = lint(DIRTY)
        duplicates = [f for f in findings if f.rule == "duplicate-heading"]
        self.assertEqual(len(duplicates), 1)
        self.assertEqual(duplicates[0].line, 5)

    def test_long_line_limit(self):
        findings = lint("# T\n\n" + "y" * 40 + "\n", max_line=20)
        self.assertEqual([f.rule for f in findings], ["long-line"])

    def test_token_budget(self):
        findings = lint(CLEAN, max_tokens=5)
        self.assertEqual([f.rule for f in findings], ["token-budget"])

    def test_clean_file_has_no_findings(self):
        self.assertEqual(lint(CLEAN, max_tokens=800), [])

    def test_findings_sorted_by_line(self):
        text = "# T\n\n" + "z" * 40 + "\n\n## A\n\n## A\n"
        findings = lint(text, max_line=20)
        self.assertEqual([f.line for f in findings], sorted(f.line for f in findings))


class CliTest(unittest.TestCase):
    def write_prompt(self, text):
        handle = tempfile.NamedTemporaryFile("w", suffix=".md", delete=False, encoding="utf-8")
        handle.write(text)
        handle.close()
        self.addCleanup(Path(handle.name).unlink)
        return handle.name

    def test_clean_file_exits_zero(self):
        path = self.write_prompt(CLEAN)
        self.assertEqual(main([path]), 0)

    def test_findings_exit_one(self):
        path = self.write_prompt(DIRTY)
        self.assertEqual(main([path]), 1)

    def test_json_report(self):
        path = self.write_prompt(DIRTY)
        buffer = io.StringIO()
        with redirect_stdout(buffer):
            code = main([path, "--json"])
        self.assertEqual(code, 1)
        report = json.loads(buffer.getvalue())
        self.assertIn(path, report)
        self.assertGreaterEqual(len(report[path]["findings"]), 1)

    def test_missing_path_exits_two(self):
        self.assertEqual(main(["/nonexistent/prompt.md"]), 2)

    def test_bad_limit_exits_two(self):
        path = self.write_prompt(CLEAN)
        self.assertEqual(main([path, "--max-line", "0"]), 2)


if __name__ == "__main__":
    unittest.main()
