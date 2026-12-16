---
name: session-changelog
description: Append one factual row to changelog/CHANGELOG.md for tooling changes (Python, schema rules, tests, CLI docs), then commit and push only those files. Use when the user asks to update the changelog for code or rules. Note edits are recorded by vault changelog hook, not this skill.
disable-model-invocation: true
---

# Session changelog

Use this only for tooling. `vault changelog hook` already records note edits. Do not summarize notes, and do not edit a note's `## Changelog`.

Tooling is Python under `tools/`, tests, `schema/` rules, note templates, CLI docs, `pyproject.toml`, and `.pre-commit-config.yaml`. If this session did not change any of those, do not add a row and do not commit.

## Changelog

Edit only `changelog/CHANGELOG.md`, and only to record the tooling.

Append one row at the end of the Date / Summary table. Dates are `YYYY-MM-DD`, oldest first. A later row with an earlier date fails `vault validate`.

Match the hook's row shape. One factual sentence, ending in a period. No file list, no bold, no second sentence.

```markdown
| 2026-12-16 | Updated changelog stamp. |
| 2026-12-16 | Added a path rule for provisions. |
```

Start with Added, Updated, Moved, or Removed, and name the tool or rule. Do not put a commit id in the cell. `vault changelog stamp` adds that after the commit exists.

If this session already has a tooling row for today, rewrite that cell instead of adding another. Leave note rows the hook wrote, older dates, and existing commit ids alone.

## Commit and push

Commit and push only the tooling files from this session, plus `changelog/CHANGELOG.md`. Leave note edits and other dirty files unstaged. Do not commit secrets.

1. In parallel, run `git status`, `git diff` (staged and unstaged), and `git log -8 --oneline`.
2. Stage only those tooling paths and `changelog/CHANGELOG.md`.
3. Commit with a one-sentence message in the style of recent log lines, focused on why. Pass it with a heredoc. Do not change git config, skip hooks, or force-push.
4. Push the current branch (`git push`, or `git push -u origin HEAD` if it has no upstream).
5. Run `git status` and report the commit and the files left unstaged.
