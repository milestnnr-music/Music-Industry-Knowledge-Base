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
vault placement licenses/musical
vault link licenses/musical/blanket-license.md
vault link licenses/musical/blanket-license.md --write
vault changelog stamp
vault changelog stamp --write
```

Examples for `vault new`, including required and optional subject flags, are under [`vault new`](#vault-new) below.

### `vault validate`

Every flag is optional. With no flags, the command checks frontmatter, path rules, references, the date order in `changelog/CHANGELOG.md`, and (as a warning) each note's `## Changelog`.

| Flag | Role | What it changes |
|------|------|-----------------|
| `--warnings` | Optional | Warnings fail the command as well as errors |
| `--no-refs` | Optional | Skip id checks. This includes `subject`, `use`, each `sides` entry, `instrument`, each `provisions` entry, whether `use` is a uses note, whether `subject` is one of that use's `sides`, whether `instrument` is a source, and whether each provision's `instrument` is this source. Presence of those fields is still checked. |
| `--no-changelog` | Optional | Skip the per-note `## Changelog` body check. The `changelog/CHANGELOG.md` date order check still runs. |
| `--rules PATH` | Optional | Read path rules from `PATH` instead of `schema/rules.yaml` |
| `--root PATH` | Optional | Vault root. Default is the repository root. |

```bash
vault validate
vault validate --warnings
vault validate --no-refs
vault validate --no-changelog
vault validate --rules schema/rules.yaml --root .
```

### `vault changelog`

Two commands keep the note logs and [changelog/CHANGELOG.md](../changelog/CHANGELOG.md) in step with git. Neither calls a model. Sentences come from the diff: which frontmatter fields changed, which `##` headings changed, or whether the note was created, moved, or deleted. `last-updated` and an existing `## Changelog` section do not count as a change. Only markdown paths that [schema/rules.yaml](../schema/rules.yaml) does not exclude are read. Tooling, docs, and tests do not get a vault row.

`vault changelog hook` is the pre-commit entry. It compares the index to `HEAD` and appends one newest-first bullet on each changed note:

`- 2026-12-16 — Set subject to composition and use to reproduction.`

It also appends one oldest-first row to the vault table for that commit, for example `Updated the mechanical royalty note.` The same sentence can appear on a later commit; that is a second row. A retry of the same commit is not. When the lines are not staged yet, the command exits 1. Stage them and commit again. The next run finds the lines and exits 0.

`vault changelog stamp` walks commits after the last stamp, remembered in gitignored `.vault/changelog-stamp`. For each changelog line that commit added, it appends the short id of that commit: `` `a1b2c3d` ``. Preview is the default. `--write` saves the lines and advances the watermark. `git show a1b2c3d -- path` is the version that introduced the line. The first `--write` also stamps older lines already in the history. Delete `.vault/changelog-stamp` to scan from the beginning again.

```bash
vault changelog hook
vault changelog stamp
vault changelog stamp --write
```

## Pre-commit

After installing the package:

```bash
pip install pre-commit
pre-commit install
```

Hooks run `vault changelog hook`, then `vault validate`, on commit. The changelog hook stops the first attempt when it adds lines. Stage those lines and commit again. Validate then sees the new vault row.

## What is checked

1. **Frontmatter** (Pydantic): required fields per `kind`, `territory` rules, `edge`/`source`/`provision` extensions, conditional `subject` / `use` / `sides`, `id` in `aliases`, id prefix conventions. An `enforcement` value, when present, must be one of the four mode ids, and only an edge may carry it. Kind `provision` is one numbered unit of enacted text at `sources/provisions/{slug}.md`, with id `provision/{slug}`. It requires `instrument` (the `source` reading note for the whole instrument) and `last-checked` (the retrieval date). It must not set `authority`. A `source` requires `authority`: `definition`, `summary`, or `speculation`, most authoritative first. Any other value is invalid. `instrument` is forbidden on every other kind. `provisions` is allowed only on a `source`. A musical license (`first-order: licenses`, `second-order: musical`) requires `subject` and `use`. A non-musical license must not set them.
2. **Path rules**: `first-order`, `second-order`, and allowed `kind` for the file path. `require` on the matched rule, and top-level `edge-requirements`, are enforced. Every edge must have `enforcement`. License and payment edges, and notes under `licenses/musical/`, must also have `subject` and `use`. `sources/provisions/*.md` requires `instrument`. A reading note lives in `sources/historical/`, `sources/summary/`, `sources/definitional/`, `sources/speculative/`, `sources/continuous-feeds/`, or `sources/other-web-or-mail/`. `second-order` is that folder name. `sources/*.md` is the index (`kind: moc`).
3. **References**: `related`, `sources`, `implements`, `from`, `to`, each `subject`, each `use`, `enforcement`, `instrument`, `provisions`, and each `sides` entry point at existing `id`s. Each `use` must be a uses note, and each `subject` must be one of that use's `sides`. A rights note may list several subjects or uses; every subject must be allowed by every listed use. `enforcement` must be an enforcements note. `instrument` must be a `source` note. Each `provisions` id must be a `provision` note whose `instrument` equals this source.
4. **Changelog dates**: when `changelog/CHANGELOG.md` is present, it is a table with `Date` and `Summary` columns. Each date is `YYYY-MM-DD`. Rows run oldest first. A later row with an earlier date is an error. The same date may appear on consecutive rows. A date written as a heading is an error. `--no-changelog` does not skip this check. A vault with no changelog file is left alone.
5. **Warnings**: missing frontmatter, unmatched path rules, missing `## Changelog`.

### `vault new`

Creates a markdown file with **valid frontmatter** for the target folder (`title` empty by default). The body comes from [`templates/{kind}.md`](../templates/) for `concept`, `example`, `edge`, `source`, and `provision`: same headings and prompts as the template, with the date filled in, the top heading taken from `--title` or a readable form of the slug, example territory filled in, and edge endpoints filled in. `moc` has no template file, so those notes get a title heading and `## Changelog`. `--no-changelog` writes frontmatter only.

Pass either `-f` / `--folder` or `-p` / `--path`. The other flags below are required only for the note you are creating.

| Option | When |
|--------|------|
| `-f` / `--folder` | One of `--folder` or `--path` is required. Directory under the vault root (e.g. `rights/monetary`). |
| `-p` / `--path` | One of `--folder` or `--path` is required. Full relative path instead of `folder/slug.md`. |
| `-k` / `--kind` | Optional. `concept`, `example`, `edge`, `source`, `provision`, `moc`. Inferred from the folder when omitted. A `provision` note lives at `sources/provisions/{slug}.md`. |
| `--index` | Optional. Write `folder/_index.md`. |
| `--id` | Optional. Override the stable `id`. |
| `--title` | Optional. Empty by default. |
| `--territory` | Optional. Concepts default to `global`; examples, edges, sources, and provisions default to `US`. |
| `--edge-type`, `--from`, `--to` | Required together for every `edge`. `--edge-type` is `regulates`, `licenses`, `collects-for`, `owns`, `pays`, or `partners-with`. |
| `--subject`, `--use` | Required together for a rights note (`rights/monetary`, `rights/executive`), a musical license (`licenses/musical`), and an edge whose `--edge-type` is `licenses` or `pays`. The command refuses to write the file without both. `--subject` is `concept/composition` or `concept/sound-recording`. `--use` is the id of a note under `uses/`. Repeat either flag on a rights note to list more than one. A musical license or a license/payment edge takes exactly one of each. A non-musical license (`licenses/nonmusical`) must not set them. |
| `--sides` | Optional, and only on a uses concept. Repeat once per subject. Omitted, the note lists both `concept/composition` and `concept/sound-recording`. |
| `--authority` | Optional for a `source`. One of `definition`, `summary`, `speculation`, most authoritative first. Default `definition`. |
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

**Rights note, more than one subject or use.** Repeat the flag. Every subject must be allowed by every use. This is the statutory reproduction right, which 17 U.S.C. § 106(1) grants for every copyrighted work.

```bash
vault new reproduction-right -f rights/executive --kind concept \
  --subject concept/composition \
  --subject concept/sound-recording \
  --use concept/reproduction \
  --dry-run
```

**Musical license.** Same flags. The file lands in `licenses/musical/` with `first-order: licenses` and `second-order: musical`.

```bash
vault new blanket-license -f licenses/musical --kind concept \
  --subject concept/composition \
  --use concept/reproduction \
  --dry-run
```

**Non-musical license.** `--subject` and `--use` are refused. The file lands in `licenses/nonmusical/`.

```bash
vault new likeness -f licenses/nonmusical --kind concept --dry-run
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
vault new some-statute -f sources/definitional --kind source --dry-run
vault new a-blog-post -f sources/summary --kind source --authority summary --dry-run
vault new 2026-12-07-headline -f inbox --inbox --dry-run
```

**Id defaults:** `concept/{slug}` (or `entity/{slug}` for org-type stubs under `entities/organizations/`), `example/{slug}`, `edge/{slug}`, `source/{slug}`, `provision/{slug}`, `moc/...` from path (`moc/org-type-label`, etc.).

Kind `provision` is one numbered unit of enacted text. The file path is `sources/provisions/{slug}.md`. `instrument` names the source reading note for that instrument, and `last-checked` is the retrieval date. There is no flag for `instrument`. `vault new` checks frontmatter before it writes, so that field has to be present for the note to validate.

**Edge filenames** follow `{edge-type}--{from-slug}--{to-slug}.md` when `-f actions/associative` and endpoints are set.

### `vault link`

Reads one note and turns plaintext titles, aliases, and ids of other notes into Obsidian links. The target is the note's vault path without `.md`, and the label is the original prose: `[[objects/digital/composition|musical work]]`. Obsidian treats the text before `|` as a file path, so an id such as `concept/composition` looks for a file that is not there. `related` and `sources` still store the id. The note must be one that `vault validate` checks, and it must currently have no errors. Targets are that same set of passing notes.

Matching is case-insensitive and exact: whole words and whole phrases, with no plural or possessive variants. The longest match wins. A content note wins over a `moc` that shares the same text. If two content notes still match, that span stays plain text and the summary lists the ids. The main title, any line that starts with a single `#`, is left alone. Mentions of the file itself are left alone. Existing wikilinks, embeds, markdown links, inline code, fenced code, and `http(s)` URLs are left alone.

The default is a preview (unified diff and a summary). `--write` updates the body and appends newly linked ids, in order of first appearance. A `provision` id is appended to `sources`. Every other kind is appended to `related`. Other frontmatter lines, including `last-updated`, stay as they are. Running the command again changes nothing.

The command refuses a note that `vault validate` already rejects. Each entry in `sources` and `related` is a note id, such as `provision/17-usc-102` or `source/copyright-act-us-1976`, not a file path such as `sources/definitional/copyright-act-us-1976`. For a statute, leave `sources` empty, write the citation in the prose, and run `vault link` with `--write`. The command fills in the provision id.

More than one source has to be a YAML list. A single id on the `sources:` line is a string, and `--write` cannot add further ids beside it. Use a block list, including when there is only one id today:

```yaml
sources:
  - source/copyright-act-us-1976
  - provision/17-usc-106
```

An empty list is `sources: []`. `related` uses the same shape.

A provision is matched on its aliases and its id, not on its title, so a caption such as "Definitions" stays plain text.

**How to cite a section.** Write the title, the code, the section sign, and the section number. Any of these match the same note, and the link label keeps the spelling you typed:

- `17 U.S.C. § 102`
- `17 U.S.C § 102` (no period after the C)
- `17 USC § 102`
- `17 U.S.C. §102` (no space after the section sign)

A designation follows the section number and becomes the heading. `17 U.S.C § 102(a)(7)` links to `sources/provisions/17-usc-102#(a)(7)`, the file path plus the heading. A defined term works the same way when it is quoted in parentheses and that text is a heading in the section: `17 U.S.C. § 101 ("created")` links to `sources/provisions/17-usc-101#created`. The fragment uses the heading's own spelling. The word "created" with no citation stays plain text. A quoted term that is not a heading stays outside the link. A citation with no designation uses that same file path, `[[sources/provisions/17-usc-102|17 U.S.C. § 102]]`. `sources` still records the id `provision/17-usc-102`. One space before `(a)(7)` is fine. Running `vault link --write` again rewrites an older id link to the file path. `§ 102` alone, `Section 102`, and `section 102 of the Copyright Act` stay plain text, because those strings are not unique once a second title or the C.F.R. is in the vault. The same shapes work for a C.F.R. provision (`37 C.F.R. § 210`, `37 CFR § 210`). The provision note has to exist first. `vault sync` creates the Title 17 notes.

### `vault sync`

Reads the `provisions` list on a source note and writes or refreshes each provision from the current official U.S. Code. The code token in the id selects the fetcher. Only `usc` is implemented. An id such as `provision/37-cfr-385-21` stops with an error.

```bash
vault sync source/copyright-act-us-1976
```

The downloaded title XML is cached under `.vault/usc`. Pass `--cache` to use another directory. The first write sets `status: draft`. A later run keeps the existing status and any extra aliases. `last-checked` moves forward on every run. The note's `## Changelog` gains a line only when the enacted text, amendments, or footnotes changed.

### `vault placement`

Shows allowed `kind` values and inferred `first-order` / `second-order` for a folder (uses a probe path from [schema/rules.yaml](../schema/rules.yaml)).