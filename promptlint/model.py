"""Data model for prompt documents and lint findings."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class LintConfig:
    """Thresholds applied to every prompt file."""

    max_tokens: int = 800
    max_line_len: int = 120
    allow_duplicate_headings: bool = False


@dataclass(frozen=True)
class Issue:
    """A single finding anchored to a line number."""

    code: str
    line: int
    message: str
    hint: str = ""

    def render(self) -> str:
        base = f"{self.code} line {self.line}: {self.message}"
        return f"{base} ({self.hint})" if self.hint else base


@dataclass(frozen=True)
class Section:
    """A markdown heading plus the raw lines beneath it."""

    heading: str
    level: int
    line: int
    body: tuple[str, ...] = ()

    @property
    def is_empty(self) -> bool:
        return not any(part.strip() for part in self.body)


@dataclass
class PromptDoc:
    """Parsed prompt file together with its findings."""

    path: Path
    text: str
    sections: list[Section] = field(default_factory=list)
    issues: list[Issue] = field(default_factory=list)

    @property
    def line_count(self) -> int:
        return len(self.text.splitlines())

    @property
    def empty_sections(self) -> list[Section]:
        return [section for section in self.sections if section.is_empty]

    @property
    def ok(self) -> bool:
        return not self.issues
