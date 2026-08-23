# promptlint-cli

Prompt files rot quietly. Headings get duplicated during edits, sections lose their body, and a single pasted line can swallow the token budget. promptlint-cli parses prompt markdown and reports those problems before the prompt reaches a model.

## Quick start

```console
$ python -m promptlint.cli prompts/*.md --max-tokens 800
prompts/dns-zone.md: ~612 tokens, 2 finding(s)
      14  duplicate-heading   heading 'Records' repeats line 4
      37  long-line           line is 244 chars (limit 200)
prompts/soa-notes.md: ~180 tokens, 0 finding(s)
```

Exit code 0 means every file is clean, 1 means at least one finding was reported, and 2 means the invocation itself failed: unknown flag, non-positive limit, or a path that does not exist.

## How it works

The linter makes a single pass over each file:

- A line starting with one to six `#` characters and a non-empty title opens a section.
- Lines between two headings belong to the section above them.
- A section whose body is blank is reported as `empty-section`.
- Headings are compared after lowercasing and collapsing whitespace, so `DNS Records` and `dns  records` collide.
- Token counts are estimated as characters divided by four, rounded up.

Findings are sorted by line number and then rule name, so repeated runs produce stable diffs.

## Options

| Flag | Default | Meaning |
| --- | --- | --- |
| `--max-tokens` | `800` | Estimated token budget per file |
| `--max-line` | `200` | Longest allowed line, in characters |
| `--json` | off | Emit a JSON report keyed by file path |

The JSON report is shaped like this:

```json
{
  "prompts/dns-zone.md": {
    "tokens": 612,
    "findings": [
      {"rule": "duplicate-heading", "line": 14, "message": "heading 'Records' repeats line 4"}
    ]
  }
}
```

## Rules

| Rule | Triggers when |
| --- | --- |
| `empty-section` | A heading has no non-blank body before the next heading |
| `duplicate-heading` | A normalized heading text appears more than once |
| `long-line` | One line exceeds `--max-line` characters |
| `token-budget` | The whole file exceeds `--max-tokens` estimated tokens |

## Project layout

- `promptlint/model.py` holds the dataclasses: findings, headings, sections, documents.
- `promptlint/lint.py` parses markdown and runs the four checks.
- `promptlint/cli.py` handles arguments, output formatting, and exit codes.
- `tests/test_lint.py` covers the parser, each rule, and the CLI contract.

## Development and tests

```console
$ python -m unittest discover -s tests -v
$ python -m py_compile promptlint/*.py
```

There is no packaging step beyond `pyproject.toml`; the code is standard library only and runs on Python 3.10 or newer.

## Limitations

The token estimate is a character heuristic, not a tokenizer, so it is only useful for comparing files against one another. Code fences are not special-cased: a heading marker inside a fenced block still opens a section.

## License

MIT. See [LICENSE](LICENSE); the source lives at https://github.com/gf77o9/promptlint-cli.
