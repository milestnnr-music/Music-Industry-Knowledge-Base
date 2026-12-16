---
id: moc/interchange-network
title: Interchange network
kind: moc
first-order: networks
second-order: interchange
aliases:
  - moc/interchange-network
territory: global
status: draft
sources: []
related:
  - moc/monetary-network
last-updated: 2026-12-07
---

# Interchange network

How identifiers and metadata move between parties so commerce and royalty allocation can run (ISRC, ISWC, DDEX, etc.).

## Diagram (placeholder)

```mermaid
flowchart LR
  Creator -->|"metadata registration"| Registry
  Registry --> DSP
  DSP --> PRO
```

## Standards (spine)

_Add concept notes under `standards/metadata/` and link here._

## Changelog

- 2026-12-07 — Interchange hub stub. `837d6ac`