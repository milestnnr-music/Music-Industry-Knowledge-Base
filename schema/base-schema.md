# Note schema (base contract)

Every vault note uses YAML frontmatter. Stable **`id`** values are path-like identifiers (for example `concept/mechanical-royalty`). They do not have to match the file path; use **`aliases`** so Obsidian links resolve when you prefer `[[concept/mechanical-royalty]]`.

## Required (all kinds)

| Field | Type | Description |
|-------|------|-------------|
| `id` | string | Stable identifier; never change without a redirect note |
| `title` | string | Human-readable title |
| `kind` | enum | `concept` \| `example` \| `edge` \| `moc` \| `source` |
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
| `enforcement` | enum   | How the relationship or action is mediated; `negociated`, `required`, `regular`                           |

Optional:

| Field         | Description                                       |
| ------------- | ------------------------------------------------- |
| `since`       | Year or ISO date when relationship became salient |
| `until`       | End date if relationship ceased                   |


### `source`

Evidence and reading notes under `sources/`.

Additional fields:

| Field | Type |
|-------|------|
| `authority` | `historical` \| `definitional` \| `speculative` \| `feed` |
| `url` | Canonical link if applicable |
| `last-checked` | `YYYY-MM-DD` |

### Regulations and scheduled change (when `first-order: regulations`)

Optional on those notes:

| Field | Type |
|-------|------|
| `effective` | ISO date |
| `ceases` | ISO date or `null` |
| `change-state` | `active` \| `proposed` \| `scheduled` |

## Linking

- In prose: `[[concept/mechanical-royalty|mechanical royalty]]` (alias) or filename wikilink.
- Edge filenames: `{edge-type}--{from-slug}--{to-slug}.md` for sortability.
- Each note should include a `## Changelog` section in the body.

```shell
vault link slug --write
```

## Templates

Copy from [`../templates/`](../templates/): `concept.md`, `example.md`, `edge.md`, `source.md`.

Worked chain demonstrating all four kinds: see [`../example_item.md`](../example_item.md).

## Validation

Path placement rules live in [`rules.yaml`](rules.yaml). From the repo root (after `pip install -e .`):

```bash
vault validate
vault new my-slug -f rights/monetary --kind concept
vault link rights/monetary/my-slug.md
```

See [`../docs/vault-cli.md`](../docs/vault-cli.md).