# Note schema (base contract)

Every vault note uses YAML frontmatter. Stable **`id`** values are path-like identifiers (for example `concept/mechanical-royalty`). They do not have to match the file path. **`aliases`** lists the id and the phrases `vault link` matches. Obsidian resolves a wikilink by file path, so the link target is the note's path without `.md`, not the id.

## Required (all kinds)

| Field | Type | Description |
|-------|------|-------------|
| `id` | string | Stable identifier; never change without a redirect note |
| `title` | string | Human-readable title |
| `kind` | enum | `concept` \| `example` \| `edge` \| `moc` \| `source` \| `provision` |
| `first-order` | string | Top-level type folder (e.g. `rights`, `entities`, `actions`) |
| `second-order` | string | Sub-type (e.g. `monetary`, `executive` under `rights/`, or `associative` under `actions/`) |
| `aliases` | list | Alternate link targets and search terms |
| `territory` | string | `global` for concepts; ISO-style region for examples (`US`, `UK`, `EU`) |
| `status` | enum | `draft` \| `reviewed` \| `authoritative` |
| `sources` | list | `id` links to source notes, not raw URLs alone |
| `related` | list | Other `id` values for graph navigation |
| `last-updated` | date | `YYYY-MM-DD` |

## Kind extensions

### `concept`

Territory-agnostic definition. Use `territory: global`.

### `example`

Concrete rate, organization, statute instance, or case. Link upward to a global concept in `related`.

Optional:

| Field | Use |
|-------|-----|
| `implements` | `id` of the concept this example instantiates |

### `edge`

Relationship that deserves sources, dates, or diagram labels. Live under `actions/`

Additional required fields:

| Field         | Type   | Description                                                              |
| ------------- | ------ | ------------------------------------------------------------------------ |
| `edge-type`   | enum   | `regulates`, `licenses`, `collects-for`, `owns`, `pays`, `partners-with` |
| `from`        | string | `id` of source node                                                      |
| `to`          | string | `id` of target node                                                      |
| `enforcement` | id     | How the action is mediated. One of `concept/negociated`, `concept/required`, `concept/regular`, `concept/standard`. `vault validate` errors when it is missing. `vault new` does not ask for it. |

Optional:

| Field         | Description                                       |
| ------------- | ------------------------------------------------- |
| `since`       | Year or ISO date when relationship became salient |
| `until`       | End date if relationship ceased                   |


### `source`

Evidence and reading notes. Path: `sources/{second-order}/{slug}.md`. `second-order` is the folder: `historical`, `summary`, `definitional`, `speculative`, `continuous-feeds`, or `other-web-or-mail`. The sources map stays at `sources/_index.md`.

Additional fields:

| Field | Type |
|-------|------|
| `authority` | `definition` \| `summary` \| `speculation` |
| `url` | Canonical link if applicable |
| `last-checked` | `YYYY-MM-DD` |
| `provisions` | Optional list of `provision` ids for numbered units of this instrument |

`authority` is required. The order in the table is most authoritative first. Any other value fails validation. `vault new` defaults it to `definition`.

### `provision`

One numbered unit of enacted text. A U.S. Code section now; a CFR section later. Path: `sources/provisions/{slug}.md`. Id: `provision/{slug}` (for example `provision/17-usc-102`).

`instrument` points at the `source` reading note for the whole instrument. `last-checked` is the retrieval date (`YYYY-MM-DD`). Both are required. `authority` must not be set. Territory is the territory of the text (`US` for the U.S. Code). `status: draft` is allowed.

The body is the enacted text, then `## Amendments`, then footnote definitions, then `## Changelog`.

A `source` note may list those ids in `provisions`. Each id must be a `provision` whose `instrument` is that source. `provisions` is optional, and it is allowed only on `source` notes. `instrument` is allowed only on `provision` notes.

### Regulations and scheduled change (when `first-order: regulations`)

Optional on those notes:

| Field | Type |
|-------|------|
| `effective` | ISO date |
| `ceases` | ISO date or `null` |
| `change-state` | `active` \| `proposed` \| `scheduled` |

### Subject, use, and sides

`subject` and `use` are required together when any of these hold:

- `kind: edge` and `edge-type` is `licenses` or `pays`
- `first-order: rights` (concepts and examples)
- `first-order: licenses` and `second-order: musical` (concepts under `licenses/musical/`)

| Field | Type | Meaning |
|-------|------|---------|
| `subject` | id, or a list of ids on a rights note | `concept/composition`, `concept/sound-recording`, or both. A musical license or a license/payment edge names exactly one. |
| `use` | id, or a list of ids on a rights note | a note whose `first-order` is `uses`. A musical license or a license/payment edge names exactly one. |

On a use (`first-order: uses`, `kind: concept`), require `sides` instead. Do not also set `subject` or `use`. `sides` is a non-empty list drawn only from those two ids. The uses map (`uses/_index.md`, `kind: moc`) does not carry `subject`, `use`, or `sides`.

A rights note may list more than one `subject` or more than one `use`. Every listed subject must be one of the `sides` on every listed use. A musical license or a license/payment edge stays one subject and one use, and is invalid if that subject is not in the use's `sides`.

On every other note, including a non-musical license (`licenses/nonmusical/`), `subject`, `use`, and `sides` are forbidden. `edge-type` stays `regulates`, `licenses`, `collects-for`, `owns`, `pays`, `partners-with`.

### Enforcement

Every edge records one `enforcement` id. The note it points at has `first-order: enforcements`. Any other note that sets `enforcement` is invalid. A value outside the four ids is invalid.

`vault new` writes an edge without this field. `vault validate` reports the field missing until it is filled in.

## Linking

- In prose: `[[rights/monetary/mechanical-royalty|mechanical royalty]]` (file path, then the visible label).
- Edge filenames: `{edge-type}--{from-slug}--{to-slug}.md` for sortability.
- Each note should include a `## Changelog` section in the body.

```shell
vault link slug --write
```

## Templates

Body headings live in [`../templates/`](../templates/): `concept.md`, `example.md`, `edge.md`, `source.md`, `provision.md`. `vault new` copies that body into the new note and fills the title, date, territory, and edge endpoints. Rights notes, musical license notes, and licenses or payment edges also require `subject` and `use`. A uses note gets `sides` (both subject ids when `--sides` is omitted). A non-musical license does not take `subject` or `use`.

Worked chain demonstrating all four kinds: see [`../example_item.md`](../example_item.md).

## Validation

Path placement rules live in [`rules.yaml`](rules.yaml). From the repo root (after `pip install -e .`):

```bash
vault validate
vault new my-slug -f rights/monetary --kind concept --subject concept/composition --use concept/reproduction --dry-run
vault new issue-sync -f actions/associative --kind edge --edge-type licenses --from entity/publisher --to entity/digital-service-provider --subject concept/composition --use concept/audiovisual --dry-run
vault new remit-mechanicals -f actions/associative --kind edge --edge-type pays --from entity/digital-service-provider --to entity/mechanical-licensing-collective --subject concept/composition --use concept/reproduction --dry-run
vault new my-use -f uses --kind concept --dry-run
vault new my-print-use -f uses --kind concept --sides concept/composition --dry-run
vault new my-license -f licenses/musical --kind concept --subject concept/composition --use concept/reproduction --dry-run
vault new my-likeness -f licenses/nonmusical --kind concept --dry-run
vault new my-source -f sources/definitional --kind source --dry-run
vault link licenses/musical/blanket-license.md
```

Flag-by-flag rules and one example of each case: [`../docs/vault-cli.md`](../docs/vault-cli.md).