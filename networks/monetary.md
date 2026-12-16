---
id: moc/monetary-network
title: Monetary network
kind: moc
first-order: networks
second-order: monetary
aliases:
  - moc/monetary-network
territory: global
status: draft
sources: []
related:
  - concept/mechanical-royalty
  - concept/composition
  - concept/sound-recording
  - entity/digital-service-provider
  - edge/dsp-remits-mechanicals-mlc
last-updated: 2026-12-07
---

# Monetary network

Money paths between listener platforms, rights holders, and collectors. Detail lives in [[rights/monetary/mechanical-royalty|concept notes]] and [[actions/associative/remits-mechanicals--dsp--mlc|edge notes]]; this hub stays a coarse map.

## Diagram (maintain as topology changes)

```mermaid
flowchart LR
  Listener --> DSP
  DSP -->|"royalty pool / label share"| Label
  DSP -->|"mechanical remittance"| MLC
  MLC --> Songwriter
  DSP --> PRO
  PRO --> Songwriter
```

_Nodes are **types**, not single companies. Replace coarse edges when labeled edge notes are added._

## Seed concepts (spine)

- [[objects/digital/composition]], [[objects/digital/sound-recording]]
- [[rights/monetary/mechanical-royalty]]
- [[entities/organizations/digital-service-provider]], [[entities/organizations/mechanical-licensing-collective]]

## Edge notes

- [[actions/associative/remits-mechanicals--dsp--mlc|DSP remits mechanicals → MLC]]

## Changelog

- 2026-12-07 — Monetary hub stub and seed diagram. `837d6ac`