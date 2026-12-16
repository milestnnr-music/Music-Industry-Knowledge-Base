---
id: edge/dsp-remits-mechanicals-mlc
title: DSP remits mechanical royalties via MLC (U.S.)
kind: edge
first-order: actions
second-order: associative
aliases:
  - edge/dsp-remits-mechanicals-mlc
edge-type: pays
from: entity/digital-service-provider
to: entity/mechanical-licensing-collective
subject: concept/composition
use: concept/reproduction
enforcement: concept/required
territory: US
status: draft
sources:
  - source/copyright-act-us-1976
related:
  - concept/mechanical-royalty
  - example/us-statutory-mechanical-rate
  - concept/blanket-license
  - entity/mechanical-licensing-collective
  - moc/org-type-publisher
  - entity/digital-service-provider
since: 2021
last-updated: 2026-12-11
---

# DSP remits mechanical royalties via MLC (U.S.)

**[[entities/organizations/digital-service-provider|Digital service providers]]** *pay* (via [[licenses/musical/blanket-license|blanket license]] mechanics) **[[entities/organizations/mechanical-licensing-collective|MLC]]** for many **[[rights/monetary/mechanical-royalty|mechanical royalties]]** on eligible interactive streaming uses in the United States.

## Mechanism

1. DSPs operate under a blanket mechanical licensing framework for qualifying interactive streams.
2. DSPs report usage and remit royalties (and related information) to the [[entities/organizations/mechanical-licensing-collective|MLC]].
3. The [[entities/organizations/mechanical-licensing-collective|MLC]] pools and distributes to [[entities/organizations/publishers/_index|publishers]], administrators, and self-administered songwriters per its distribution policies and claimed works data.

## Diagrams

When `networks/monetary.md` exists, this edge should appear on the listener → [[entities/organizations/digital-service-provider|DSP]] → [[entities/organizations/mechanical-licensing-collective|MLC]] → songwriter subgraph.

## Changelog

- 2026-12-11 — Recorded subject composition, use reproduction, and enforcement `concept/required` (statutory remittance). `b1909ee`
- 2026-12-07 — Edge stub created for worked example chain. `837d6ac`