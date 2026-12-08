---
id: moc/contractual-network
title: Contractual network
kind: moc
first-order: networks
second-order: contractual
aliases:
  - moc/contractual-network
territory: global
status: draft
sources: []
related:
  - moc/monetary-network
  - entities/organizations/labels/_index
  - entities/organizations/publishers/_index
last-updated: 2026-12-07
---

# Contractual network

Obligations that arise from deals between non-regulator entities (label–artist, publisher–writer, DSP–licensor), often layered on top of statutory rights.

## Diagram (placeholder)

```mermaid
flowchart LR
  Label -->|"recording agreement"| Artist
  Publisher -->|"publishing agreement"| Songwriter
  DSP -->|"license"| RightsHolder
```

## Actor types (spine)

- [[entities/organizations/labels/_index|Labels]], [[entities/organizations/publishers/_index|Publishers]]
- Individuals (songwriter, artist) under `entities/individuals/` when added

## Edge notes

_Add `actions/associative/` edges when contract types need sources and dates._

## Changelog

- 2026-12-07 — Contractual hub stub.