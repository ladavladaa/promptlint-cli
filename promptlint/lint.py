"""Linting rules for markdown prompt files."""

from __future__ import annotations

import re
from pathlib import Path

from .model import Issue, LintConfig, PromptDoc, Section

HEADING_RE = re.compile(r"^(#{1,6})\s+(.*\S)\s*$")
WORD_RE = re.compile(r"[A-Za-z0-9_']+")
TOKEN_RATIO = 1.35


def parse_sections(text: str) -> list[Section]:
    """Split a prompt into heading sections, keeping raw body lines."""
    sections: list[Section] = []
    heading = ""
    level = 0
    line = 0
    body: list[str] = []

    def flush() -> None:
        if level:
            sections.append(Section(heading, level, line, tuple(body)))

    for number, raw in enumerate(text.splitlines(), start=1):
        match = HEADING_RE.match(raw)
        if match:
            flush()
            heading = match.group(2)
            level = len(match.group(1))
            line = number
            body = []
            continue
        if level:
            body.append(raw)
    flush()
    return sections


def estimate_tokens(text: str) -> int:
    """Approximate a token count from whitespace-separated words."""
    words = WORD_RE.findall(text)
    return int(len(words) * TOKEN_RATIO) + 1


def check_empty_sections(doc: PromptDoc) -> list[Issue]:
    """Flag headings that are followed only by blank lines."""
    return [
        Issue(
            "PL001",
            section.line,
            f"section '{section.heading}' has no body",
            "add a sentence or drop the heading",
        )
        for section in doc.sections
        if section.is_empty
    ]


def check_duplicate_headings(doc: PromptDoc, config: LintConfig) -> list[Issue]:
    """Flag headings that repeat earlier ones, ignoring case and padding."""
    if config.allow_duplicate_headings:
        return []
    seen: dict[str, int] = {}
    issues: list[Issue] = []
    for section in doc.sections:
        key = section.heading.strip().lower()
        if key in seen:
            issues.append(
                Issue(
                    "PL002",
                    section.line,
                    f"heading '{section.heading}' repeats line {seen[key]}",
                    "rename or merge the sections",
                )
            )
        else:
            seen[key] = section.line
    return issues


def check_long_lines(doc: PromptDoc, config: LintConfig) -> list[Issue]:
    """Flag lines longer than the configured width."""
    issues: list[Issue] = []
    for number, raw in enumerate(doc.text.splitlines(), start=1):
        if len(raw) > config.max_line_len:
            issues.append(
                Issue(
                    "PL003",
                    number,
                    f"line is {len(raw)} chars, limit {config.max_line_len}",
                    "wrap the paragraph",
                )
            )
    return issues


def check_token_budget(doc: PromptDoc, config: LintConfig) -> list[Issue]:
    """Flag documents whose estimated token count exceeds the budget."""
    total = estimate_tokens(doc.text)
    if total <= config.max_tokens:
        return []
    return [
        Issue(
            "PL004",
            doc.line_count,
            f"estimated {total} tokens, budget {config.max_tokens}",
            "trim boilerplate or raise --max-tokens",
        )
    ]


def lint_text(path: Path, text: str, config: LintConfig) -> PromptDoc:
    """Run every rule over an in-memory prompt document."""
    doc = PromptDoc(path=path, text=text)
    doc.sections = parse_sections(text)
    doc.issues = (
        check_empty_sections(doc)
        + check_duplicate_headings(doc, config)
        + check_long_lines(doc, config)
        + check_token_budget(doc, config)
    )
    doc.issues.sort(key=lambda issue: (issue.line, issue.code))
    return doc


def lint_path(path: Path, config: LintConfig) -> PromptDoc:
    """Read a prompt file from disk and lint it."""
    return lint_text(path, path.read_text(encoding="utf-8"), config)
