---
name: drawio-diagrams
description: Generate/refresh editable draw.io architecture diagrams (Azure/AWS/GCP/K8s vendor icons) FROM SOURCE, and run the diagram drift-check. Use WHEN building the Azure topology poster, generating a diagram from live infra (terraform show / kubectl get / docker-compose / OpenAPI / SQL), or wiring the architecture-as-test CI gate. House wrapper over the upstream drawio-skill engine; enforces generated+drift-checked mode (never freehand). Triggers on — drawio, Azure topology poster, diagram from terraform/kubectl, architecture-as-test, diagram drift, vendor-icon diagram, C4 from infra.
---

# drawio-diagrams — editable vendor-icon diagrams, generated + drift-checked

House wrapper over the upstream **[drawio-skill](https://github.com/agents365-ai/drawio-skill)** engine.
It exists to **encode our usage contract**, not to re-implement the engine. Decision + trade-offs:
**ADR-0006** (`docs/adr/0006-adopt-drawio-skill.md`); when-to-use-which-tool: **`diagrams-as-code.md`**.

## Prerequisites (machine-global, one-time — ask the owner to run)
```bash
# the diagram engine:
brew install --cask drawio            # draw.io desktop CLI v30+  (macOS; download for Win/Linux)
npx skills add Agents365-ai/drawio-skill -g   # installs the upstream skill to ~/.claude/skills
# optional: graphviz  (advanced auto-layout)
```
> Installed **globally**, not vendored into this repo (don't vendor unaudited third-party content; MITNC
> license). This wrapper is named `drawio-diagrams` (NOT `drawio-skill`) **on purpose** — a repo-local
> path must not shadow the global upstream engine.

## The contract — WHEN to reach for drawio (vs the other lanes)
Use drawio for exactly three jobs (see the `diagrams-as-code.md` "when to use which" table):
1. **The editable Azure/vendor-icon topology poster** (portfolio/interview-grade; richer Azure shapes than mingrammer).
2. **Generate-from-live-source** — a diagram of the *actual* infra: `terraform show`, `kubectl get`, docker-compose, SQL DDL, OpenAPI.
3. **The diagram drift-check** (architecture-as-test) in CI.

For in-page flow/sequence/state → **Mermaid**. For a pure-code C4 with no editing/icons needed →
**mingrammer**. For an ERD → **tbls**. Don't use drawio for those.

## The HARD rule — generated + drift-checked, NEVER freehand
This is the one line that keeps drawio compatible with the `diagrams-as-code.md` thesis (*docs can't lie*):
- **Generate from a source** (code/IaC/NL), then **commit the `.drawio` + the exported `.png`/`.svg`**.
- Any manual layout polish MUST be followed by a **drift-check against the source** before commit — a
  hand-tuned `.drawio` with no regeneration/drift path is the anti-pattern the standard bans.
- **Base every edge on the actual manifests/config** (the `diagrams-as-code.md` "communicate, not inventory"
  quality bar still applies): every edge carries a verb, solid = principal flow / dashed = backing dep, a
  legend, light high-contrast theme, no invented edges.

## Typical invocations (delegate the HOW to the upstream engine)
- **Azure poster from the live cluster (in-session, ephemeral lab):**
  generate from `kubectl get` / `terraform show` of the running `primary` cluster → Azure-icon topology →
  commit `docs/diagrams/azure_topology.drawio` + `.svg`/`.png`.
- **C4 container view for a product:** generate from the repo (code + IaC) → `<repo>/docs/diagrams/`.
- **Drift-check in CI:** regenerate from source and **fail the job if the committed diagram drifted** — this
  is the architecture-as-test gate; wire it beside the `schema-erd-drift` pattern (`schema-erd.md`).

## Where diagrams live (matches `diagrams-as-code.md`)
Whole-lab topology → `docs/diagrams/`; per-product C4 → that product's own `<repo>/docs/diagrams/`.
Commit the editable source (`.drawio`) **and** the rendered `.svg`/`.png`.

Related: ADR-0006, `diagrams-as-code.md` (the lanes + quality bar), `architecture-views.md` (multi-view
altitudes), `schema-erd.md` (the drift-check pattern to mirror), `documentation.md` (diagrams in docs).
