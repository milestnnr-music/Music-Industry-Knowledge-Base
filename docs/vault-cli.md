# Vault CLI

Lint, scaffold, and inspect notes against [schema/base-schema.md](../schema/base-schema.md) and [schema/rules.yaml](../schema/rules.yaml). When changing folders, use [restructure-checklist.md](restructure-checklist.md).

## Setup

```bash
cd "/Users/milestanner/Desktop/Music Industry Knowledge Base"
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
```

## Quick shell access (alias)

Add to `~/.zshrc` (adjust the path if the folder moves):

```bash
export MUSIC_KB="/Users/milestanner/Desktop/Music Industry Knowledge Base"
alias mkb='source "$MUSIC_KB/bin/enter"'
```

Then open a terminal, run **`mkb`** once: you land in the repo with the venv active. Use `vault`, `pytest`, etc.

**Without activating the venv** (e.g. one-off from Obsidian Shell commands):

```bash
"$MUSIC_KB/bin/vault" validate
```

Or rely on the repo scripts directly:

```bash
source "/Users/milestanner/Desktop/Music Industry Knowledge Base/bin/enter"
./bin/vault validate
```

`bin/enter` must be **sourced** (`source bin/enter`), not executed as `./bin/enter`.

## Run

```bash
vault validate
vault placement rights/monetary
vault new performance-royalty -f rights/monetary --kind concept --dry-run
vault new 2026-12-07-headline -f inbox --inbox
vault link rights/monetary/blanket-license.md
vault link rights/monetary/blanket-license.md --write
```

### `vault validate`

Options:

- `--warnings` — treat warnings as failures (useful in CI)
- `--no-refs` — skip unknown `related` / `sources` / `from` / `to` checks
- `--no-changelog` — skip `## Changelog` body check

## Pre-commit

After installing the package:

```bash
pip install pre-commit
pre-commit install
```

Hooks run `vault validate` on commit.

## What is checked

1. **Frontmatter** (Pydantic): required fields per `kind`, `territory` rules, `edge`/`source` extensions, `id` in `aliases`, id prefix conventions.
2. **Path rules**: `first-order`, `second-order`, and allowed `kind` for the file path.
3. **References**: `related`, `sources`, `implements`, `from`, `to` point at existing `id`s.
4. **Warnings**: missing frontmatter, unmatched path rules, missing `## Changelog`.

### `vault new`

Creates a markdown file with **valid frontmatter** for the target folder (`title` empty by default, and an empty `## Changelog` section unless `--no-changelog`).

| Option | Purpose |
|--------|---------|
| `-f` / `--folder` | Directory under vault root (e.g. `entities/organizations/publishers`) |
| `-p` / `--path` | Full relative path instead of `folder/slug.md` |
| `-k` / `--kind` | `concept`, `example`, `edge`, `source`, `moc` (inferred when possible) |
| `--index` | Write `folder/_index.md` |
| `--id` | Override stable `id` |
| `--edge-type`, `--from`, `--to` | Required for `edge` notes |
| `--authority` | For `source` notes (default `definitional`) |
| `--inbox` | Inbox capture (`status: inbox`, `confidence: low`) |
| `--no-changelog` | Skip body (no `## Changelog` until you add it) |
| `--dry-run` | Print YAML + body without writing |
| `--force` | Overwrite existing file |

**Id defaults:** `concept/{slug}` (or `entity/{slug}` for org-type stubs under `entities/organizations/`), `example/{slug}`, `edge/{slug}`, `source/{slug}`, `moc/...` from path (`moc/org-type-label`, etc.).

**Edge filenames** follow `{edge-type}--{from-slug}--{to-slug}.md` when `-f actions/associative` and endpoints are set.

### `vault link`

Reads one note and turns plaintext titles, aliases, and ids of other notes into Obsidian links of the form `[[id|original prose]]`. The note must be one that `vault validate` checks, and it must currently have no errors. Targets are that same set of passing notes.

Matching is case-insensitive and exact: whole words and whole phrases, with no plural or possessive variants. The longest match wins. A content note wins over a `moc` that shares the same text. If two content notes still match, that span stays plain text and the summary lists the ids. The main title, any line that starts with a single `#`, is left alone. Mentions of the file itself are left alone. Existing wikilinks, embeds, markdown links, inline code, fenced code, and `http(s)` URLs are left alone.

The default is a preview (unified diff and a summary). `--write` updates the body and appends newly linked ids to `related`, in order of first appearance. Other frontmatter lines, including `last-updated`, stay as they are. Running the command again changes nothing.

### `vault placement`

Shows allowed `kind` values and inferred `first-order` / `second-order` for a folder (uses a probe path from [schema/rules.yaml](../schema/rules.yaml)).