# Codebase Exploration — map before you read (the Graphify discipline)

Blind exploration is the quiet token sink: `grep`-ing wide, reading whole files to find one function,
re-deriving a dependency graph the agent already has the pieces for. This rule is the **cheap-exploration**
twin of `agent-finops.md` (which governs *output* tokens) — it governs *input/context* tokens: **understand
the shape before you open the files, and delegate the fan-out so the main context stays small.**

## The order of operations (cheapest → most expensive)
1. **Consult the committed MAPS first — they ARE the dependency graph.** Before reading source, read the
   artifacts that already summarise structure: the repo `README` + `docs/`, the **ADRs** (`docs/adr/`), the
   **C4 / topology diagrams** (`diagrams-as-code.md`), and the **ERD** (`schema-erd.md`) for a DB. A map
   answers "what talks to what" in a few hundred tokens instead of a thousand-line sweep.
2. **Delegate broad search to the `Explore` subagent.** When answering means sweeping many files/dirs
   (where is X done, which naming convention, trace a call path), spawn **`Explore`** (read-only) — it reads
   excerpts and returns the **conclusion**, not the file dumps, so the main context never fills with raw
   source. Say the breadth ("medium" / "very thorough"). This is the single biggest exploration saving.
3. **Use repository memory when present.** If an `openwiki`/wiki MCP is connected, query it for architecture
   and dependency questions before source inspection — stop once the question is grounded, verify
   consequential details against the actual code.
4. **Read the slice, not the file.** When you do open source, read the relevant range (offset/limit), not
   the whole file. Never re-read a file you just edited — the harness tracks file state (`agent-finops.md`).

## Turn exploration into a committed artifact (so the next pass is free)
The anti-pattern Graphify fixes is paying the exploration cost *every* time. When you've done the expensive
mapping of an unfamiliar area, **leave the map behind**: a C4 container diagram (`diagrams-as-code.md`), an
ERD (`schema-erd.md`), or a short ADR/architecture note (`documentation.md`). On this platform that's not
overhead — it's a Definition-of-Done artifact *and* the thing that makes the next session's exploration
near-free. Exploration you don't capture, you pay for again.

## Scale by delivery path (`bmad-compliance.md`)
- **Path A (one-liner / known file):** skip all this — just open the file you already know.
- **Path B/C (feature / new area / unfamiliar repo):** maps-first + `Explore` for the fan-out, and leave a
  map behind if you had to build the dependency picture from scratch.

> Litmus: if I'm about to `grep`/read across more than a handful of files to answer one question, that's an
> `Explore` subagent call, not a main-context sweep. If I had to reconstruct how a subsystem fits together,
> the next person (or me next week) shouldn't have to — commit the map.

Related: `agent-finops.md` (output-token discipline — the twin), `diagrams-as-code.md` + `schema-erd.md`
(the maps to consult/produce), `documentation.md` (capture the as-built picture), `ai-native-engineering.md`
(comprehension stays with the owner — a map is how it's transferred).
