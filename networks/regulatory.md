---
id: moc/regulatory-network
title: Regulatory network
kind: moc
first-order: networks
second-order: regulatory
aliases:
  - moc/regulatory-network
territory: global
status: draft
sources: []
related:
  - moc/monetary-network
  - entities/organizations/regulators/_index
last-updated: 2026-12-07
---

# Regulatory network

Hierarchy of regulators, regulations, and the entities or objects they constrain. Add **edge** notes for non-obvious `regulates` relationships with effective dates and sources.

## Diagram (placeholder)

```mermaid
flowchart TB
  Legislature --> Regulator
  Regulator -->|"regulates"| Entity
  Regulator --> Object
```

## Organization types

- [[entities/organizations/regulators/_index|Regulators]] (examples by territory)

## Open questions

- Map U.S. Copyright Royalty Board, courts, and federal agencies to entity examples
- Link `regulations/` notes when `change-state` and `effective` are set

## Changelog

- 2026-12-07 — Regulatory hub stub.