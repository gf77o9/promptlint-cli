"""Lint prompt markdown files for structural problems."""

from .lint import lint_document, lint_path, parse_document
from .model import Finding, Heading, PromptDocument, Section

__all__ = [
    "Finding",
    "Heading",
    "PromptDocument",
    "Section",
    "lint_document",
    "lint_path",
    "parse_document",
]

__version__ = "0.1.0"
