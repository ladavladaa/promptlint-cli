"""Prompt file linter for markdown prompt sets."""

from .lint import estimate_tokens, lint_path, lint_text, parse_sections
from .model import Issue, LintConfig, PromptDoc, Section

__all__ = [
    "Issue",
    "LintConfig",
    "PromptDoc",
    "Section",
    "estimate_tokens",
    "lint_path",
    "lint_text",
    "parse_sections",
]

__version__ = "0.1.0"
