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
vault link rights/monetary/blanket-license.md
vault link rights/monetary/blanket-license.md --write
```

Examples for `vault new`, including required and optional subject flags, are under [`vault new`](#vault-new) below.

### `vault validate`

Every flag is optional. With no flags, the command checks frontmatter, path rules, references, and (as a warning) `## Changelog`.

| Flag | Role | What it changes |
|------|------|-----------------|
| `--warnings` | Optional | Warnings fail the command as well as errors |
| `--no-refs` | Optional | Skip id checks. This includes `subject`, `use`, each `sides` entry, whether `use` is a uses note, and whether `subject` is one of that use's `sides`. Presence of those fields is still checked. |
| `--no-changelog` | Optional | Skip the `## Changelog` body check |
| `--rules PATH` | Optional | Read path rules from `PATH` instead of `schema/rules.yaml` |
| `--root PATH` | Optional | Vault root. Default is the repository root. |

```bash
vault validate
vault validate --warnings
vault validate --no-refs
vault validate --no-changelog
vault validate --rules schema/rules.yaml --root .
```

## Pre-commit

After installing the package:

```bash
pip install pre-commit
pre-commit install
```

Hooks run `vault validate` on commit.

## What is checked

1. **Frontmatter** (Pydantic): required fields per `kind`, `territory` rules, `edge`/`source` extensions, conditional `subject` / `use` / `sides`, `id` in `aliases`, id prefix conventions. An `enforcement` value, when present, must be one of the four mode ids, and only an edge may carry it.
2. **Path rules**: `first-order`, `second-order`, and allowed `kind` for the file path. `require` on the matched rule, and top-level `edge-requirements`, are enforced. Every edge must have `enforcement`. License and payment edges must also have `subject` and `use`.
3. **References**: `related`, `sources`, `implements`, `from`, `to`, `subject`, `use`, `enforcement`, and each `sides` entry point at existing `id`s. `use` must be a uses note, and `subject` must be one of that use's `sides`. `enforcement` must be an enforcements note.
4. **Warnings**: missing frontmatter, unmatched path rules, missing `## Changelog`.

### `vault new`

Creates a markdown file with **valid frontmatter** for the target folder (`title` empty by default). The body comes from [`templates/{kind}.md`](../templates/) for `concept`, `example`, `edge`, and `source`: same headings and prompts as the template, with the date filled in, the top heading taken from `--title` or a readable form of the slug, example territory filled in, and edge endpoints filled in. `moc` has no template file, so those notes get a title heading and `## Changelog`. `--no-changelog` writes frontmatter only.

Pass either `-f` / `--folder` or `-p` / `--path`. The other flags below are required only for the note you are creating.

| Option | When |
|--------|------|
| `-f` / `--folder` | One of `--folder` or `--path` is required. Directory under the vault root (e.g. `rights/monetary`). |
| `-p` / `--path` | One of `--folder` or `--path` is required. Full relative path instead of `folder/slug.md`. |
| `-k` / `--kind` | Optional. `concept`, `example`, `edge`, `source`, `moc`. Inferred from the folder when omitted. |
| `--index` | Optional. Write `folder/_index.md`. |
| `--id` | Optional. Override the stable `id`. |
| `--title` | Optional. Empty by default. |
| `--territory` | Optional. Concepts default to `global`; examples, edges, and sources default to `US`. |
| `--edge-type`, `--from`, `--to` | Required together for every `edge`. `--edge-type` is `regulates`, `licenses`, `collects-for`, `owns`, `pays`, or `partners-with`. |
| `--subject`, `--use` | Required together for a rights note (`rights/monetary`, `rights/executive`) and for an edge whose `--edge-type` is `licenses` or `pays`. The command refuses to write the file without both. They are stored as the ids you pass. `--subject` is `concept/composition` or `concept/sound-recording`. `--use` is the id of a note under `uses/`. |
| `--sides` | Optional, and only on a uses concept. Repeat once per subject. Omitted, the note lists both `concept/composition` and `concept/sound-recording`. |
| `--authority` | Optional for a `source`. One of `historical`, `definitional`, `speculative`, `feed`. Default `definitional`. |
| `--inbox` | Optional. Inbox capture (`status: inbox`, `confidence: low`). |
| `--no-changelog` | Optional. Frontmatter only; skip the template body. |
| `--dry-run` | Optional. Print the file without writing it. |
| `--force` | Optional. Overwrite an existing file. |
| `--root PATH` | Optional. Vault root. Default is the repository root. |

`vault new` checks this note's frontmatter before writing. It does not read the rest of the vault, so a `use` id that does not exist, or a `subject` the use does not allow, is caught later by `vault validate`.

An edge is written without `enforcement`. There is no flag for it. Add the field on the note, using `concept/negociated`, `concept/required`, `concept/regular`, or `concept/standard`. `vault validate` errors until that field is present and points at an enforcements note.

**Rights note.** `--subject` and `--use` are required.

```bash
vault new performance-royalty -f rights/monetary --kind concept \
  --subject concept/composition \
  --use concept/performance \
  --dry-run
```

**License edge.** `--edge-type`, `--from`, `--to`, `--subject`, and `--use` are required. With `--folder` and those endpoints set, the filename becomes `{edge-type}--{from-slug}--{to-slug}.md`. The slug argument is still required and becomes the default `id` (`edge/{slug}`) unless you pass `--id`.

```bash
vault new issue-sync -f actions/associative --kind edge \
  --edge-type licenses \
  --from entity/publisher \
  --to entity/digital-service-provider \
  --subject concept/composition \
  --use concept/audiovisual \
  --dry-run
```

**Payment edge.** Same flags. Set `--edge-type` to `pays`.

```bash
vault new remit-mechanicals -f actions/associative --kind edge \
  --edge-type pays \
  --from entity/digital-service-provider \
  --to entity/mechanical-licensing-collective \
  --subject concept/composition \
  --use concept/reproduction \
  --dry-run
```

**Use, both copyrights.** `--sides` can be omitted. The file lists `concept/composition` and `concept/sound-recording`.

```bash
vault new reproduction -f uses --kind concept --dry-run
```

**Use, one copyright.** Pass `--sides` once for each allowed subject.

```bash
vault new print-publication -f uses --kind concept \
  --sides concept/composition \
  --dry-run
```

The two use commands above are dry-runs of notes already in the vault. Dropping `--dry-run` stops because those files exist.

**Other notes.** An edge whose `--edge-type` is `regulates`, `collects-for`, `owns`, or `partners-with` takes `--edge-type`, `--from`, and `--to` only. `--subject`, `--use`, and `--sides` apply to the cases above.

```bash
vault new 2026-12-07-headline -f inbox --inbox --dry-run
```

**Id defaults:** `concept/{slug}` (or `entity/{slug}` for org-type stubs under `entities/organizations/`), `example/{slug}`, `edge/{slug}`, `source/{slug}`, `moc/...` from path (`moc/org-type-label`, etc.).

**Edge filenames** follow `{edge-type}--{from-slug}--{to-slug}.md` when `-f actions/associative` and endpoints are set.

### `vault link`

Reads one note and turns plaintext titles, aliases, and ids of other notes into Obsidian links of the form `[[id|original prose]]`. The note must be one that `vault validate` checks, and it must currently have no errors. Targets are that same set of passing notes.

Matching is case-insensitive and exact: whole words and whole phrases, with no plural or possessive variants. The longest match wins. A content note wins over a `moc` that shares the same text. If two content notes still match, that span stays plain text and the summary lists the ids. The main title, any line that starts with a single `#`, is left alone. Mentions of the file itself are left alone. Existing wikilinks, embeds, markdown links, inline code, fenced code, and `http(s)` URLs are left alone.

The default is a preview (unified diff and a summary). `--write` updates the body and appends newly linked ids to `related`, in order of first appearance. Other frontmatter lines, including `last-updated`, stay as they are. Running the command again changes nothing.

### `vault placement`

Shows allowed `kind` values and inferred `first-order` / `second-order` for a folder (uses a probe path from [schema/rules.yaml](../schema/rules.yaml)).