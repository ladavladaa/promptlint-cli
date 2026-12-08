# promptlint-cli

Prompt files for RPC routing agents grow by accretion: a heading loses its
body during a refactor, two sections end up with the same name, one paragraph
turns into a 300 character line. promptlint-cli walks a markdown prompt and
reports those problems before the file reaches a model.

Source: https://github.com/ladavladaa/promptlint-cli

## Checks

- `PL001` empty section, a heading followed only by blank lines
- `PL002` duplicate heading, compared case-insensitively and trimmed
- `PL003` long line, anything above `--max-line-len` (default 120)
- `PL004` token budget, word count times 1.35 above `--max-tokens`

## Usage

```console
$ promptlint prompts/*.md --max-tokens 800
prompts/routing.md: 2 issue(s)
  PL001 line 12: section 'Fallbacks' has no body (add a sentence or drop the heading)
  PL003 line 31: line is 187 chars, limit 120 (wrap the paragraph)
prompts/endpoints.md: ok
```

Exit codes: `0` clean, `1` findings, `2` nothing matched. Add `--format json`
for a report keyed by `path`, `ok`, `lines` and `issues`.

## Edge cases

- A file without any `#` heading is reported clean; only sections are inspected.
- Setext headings are not parsed, so write `## Section`, not an underline.
- Duplicate detection trims padding and ignores case, so `## Rules` and
  `## rules` collide.
- `--allow-duplicate-headings` silences `PL002` for prompt sets that repeat
  `## Rules` on purpose.
- Token counts are word estimates, not tokenizer output, so keep headroom.

## Tests

```console
python -m unittest discover -s tests
```
