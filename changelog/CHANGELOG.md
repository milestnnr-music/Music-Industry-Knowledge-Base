# Changelog (knowledge base)

User-facing summary of meaningful changes to the industry model in this vault—not every git commit. Per-note history stays in each note’s `## Changelog` section.

## 2026-12-07

- Operational scaffold: `inbox/`, `sources/` index, `networks/` hubs, `changelog/`, and organization subfolders under `entities/organizations/`.
- Content spine seeds: mechanical royalty chain (see [example_item.md](../example_item.md)).

## 2026-12-11

- Package **0.2.0**. A use is an activity, and it lists which copyrights that activity can attach to: reproduction, performance, and audiovisual apply to both composition and sound recording; print publication applies to the composition only.
- A rights note, and an action that licenses or pays under a license, records one `subject` and one `use`. The mechanical royalty, the blanket license, the MLC license, and the DSP mechanical payment are reproduction of a composition. The blanket license is a catalog grant of that use.
- `vault new` requires `--subject` and `--use` for those notes. A use note accepts `--sides` and otherwise lists both copyrights. `vault validate` checks that the subject is one the use allows.
- Added a Copyright Alliance source note on licenses and royalties.
- Package **0.3.0**. Every action records one enforcement mode: negociated, required, regular, or standard. `vault validate` errors when `enforcement` is missing. `vault new` does not ask for it. The MLC license and the DSP mechanical payment are `required`.

## 2026-12-09

- Addition to vault CLI - `link` auto detects references to entities and concepts, links them
- Addition of TODO list + Development path
- Specification of enforcement and music usage data types

## Template (monthly)

### YYYY-MM

- **Added:** …
- **Updated:** …
- **Regulatory / scheduled:** … (link notes with `change-state: proposed` or `scheduled`)
