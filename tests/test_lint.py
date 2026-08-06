import json
import tempfile
import unittest
from pathlib import Path

from promptlint.cli import main, render_json
from promptlint.lint import estimate_tokens, lint_path, lint_text, parse_sections
from promptlint.model import LintConfig

SAMPLE = """# System prompt

You route requests to RPC endpoints.

## Rules

- answer briefly

## Rules

- never invent endpoints

## Fallbacks

"""


class ParseSectionsTest(unittest.TestCase):
    def test_collects_headings_and_levels(self):
        sections = parse_sections(SAMPLE)
        self.assertEqual(
            [section.heading for section in sections],
            ["System prompt", "Rules", "Rules", "Fallbacks"],
        )
        self.assertEqual(sections[0].level, 1)
        self.assertEqual(sections[1].level, 2)

    def test_body_lines_are_kept_raw(self):
        sections = parse_sections(SAMPLE)
        self.assertEqual(sections[1].body, ("", "- answer briefly", ""))


class LintRulesTest(unittest.TestCase):
    def test_empty_section_flagged(self):
        doc = lint_text(Path("prompt.md"), SAMPLE, LintConfig())
        self.assertIn("PL001", [issue.code for issue in doc.issues])

    def test_duplicate_heading_flagged(self):
        doc = lint_text(Path("prompt.md"), SAMPLE, LintConfig())
        duplicates = [issue for issue in doc.issues if issue.code == "PL002"]
        self.assertEqual(len(duplicates), 1)
        self.assertEqual(duplicates[0].line, 9)

    def test_duplicates_allowed_by_config(self):
        config = LintConfig(allow_duplicate_headings=True)
        doc = lint_text(Path("prompt.md"), SAMPLE, config)
        self.assertNotIn("PL002", [issue.code for issue in doc.issues])

    def test_long_line_flagged(self):
        text = "# Title\n\n" + "word " * 40 + "\n"
        doc = lint_text(Path("prompt.md"), text, LintConfig(max_line_len=60))
        self.assertIn("PL003", [issue.code for issue in doc.issues])

    def test_token_budget_flagged(self):
        text = "# Title\n\n" + "token " * 100 + "\n"
        doc = lint_text(Path("prompt.md"), text, LintConfig(max_tokens=50))
        self.assertIn("PL004", [issue.code for issue in doc.issues])

    def test_clean_document_has_no_issues(self):
        doc = lint_text(Path("prompt.md"), "# Title\n\nShort body.\n", LintConfig())
        self.assertTrue(doc.ok)


class TokenEstimateTest(unittest.TestCase):
    def test_counts_words_with_ratio(self):
        self.assertGreaterEqual(estimate_tokens("one two three"), 4)


class CliTest(unittest.TestCase):
    def test_json_report_shape(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "prompt.md"
            path.write_text("# Title\n\n## Fallbacks\n", encoding="utf-8")
            doc = lint_path(path, LintConfig())
            payload = json.loads(render_json([doc]))
        self.assertFalse(payload[0]["ok"])
        self.assertEqual(payload[0]["issues"][0]["code"], "PL001")

    def test_unmatched_glob_exits_two(self):
        self.assertEqual(main(["--format", "json", "missing/*.md"]), 2)

    def test_findings_exit_one(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "prompt.md"
            path.write_text("# Title\n\n## Fallbacks\n", encoding="utf-8")
            self.assertEqual(main([str(path)]), 1)

    def test_clean_file_exits_zero(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "prompt.md"
            path.write_text("# Title\n\nShort body.\n", encoding="utf-8")
            self.assertEqual(main([str(path)]), 0)
