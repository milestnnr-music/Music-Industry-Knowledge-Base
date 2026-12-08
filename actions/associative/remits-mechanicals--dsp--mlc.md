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
territory: US
status: draft
sources:
  - source/copyright-act-us-1976
related:
  - concept/mechanical-royalty
  - example/us-statutory-mechanical-rate
since: 2021
last-updated: 2026-12-07
---

# DSP remits mechanical royalties via MLC (U.S.)

**[[entity/digital-service-provider|Digital service providers]]** *pay* (via blanket license mechanics) **[[entity/mechanical-licensing-collective|MLC]]** for many **[[concept/mechanical-royalty|mechanical royalties]]** on eligible interactive streaming uses in the United States.

## Mechanism

1. DSPs operate under a blanket mechanical licensing framework for qualifying interactive streams.
2. DSPs report usage and remit royalties (and related information) to the MLC.
3. The MLC pools and distributes to publishers, administrators, and self-administered songwriters per its distribution policies and claimed works data.

This edge is **coarse**: it is the money-and-data path for diagramming the U.S. streaming mechanical leg; each DSP still has separate sound-recording, publishing, and territory deals outside this note.

## Diagrams

When `networks/monetary.md` exists, this edge should appear on the listener → DSP → MLC → songwriter subgraph.

## Changelog

- 2026-12-07 — Edge stub created for worked example chain.