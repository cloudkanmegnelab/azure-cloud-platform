# ADR 0006 - Adopt drawio-skill for editable Azure topology + diagram drift-checking

**Status:** Accepted · **Date:** 2026-12-24 · **Owner:** @KanmegneTabouguie

## Context
We already have a diagram-as-code standard (`.claude/rules/diagrams-as-code.md`): **mingrammer `diagrams`**
(Python + Graphviz) for the topology poster + C4 views, **Mermaid** for in-page flow/sequence/state, and
**tbls** for ERDs. Its thesis is *"generated from source, never hand-placed - a hand-drawn diagram pins
boxes at absolute coordinates → drifts + goes stale."*

Two things create a gap that standard doesn't fill:
1. We moved to **Azure** (ADR-0002/0003). mingrammer's Azure icon coverage is thinner than the official
   draw.io shape libraries, and we want a portfolio/interview-grade **Azure topology poster**.
2. We have **no architecture-fitness test** - nothing detects when a diagram no longer matches the live
   infra. This was flagged as a gap (the 12-skills review, section 5: *architecture fitness tests*), and it
   is exactly what the "docs can't lie" thesis wants enforced, not just asserted.

[drawio-skill](https://github.com/agents365-ai/drawio-skill) (MITNC-1.0; draw.io desktop CLI v30+ prereq)
offers both: 10k+ official Azure/AWS/GCP/K8s shapes, **generate-from-source** (`terraform show`, `kubectl
get`, docker-compose, SQL/OpenAPI), **drift-detection + architecture-as-test in CI**, incremental sync, and
multi-view projection - but it produces an **editable `.drawio`**, which at face value is the drawing tool
our standard bans.

## Options
1. **mingrammer-only (status quo).** Keep the single code-gen lane.
2. **Replace mingrammer with drawio.** Make drawio the one poster tool.
3. **Adopt drawio as a complementary lane, scoped to generated + drift-checked mode** (recommended).

## Trade-offs
| Option | Wins | Loses |
|---|---|---|
| 1 mingrammer-only | lightest deps (Python); pure code; no new tool | thin Azure icons; **no drift-check** (the gap stays open); fixed Graphviz layout, no polish |
| 2 drawio-only | richest Azure icons; drift-check; editable polish; IaC-generation | heavier dep (draw.io CLI); `.drawio` XML noisier in git than a `.py`; throws away working mingrammer reference impls; **freehand editing re-introduces the drift the standard bans** |
| 3 both, drawio scoped | Azure icons + **drift-check closes the fitness-test gap** + generate-from-live-infra (diagram = reality, ideal for an ephemeral lab) + editable polish - **while keeping** mingrammer's light pure-code lane and Mermaid/tbls | two poster tools to know; must enforce "generated + drift-checked **only**, never freehand" by discipline |

## Decision
**Option 3.** Adopt drawio-skill as a **complementary** diagram lane, used **only in generate-from-source +
drift-checked mode** - never as a freehand drawing tool. It owns three jobs: the **editable Azure/vendor-icon
topology poster**, **generate-from-live-IaC** snapshots (`terraform show`/`kubectl get` during a session),
and the **diagram drift-check / architecture-as-test CI gate**. mingrammer stays for light pure-code C4,
Mermaid for in-page diagrams, tbls for ERDs. The headline reason is the **drift-check**, not prettier output.

The engine installs **machine-globally** (`npx skills add Agents365-ai/drawio-skill -g`, plus the draw.io
CLI); the repo commits only a thin **house wrapper skill** (`.claude/skills/drawio-diagrams/`) that encodes
our usage contract and defers to the upstream engine - so we don't vendor unaudited third-party content, and
a machine-local global install can't shadow a repo path (distinct name on purpose).

## Consequences
- **Good:** the "docs can't lie" thesis gets a real *enforcement* (CI drift-check), not just an assertion;
  an Azure poster good enough for the portfolio; diagrams can be generated from the actual cluster.
- **Cost / commitment:** a draw.io CLI prereq on any machine that regenerates diagrams; `.drawio` sources +
  exports committed to git; the discipline that freehand edits must be followed by a drift-check (the rule
  now mandates this). MITNC license = no rights for Anthropic, immaterial to this project.
- **Forecloses nothing** - mingrammer/Mermaid/tbls are unchanged; drawio is additive.

## Alternatives
- **mingrammer-only** - rejected: leaves the drift-check/fitness-test gap open and the Azure icons thin.
- **drawio-only** - rejected: discards working mingrammer impls, heavier for simple C4, and makes the
  freehand-drift risk the default instead of a scoped exception.
- **excalidraw/tldraw/plantuml skills** - rejected for this job: sketch/freeform or non-Azure-icon focused
  (the upstream repo itself routes these use cases elsewhere).

## Related
`.claude/rules/diagrams-as-code.md` (updated with the drawio lane + the refined "never hand-placed **without
a regeneration/drift-check path**" line) · `.claude/skills/drawio-diagrams/SKILL.md` (the house wrapper) ·
`.claude/rules/decision-records.md` (this ADR follows its format) · `.claude/rules/architecture-views.md`
(multi-view) · ADR-0002/0003 (Azure substrate).
