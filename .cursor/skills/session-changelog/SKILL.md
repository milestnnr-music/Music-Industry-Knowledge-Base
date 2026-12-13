---
name: session-changelog
description: Append a one- or two-line summary to changelog/CHANGELOG.md, then commit and push only files changed in the current session. Use when the user asks to update the knowledge-base changelog and commit or push this session's work.
disable-model-invocation: true
---

# Session changelog

Update changelog/CHANGELOG.md with a concise, 1 or 2 line update. Then commit and push only the changes made in this current session, with an appropriate commit name.

## Changelog

Edit only `changelog/CHANGELOG.md`.

The file is a user-facing summary of meaningful changes to the industry model, not a list of git commits or files. Per-note history stays in each note's `## Changelog`.

Dated sections use `## YYYY-MM-DD` and sit above `## Template (monthly)`, oldest first. If today's section exists, add the lines there. If it does not, add a new section immediately above `## Template (monthly)`.

Write 1 or 2 bullets in the same voice as the surrounding entries. Do not edit older dates or the Template section.

## Commit and push

Commit and push only files changed in this conversation. Leave other dirty files unstaged. Do not commit secrets.

1. In parallel, run `git status`, `git diff` (staged and unstaged), and `git log -8 --oneline`.
2. Stage only the session paths, including `changelog/CHANGELOG.md`.
3. Commit with a one-sentence message in the style of recent log lines, focused on why. Pass it with a heredoc. Do not change git config, skip hooks, or force-push.
4. Push the current branch (`git push`, or `git push -u origin HEAD` if it has no upstream).
5. Run `git status` and report the commit and the files left unstaged.
