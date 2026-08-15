"""Dataclasses shared by the prompt linter."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Finding:
    """One rule violation tied to a line number."""

    rule: str
    line: int
    message: str

    def as_dict(self) -> dict[str, object]:
        return {"rule": self.rule, "line": self.line, "message": self.message}


@dataclass(frozen=True)
class Heading:
    """A markdown heading with its nesting level."""

    level: int
    text: str
    line: int

    @property
    def key(self) -> str:
        return " ".join(self.text.lower().split())


@dataclass
class Section:
    """A heading plus the raw lines that follow it."""

    heading: Heading
    body_lines: list[str] = field(default_factory=list)

    @property
    def body(self) -> str:
        return "\n".join(self.body_lines).strip()

    @property
    def is_empty(self) -> bool:
        return not self.body


@dataclass
class PromptDocument:
    """A parsed prompt file and its structural summary."""

    path: str
    lines: list[str]
    headings: list[Heading] = field(default_factory=list)
    sections: list[Section] = field(default_factory=list)

    def estimate_tokens(self) -> int:
        text = "\n".join(self.lines)
        return (len(text) + 3) // 4
