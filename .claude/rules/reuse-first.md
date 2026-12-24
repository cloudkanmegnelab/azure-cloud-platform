# Reuse First — adopt / reuse before you build

The most reliable way to reduce technical debt and token cost is to **not write the code at all**. Before
building any new capability, the order of preference is:

**1. Azure-native managed (if free/cheap) → 2. an existing adopted tool → 3. an existing module/helper →
4. build it new (with justification).**

This is the lab's stated philosophy (`docs/00-master-plan.md`: *"Azure-native where free/cheap; self-host
obs + ingress by default"*) and the architecture default (`architecture-strategy.md`: modular-monolith-
first) made into a pre-build gate.

## The build-vs-reuse gate (Path-B/C — before writing code)
State, in the plan/spec, which of these you checked and why you're still building:
- **Is there an Azure-native service** that does this acceptably within budget? (Key Vault, ACR, Azure DNS,
  Entra, Managed Identity, Azure Monitor-when-worth-it.) Managed beats hand-rolled unless it blows the
  budget or the lesson *is* the self-host (then say so — self-hosting obs/ingress is a deliberate lab choice).
- **Is there an already-adopted tool** in the stack? (ERPNext = GL/finance/HR, GLPI = ITSM, a DMS =
  documents, `ktayl-iam` = identity, Metabase = BI.) `ktayl-core` **integrates** with these — it does not
  rebuild them. *Don't rebuild ERPNext.*
- **Is there an existing module/helper** I can extend? (a `ktayl-core` module, a `terraform/modules/*`,
  a committed script — `reusable-scripts.md`.) Extend before you fork.

## The forcing-function test — before a NEW service/repo (`architecture-strategy.md` + ADR-0003)
A new business domain is a **module inside `ktayl-core`**, not a new service, unless a **forcing function**
justifies extraction — and each extraction gets an ADR. Needs **several "yes"**, not one:
- independent deployment cadence · a genuinely different runtime/stack (e.g. Python/ML, C# actuarial) ·
  very different scaling/load · strong data-ownership isolation · different SLA · consumed by several apps ·
  a clear, stable business boundary.

One or two "yes" ≠ a service. The master plan says it plainly: *polyglot services extracted only when a
forcing function justifies it — otherwise a ktayl-core module.*

## Why this is a rule, not a nicety
Reinventing existing functionality is the #1 source of avoidable complexity and the #1 token sink (you pay
to design, build, test, *and* maintain the duplicate). A *wrong* abstraction also costs more than a little
duplication (`clean-code.md` DRY/WET) — so "reuse" means *reuse the right thing*, and when nothing fits,
**build the simplest thing** (`agent-engineering-principles.md` #2) and record *why* in an ADR.

> Litmus: if I'm about to write code, I should be able to say in one line *what existing option I rejected
> and why*. If I can't, I haven't looked.
