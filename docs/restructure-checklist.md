# Vault restructure checklist

Use this when you **rename folders**, **add or remove category paths**, or **move notes** so lint, scaffolding, and links stay consistent.

Paths (where a file lives) and **`id`** (stable graph identity) are related but not the same—both need attention.

## 1. Classify the change

| Change type | Example | Main risk |
|-------------|---------|-----------|
| Rename or move a folder | `rights/monetary` → `rights/compensation` | Path rules + `first-order` / `second-order` on every note in that tree |
| Add or remove a subfolder | New `rights/executive` | [`schema/rules.yaml`](../schema/rules.yaml), [spec](../spec.md), tests |
| Move notes only | Concept into a deeper folder | Path lint; wikilinks by filename |
| Rename a file | `mechanical-royalty.md` | Obsidian links by filename; **`id` can stay** if aliases are unchanged |

**Default strategy:** move files, keep **`id` and `aliases`** stable, and only add a stub at the old path if you must preserve filename-based links.

## 2. Human sources of truth

- [spec.md](../spec.md) — ontology and folder meaning
- [schema/base-schema.md](../schema/base-schema.md) — frontmatter contract
- [changelog/CHANGELOG.md](../changelog/CHANGELOG.md) — short “restructured …” entry for readers

## 3. Machine rules (lint and scaffolding)

- [schema/rules.yaml](../schema/rules.yaml)
  - Add, update, or remove `match` rules (**first match wins**—list **more specific** patterns above generic ones).
  - Set `first-order`, `second-order` or `second-order_from_segment`, and allowed `kinds`.
  - `require` on a path rule, and top-level `edge-requirements`, are enforced. `edge-requirements.require` applies to every edge. `edge-requirements.require-when` applies to the edge types in `when-edge-type`.
  - Remove catch-all rules that still allow folders you intend to retire.
- Verify placement before bulk moves:

  ```bash
  vault placement <folder/path>
  vault placement <folder> --index   # for _index.md locations
  ```

- [tools/vault/scaffold.py](../tools/vault/scaffold.py) — update only when defaults are path-specific:
  - `_org_folder_singular` (org subfolder → `moc/org-type-*`)
  - `default_moc_id`, `default_id` (e.g. `entities/organizations/*.md` → `entity/{slug}`)
  - `_fallback_second_order` (inbox → `raw`; a source note takes its second-order from `sources/{type}/`)
- [tests/test_scaffold.py](../tests/test_scaffold.py) — add or adjust placement tests

## 4. Per-note updates (moved or reclassified notes)

For each affected markdown note (not excluded paths like `templates/`, `docs/`):

- [ ] `first-order` matches the top-level folder (`rights`, `entities`, …)
- [ ] `second-order` matches the type subfolder (`monetary`, `executive`, `associative`, …)
- [ ] `kind` is allowed at that path (`vault validate`)
- [ ] `id` — prefer unchanged; if changed, update **all** references or use aliases + redirect
- [ ] `aliases` includes the current `id` (required by the linter)
- [ ] `related`, `sources`, `from`, `to`, `implements` point at existing ids
- [ ] `## Changelog` records the move
- [ ] `vault new … -f <new/folder> --dry-run` once to confirm scaffolding matches intent

## 5. MOCs, hubs, and navigation

- `**/_index.md` — `kind: moc`, correct `first-order` / `second-order`, links to children
- [networks/*.md](../networks/) — use **`id`-based** `related:` and wikilinks, not obsolete path strings
- [example_item.md](../example_item.md), [README.md](../README.md), [vault-cli.md](vault-cli.md) — example paths in commands

## 6. Wikilinks (Obsidian)

- Links by **alias / id** (`[[concept/mechanical-royalty]]`) — survive moves if `id` / `aliases` are unchanged
- Links by **path or filename** — break on move; search for the old folder or `[[old/path`
- Spot-check **backlinks** and Canvas after large moves

## 7. Templates

- [templates/](../templates/) — embedded `first-order` / `second-order`; align with the new layout or rely on `vault new` for new notes

## 8. Verify

```bash
vault validate
vault validate --warnings   # stricter: changelog, unmatched paths
pytest
```

Pre-commit runs `vault validate`; avoid committing until errors are resolved (or fix refs in a immediate follow-up if you temporarily use `--no-refs` locally).

## 9. Future tooling (when added)

If you add graph export, file watchers, or network hub sync:

- Regenerated `graph/*.json`
- Edge `networks:` fields and Mermaid hubs under `networks/`
- Any script globs that assume old paths

## 10. Suggested order of work

1. Update **spec** and **rules.yaml** (and scaffold / tests if needed).
2. Run **`vault placement`** (and a dry-run **`vault new`**) on new paths.
3. Move or rename files; batch-update **frontmatter** (`first-order`, `second-order`; not necessarily `id`).
4. Grep for **old paths** in `related`, prose, README, hubs.
5. Fix refs until **`vault validate`** passes.
6. Update **MOCs** and **CHANGELOG**.
7. **`pytest`** + Obsidian backlink spot-check on one hub note.

## What enforces structure today

| Piece | Role |
|-------|------|
| [schema/rules.yaml](../schema/rules.yaml) | Path ↔ `first-order`, `second-order`, `kind` |
| [tools/vault/models.py](../tools/vault/models.py) | Frontmatter shapes and `kind` rules |
| `vault validate` | Unknown ids in `related` / `sources` / `from` / `to` / `implements` |
| [tools/vault/scaffold.py](../tools/vault/scaffold.py) | Defaults for **new** notes via `vault new` |

See also [vault-cli.md](vault-cli.md).