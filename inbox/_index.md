---
id: moc/inbox
title: Inbox
kind: moc
first-order: inbox
second-order: pipeline
aliases:
  - moc/inbox
territory: global
status: draft
sources: []
related:
  - moc/sources
  - changelog/CHANGELOG
last-updated: 2026-12-07
---

# Inbox

Raw captures from RSS, email, web clips, and trade press—**triage before** they become typed notes.

## Pipeline

```
Clip → inbox/YYYY-MM-DD-slug.md
  → junk | concept stub | example stub | edge stub | changelog only
  → promote to typed note OR ## Changelog on an existing note
```

## New inbox note (minimal frontmatter)

```yaml
id: inbox/YYYY-MM-DD-short-slug
title: Short headline
kind: example
first-order: inbox
second-order: raw
territory: US
status: inbox
confidence: low
promoted-to: []
sources: []
related: []
last-updated: 2026-12-07
```

Set `status: inbox` (and optional `confidence: low`, `promoted-to: []`) until promoted; then move distilled facts into a note under the proper folder and archive or delete the inbox file.

## Open inbox items

_Add links here after weekly triage, or query Obsidian Bases on `first-order: inbox` and `status: inbox`._

## Changelog

- 2026-12-07 — Inbox MOC and pipeline scaffold.