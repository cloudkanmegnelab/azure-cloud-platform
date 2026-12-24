# Diagram-as-Code Standard (mingrammer `diagrams` + Graphviz)

**The constraint (always-on):** architecture **topology posters** and **C4 context/container views** are
**generated from source and regenerable** — **never hand-placed without a regeneration / drift-check path**
(a diagram whose boxes are pinned by hand with no way to re-derive it → drifts + goes stale). *Generated +
drift-checked* is the bar, not *which tool*. Adopted platform-wide 2026-10-17; the drawio lane + drift-check
added 2026-12-24 (ADR-0006).

## When to use which tool (four lanes — pick by the job, not by habit)

| Tool | Lane | Notes |
|---|---|---|
| **Mermaid** | in-page flow / sequence / state diagrams + the L1 landscape | git-native default (`documentation.md`); NOT replaced by anything below |
| **tbls** | **ERDs** from the migrations | the DB data-model lane (`schema-erd.md`) |
| **mingrammer `diagrams`** (Python + Graphviz) | a **pure-code** C4 / topology poster where no editing or rich vendor icons are needed | lightest deps; fixed Graphviz layout |
| **drawio** (`drawio-diagrams` skill, ADR-0006) | the **editable Azure/vendor-icon topology poster** · **generate-from-live-IaC** (`terraform show`/`kubectl get`) · the **diagram drift-check (architecture-as-test) in CI** | richest Azure/AWS/GCP/K8s shapes; **generated + drift-checked mode ONLY, never freehand**; needs the draw.io CLI |

- **drawio is adopted scoped** — in *generate-from-source + drift-checked* mode only. A freehand `.drawio`
  with no regeneration/drift path is the anti-pattern this standard bans; the drift-check is how drawio
  *satisfies* "docs can't lie" rather than violating it. HOW → the **`drawio-diagrams` skill**.
- **The drift-check is the headline** — wire it in CI beside the `schema-erd-drift` pattern (`schema-erd.md`)
  so a diagram that no longer matches the live infra **fails the build**. This is the architecture-fitness
  test the standard always wanted.
- This is the sanctioned place we commit a generated raster/SVG (the exception to "no stale hand-maintained
  PNGs"). **Commit the editable source (`.drawio` / `.py`) AND the rendered `.png` + `.svg`**; per-product
  C4 lives in the **product's own `<repo>/docs/diagrams/`**, the whole-lab topology in this repo's
  `docs/diagrams/`.

## A diagram must COMMUNICATE, not inventory (the quality bar — MANDATORY)
- **Every edge carries a VERB** (fixed vocabulary); **solid = principal flow, dashed = backing dependency**; include a legend.
- **No invented edges** — base every relationship on the **actual manifests/config** (verify in `minicloud-gitops`), mark inferred ones.
- **Light/high-contrast theme**; **ship complementary altitudes** (Capability / Topology / Physical), and mark a logical topology *logical* (capability map ≠ liveness claim — `architecture-views.md`).

> **HOW to do it → the `make-architecture-diagram` skill** (build steps, the icon-fallback helper, vendor-logo
> fetch, the communicate-quality details with the known-wrong-edges list, the refresh CI, and the gotchas —
> SVG-not-self-contained, `--body-file`, commitlint). Pulled on demand when building/updating a diagram.

Reference impls: `minicloud-platform-docs/diagrams/src/platform_overview.py` (whole platform) ·
`retrieva/docs/diagrams/retrieva_container.py` (C4, Docusaurus) · `ktayl-core/docs/diagrams/ktayl_core_container.py` (C4, plain-docs).

Related: `documentation.md` (central docs + Mermaid default), `schema-erd.md` (tbls ERD), `architecture-views.md`, `project-governance.md` (SA C4 artefact set), `reusable-scripts.md`.
