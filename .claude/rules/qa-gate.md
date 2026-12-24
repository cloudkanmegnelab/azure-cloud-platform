# QA Gate — mandatory live dev-environment test pass before prod promotion

**Every custom-built app MUST pass an adversarial QA agent test against the LIVE dev deployment before it
is promoted to prod.** CI (`testing.md` L0–L4) proves the code in isolation with mocks; the QA gate proves
the **running service on the real AKS dev namespace** — it catches integration, deploy, runtime and config
bugs that unit/mocked tests structurally cannot. Green CI is **not** sufficient to promote. Applies to both
workload profiles (`workload-profiles.md`); the **depth** scales per profile (below).

## The QA role — a quality architect, not a script-runner
Because the code **and its unit tests are largely written by other AI agents**, the QA's highest-value work
is exactly what those can't self-check — adversarial live testing, reviewing AI-written tests for gaps, and
tracing real root causes. Key disciplines:
- **Risk-based coverage** over the highest-risk surfaces (auth, money, state transitions, data integrity) —
  not hand-running hundreds of cases.
- **Review AI-generated tests + code** for logic gaps, weak assertions, and **mock-only tests that pass
  green while the real behaviour is wrong**. A mock encodes an assumption; assume it may be wrong until a
  live test or contract test confirms it.
- **Exploratory, adversarial probing** of complex journeys/edge cases beyond the scripted happy path.
- **Intelligent root-cause analysis** — cluster failures, separate real defects from rollout races, trace
  to the true cause (not the symptom).

**Tools, mapped to this stack:** bug tracking → **GitHub Issues + the product board**; functional/API
testing → an **in-cluster `kubectl exec` python harness + `curl`** to the dev ingress (the AKS dev
namespace *is* the test target); load → **k6** when latency/throughput matters.

## The gate (where it sits — Azure/Argo flow)
```
story built → CI L0–L4 green → ArgoCD syncs to the DEV namespace → ***QA GATE (this)*** → prod-promotion PR (CODEOWNERS)
```
- Runs **after** the artifact is live on the AKS **dev** namespace (real managed/CNPG Postgres, real
  netpols, real Entra/JWKS, self-migration, the actual image — not a test harness).
- **Blockers gate promotion.** No CODEOWNERS prod PR until the pass is clean (or every finding is triaged:
  fixed, or accepted+documented with owner sign-off).
- **Ephemeral-lab note:** the dev deploy + the QA pass + any fix loop all happen **within the 8h session**,
  before `down.sh`. Keep the harness in-repo so the next session re-runs it instantly on the rebuilt dev.

## Depth by profile (`workload-profiles.md`)
- 🏢 **Enterprise (ktayl):** the **full adversarial pass** — all 12 coverage areas below, with security/
  authz + auditability + domain-invariants held hard (regulated). Mandatory before every prod promotion.
- 🚀 **Startup (retrieva):** **risk-focused** — smoke every critical-path branch + the AI/RAG quality
  surface (an **eval run**, `agent-evaluation.md`) + auth + the top data-integrity invariants. Don't
  skip it, but size it to the MVP surface, not an exhaustive sweep.
- A Path-A one-liner/hotfix (either profile) → a **targeted smoke of the changed surface**, not a full pass.

## What the QA agent MUST cover (adversarial, not happy-path)
1. **Happy paths** — every outcome branch, not just one.
2. **Input validation** — bad/missing/oversized/wrong-type/enum → **4xx, never 5xx**; unicode; huge strings.
3. **Not-found** — every endpoint on a missing id → 404.
4. **State & ordering guards** — out-of-order calls, operating on a terminal/locked entity → 409.
5. **Idempotency** — safe retries; deterministic ids; no duplicate side-effects; check the DB for row growth.
6. **Boundary conditions** — exact thresholds (`<=` vs `<`), off-by-one, rounding (money = minor units).
7. **Data integrity** — units/currency, append-only vs mutable, cross-record consistency.
8. **Security / authz** — is the ingress/API actually authenticated (**Entra** on the lab)? per-endpoint
   scope (401/403)? is the **actor** attributed from the identity, not a placeholder?
9. **Robustness** — malformed JSON / wrong content-type → graceful 4xx, **no 500**.
10. **Observability** — are request/access **logs actually emitted** to stdout in the running pod? health?
11. **Failure modes** — dependency down (DB/queue/LLM) behaves as designed; events not silently dropped.
12. **Domain invariants** — the service-specific rules from the PRD/architecture. (Startup adds: **RAG
    quality** — retrieval accuracy, hallucination rate, no-source-no-answer — via the eval, not asserts.)

## Severity + verdict (the QA report format)
- **🔴 Blocker** — security, data-integrity, auditability, any 500/data-loss. Gates promotion.
- **🟠 Major** — integrity/observability gaps.
- **🟡 Minor / confirm-intent** — document or confirm intended behaviour.
- End with an explicit **promotion verdict** (ready / not-ready + why) and the fix sequence.

## The loop (fix → redeploy → RE-VERIFY LIVE)
QA find → fix → merge → **ArgoCD redeploys to dev** → **re-run the pass against the converged live image**
→ confirm green. Verify on the **actual converged pod** (match the new image digest, not just the tag — a
rollout leaves old+new pods briefly; a stale pod gives false results).

## How to run it
- Spawn a **QA agent** (or run the discipline) with an **in-cluster harness**: `kubectl exec -i <pod> --
  python -` piped a script (readOnlyRootFS blocks `kubectl cp`), or curl the dev ingress. Assert
  expected-vs-actual per case + a PASS/FAIL tally + the severity report. Keep the harness in `tests/qa/`.

## Relationship to the other gates
- **`testing.md` (L0–L4)** = pre-merge CI on the code. **QA gate = L5 / live acceptance** on the deployed
  dev service. Both required; neither replaces the other.
- **`bmad-compliance.md`** governance gate + the CODEOWNERS prod-promotion: the prod PR is only opened
  after the QA gate is clean. (`agent-evaluation.md` is the AI-quality half of this gate for LLM features.)

Related: `testing.md`, `workload-profiles.md`, `agent-evaluation.md`, `reliability-and-gamedays.md`,
`cloud-ops.md`, `bmad-compliance.md`.
