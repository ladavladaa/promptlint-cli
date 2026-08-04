"""Command line entry point for promptlint."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .lint import lint_path
from .model import LintConfig, PromptDoc

EXIT_OK = 0
EXIT_ISSUES = 1
EXIT_USAGE = 2


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="promptlint",
        description="Lint markdown prompt files for structural problems.",
    )
    parser.add_argument("paths", nargs="+", help="prompt files or globs such as prompts/*.md")
    parser.add_argument("--max-tokens", type=int, default=800, help="estimated token budget per file")
    parser.add_argument("--max-line-len", type=int, default=120, help="longest allowed line")
    parser.add_argument(
        "--allow-duplicate-headings",
        action="store_true",
        help="permit repeated headings such as several '## Rules' blocks",
    )
    parser.add_argument("--format", choices=("text", "json"), default="text", help="report format")
    return parser


def expand(patterns: list[str]) -> list[Path]:
    """Resolve literal paths and shell-style globs into a file list."""
    found: list[Path] = []
    for pattern in patterns:
        candidate = Path(pattern)
        if candidate.is_file():
            found.append(candidate)
            continue
        found.extend(sorted(Path().glob(pattern)))
    return found


def render_text(docs: list[PromptDoc]) -> str:
    lines: list[str] = []
    for doc in docs:
        status = "ok" if doc.ok else f"{len(doc.issues)} issue(s)"
        lines.append(f"{doc.path}: {status}")
        for issue in doc.issues:
            lines.append(f"  {issue.render()}")
    return "\n".join(lines)


def render_json(docs: list[PromptDoc]) -> str:
    payload = [
        {
            "path": str(doc.path),
            "ok": doc.ok,
            "lines": doc.line_count,
            "issues": [
                {
                    "code": issue.code,
                    "line": issue.line,
                    "message": issue.message,
                    "hint": issue.hint,
                }
                for issue in doc.issues
            ],
        }
        for doc in docs
    ]
    return json.dumps(payload, indent=2)


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    config = LintConfig(
        max_tokens=args.max_tokens,
        max_line_len=args.max_line_len,
        allow_duplicate_headings=args.allow_duplicate_headings,
    )
    targets = expand(args.paths)
    if not targets:
        print("promptlint: no prompt files matched", file=sys.stderr)
        return EXIT_USAGE
    docs = [lint_path(path, config) for path in targets]
    report = render_json(docs) if args.format == "json" else render_text(docs)
    print(report)
    return EXIT_ISSUES if any(not doc.ok for doc in docs) else EXIT_OK


if __name__ == "__main__":
    raise SystemExit(main())
