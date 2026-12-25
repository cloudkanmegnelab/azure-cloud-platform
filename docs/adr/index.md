---
title: Architecture Decisions (ADR)
sidebar_position: 0
description: The decision log - every significant architecture/security/cost decision, with its trade-offs.
---

# Architecture Decisions (ADR)

Every significant decision (architecture, security/cost boundary, tool adoption) is recorded as an ADR with
its **context · options · trade-offs · decision · consequences** - so the *why* survives (the
`decision-records` discipline). This is the index.

| # | Decision | Status |
|---|---|---|
| [0001](./0001-cadrage-decisions.md) | Cadrage decisions (the lab's framing) | Accepted |
| [0002](./0002-three-substrates.md) | Three substrates (Contabo · Azure lab · app repos) + identity split | Accepted |
| [0003](./0003-hybrid-aks-architecture.md) | Hybrid ephemeral AKS architecture | Accepted |
| [0004](./0004-cost-and-budget-model.md) | Cost & budget model (€0-idle, two budgets) | Accepted |
| [0005](./0005-workload-delivery-and-repo-topology.md) | Workload delivery & repo topology (no app forks) | Accepted |
| [0006](./0006-adopt-drawio-skill.md) | Adopt drawio-skill (editable Azure diagrams + drift-check) | Accepted |
| [0007](./0007-enterprise-grade-private-networking.md) | Enterprise-grade private networking (toggleable variant) | Proposed |

> New decision? Follow [`decision-records.md`](https://github.com/cloudkanmegnelab/azure-cloud-platform/blob/main/.claude/rules/decision-records.md)
> - options + trade-offs are the non-skippable steps; append a row here.

## Related
[Agent Factory](../engineering/agent-factory.md) · [Security posture](../security/posture.md).
