# Worked example chain

This vault uses typed markdown notes with YAML frontmatter. The placeholder frontmatter that used to live in this file has been replaced by a **full chain** you can click through in Obsidian.

## Schema

- **Base contract:** [schema/base-schema.md](schema/base-schema.md)
- **Templates:** [templates/concept.md](templates/concept.md), [templates/example.md](templates/example.md), [templates/edge.md](templates/edge.md), [templates/source.md](templates/source.md)

## Mechanical royalty chain (concept → example → edge)

Read in this order:

| Step | Kind    | Note                                   | Role                              |                                              |
| ---- | ------- | -------------------------------------- | --------------------------------- | -------------------------------------------- |
| 1    | source  | [[sources/definitional/copyright-act-us-1976|copyright-act-us-1976]]       | U.S. Copyright Act of 1976]]      | Evidence for definitions and U.S. framing    |
| 2    | concept | [[concept/mechanical-royalty]]           | Mechanical royalty]]              | Global definition and scope                  |
| 3    | example | [[example/us-statutory-mechanical-rate | U.S. statutory mechanical rate]]  | Territory-specific rate instance             |
| 4    | edge    | [[edge/dsp-remits-mechanicals-mlc      | DSP → MLC mechanical remittance]] | Labeled relationship for networks / diagrams |

Supporting stubs linked from the chain:

- [[concept/composition]], [[concept/sound-recording]]
- [[entity/digital-service-provider]], [[entity/mechanical-licensing-collective]]

## Frontmatter sample (concept)

```yaml
id: concept/mechanical-royalty
title: Mechanical royalty
kind: concept
first-order: rights
second-order: monetary
aliases:
  - concept/mechanical-royalty
territory: global
status: reviewed
sources:
  - source/copyright-act-us-1976
related:
  - concept/composition
  - concept/sound-recording
last-updated: 2026-12-07
```

## Changelog

- 2026-12-07 — Replaced skeleton frontmatter with schema pointers and mechanical royalty worked chain.