---
sidebar_position: 12
title: ktayl Enterprise Roadmap (M365 + platform)
---

# ktayl Enterprise Roadmap - M365 business layer + platform substrates

> **Scope.** This started as the 30-day **EnterpriseMail AI** build (the anchor use case, §1–§2) and
> grew into the **full ktayl enterprise roadmap**: the M365 business layer (mailroom, sinistres routing,
> intranet, BI) **plus** the platform substrates it runs on - the **AKS golden-path IDP** (§2e), the **VM
> platform** (§2h), the **AI Platform** (§2g), and the **application portfolio / service-extraction
> strategy** (§2i). EnterpriseMail AI stays the worked example; the rest is the enterprise context it lives in.

> **Goal:** in the **30-day Microsoft 365 Business Basic trial window** (started 2026-12-24,
> renews/paid **2027-01-24**), build **one** enterprise-style application that demonstrates
> Microsoft 365 / Power Platform developer skills: **Entra ID · Microsoft Graph · Exchange Online ·
> SharePoint · Power Automate · Power Apps · Power BI · Python + AI**. Not twelve tutorials - one
> coherent, documented, tested solution.

This page is the **canonical, de-duplicated roadmap**. It reconciles the raw plan with this repo's
rules so the build drops cleanly into the existing Azure/Entra enterprise track.

---

## 0. How this fits the azure-cloud-platform repo (read first)

The raw roadmap mixes **three substrates that must stay separated** (this repo's deployment-vs-code
rule - `conventions.md`, ADR-0005). Mapping each piece to where it actually lives:

| Piece | Substrate | Where it lives | Form |
|---|---|---|---|
| Entra ID app registration, API permissions, groups | **Azure / Entra tenant** | `terraform/` (azuread + azurerm providers) | **IaC** (version-controlled) |
| Exchange Online shared mailboxes, mailbox delegation | **M365 tenant** | `docs/runbooks/` + `scripts/m365/` (PnP/Graph PowerShell) | **config-as-script + runbook** |
| SharePoint Lists (EmailTickets data model) | **M365 tenant** | `scripts/m365/provision-sharepoint.ps1` | **config-as-script** |
| Power Automate flows, Power Apps canvas app, Power BI | **M365 Power Platform** | `docs/` solution export + screenshots | **exported solution + docs** (low-code, UI-authored) |
| **Python FastAPI ingestion + AI classification service** | **code** | its **own repo** `enterprise-mail-ai` | **source → CI image** |
| Deploying that image onto the lab (optional, stretch) | **AKS** | `workloads/enterprise/enterprise-mail-ai/` | **GitOps deployment config** |

**Rule that governs this (do not break it):** application source code **never** lives in
`azure-cloud-platform`. The Python service is its own repo (`enterprise-mail-ai`), CI-built to an
image; this repo only holds its **deployment config** if/when you run it on AKS. The low-code
Power Platform pieces are M365-tenant artifacts - captured here as **exported solutions + runbooks**,
not as app source.

### The identity seam (why this is "enterprise")
Both worlds authenticate through **Microsoft Entra ID** - the same identity provider the lab's
`enterprise/` (ktayl) track already uses. That is the architecturally honest reason this project
belongs on the enterprise track rather than being a disconnected M365 tutorial: **one tenant, one
identity provider, least-privilege app registrations.**

### Two ways to run the Python backend - pick per your energy
- **Path A (default, trial-safe):** run the FastAPI service **locally** (Docker on the Mac M3),
 polling Graph on a timer, Ollama for local inference. Zero Azure cost. Everything the roadmap needs.
- **Path B (stretch, portfolio gold):** deploy the same env-agnostic image onto the **ephemeral AKS
 lab** via GitOps (`workloads/enterprise/enterprise-mail-ai/`), using **Workload Identity → Key Vault**
 for the Graph credential. Only do this on a lab-day; `down.sh` destroys it after. This is what turns
 the project from "M365 dev" into "M365 dev **+ cloud-native platform engineering**".

---

## The engineering lens - systems thinking · trade-offs · distributed systems (what matters most)

The tools in this roadmap (Azure, AKS, Odoo, Keycloak, Foundry, …) are **vehicles**. The durable value -
what makes this a senior/architect portfolio rather than a tool-tour - is **three competencies the whole
build exists to exercise and prove.** Keep this lens on every task:

1. **Systems thinking** - see the **whole**, not the parts: how a change ripples (second-order effects),
   where feedback loops and failure propagate, why **cohesion beats collection**. *Exercised in:* the
   integration-first design (§2l), the whole-IS cohesion graph (the C4 poster), the claims node's ~15
   dependencies (§2i). *Prove it:* "I designed **one cohesive IS** where FNOL→claim→reserve→finance→
   reinsurance flows through one spine" - not 20 islands.
2. **Trade-offs** - every decision **weighs real alternatives against the actual constraints** (cost ·
   sovereignty · complexity · scale · latency · consistency · regulation). There is no "best," only "best
   for *these* constraints." *Exercised in:* the 34 recorded decisions - every managed-vs-self-host (§2k),
   build-vs-adopt, modular-vs-extracted (§2i) call. *Prove it:* the ADR **Options + Trade-offs** steps
   (`decision-records.md`) - the #1 thing an interviewer probes: *"what else did you consider, and why not?"*
3. **Distributed systems** - the hard part of systems spanning processes/nodes/services: **partial
   failure, latency, idempotency, eventual consistency, back-pressure, consensus** - and the
   **distributed-monolith trap** (all the cost of distribution, none of the benefit). *Exercised in:*
   async-first via NATS, **modular-monolith-first** (extract only on a forcing function), the 4 independence
   contracts (DB-per-service · async · versioned contracts · MDM resolver), durable agent workflows (§2i),
   Game Days / DR. *Prove it:* "I kept it a modular monolith until a forcing function justified a service,
   and made every boundary **async + contract-tested** - so I never built a distributed monolith."

> The metric is **not** "how many tools." It is: **can you reason about the whole system, justify every
> trade-off, and make it survive partial failure?** That is what transfers when the tools change - and it's
> the `evidence-and-proof.md` thesis (30–50 *proofs*, not 50 *technologies*). Tools are how; these three are *why*.

## 1. The product (one sentence) - an insurance **mailroom**, not a helpdesk

**Context (this platform's two-layer model):** EnterpriseMail AI is a capability of the **ktayl-solution
insurance IS** - the organisational/business context, *not* the RNCP39583 cert (Retrieva). Think of it
as the insurer's **intelligent correspondence hub / digital mailroom**: the single front door where
brokers, policyholders, claimants, regulators and TPAs all send email, and where AI routes each one to
the right line of business with the right regulatory clock already ticking.

A general insurer runs many **function-specific shared mailboxes**, not `support@`/`sales@`. Each is a
distinct business process with its own owning team, SLA, and regulatory obligation:

| Shared mailbox | Business process | ktayl product board | Statutory / SLA clock |
|---|---|---|---|
| `claims@` / `fnol@` | **First Notice of Loss** intake → claim ticket → adjuster | Claims **#11** | acknowledge promptly; CAT surge handling |
| `submissions@` / `newbusiness@` | **Broker submission** intake → exposure dossier → triage | Submission Hub **#27** → Underwriting **#12** | quote turnaround SLA |
| `broker@` / `distribution@` | Broker/CRM correspondence, binders, endorsements | Distribution & CRM **#13** | - |
| `renewals@` | Renewal invitations & responses | Underwriting **#12** | pre-renewal notice window |
| `complaints@` | **Complaints & disputes** register → ombudsman escalation | Complaints **#30** | **ACPR/EIOPA ~2-month** statutory deadline |
| `dpo@` / `privacy@` | **GDPR data-subject requests** (DSAR, erasure) | Compliance **#15** | **GDPR 1-month** (Art. 12) |
| `billing@` / `premium@` | Premium/payment queries | Finance & Billing **#14** | - |
| `reinsurance@` | Treaty/fac bordereaux (heavy attachments) | Reinsurance **#22** | cession reporting cadence |

**EnterpriseMail AI** ingests all of them via Microsoft Graph; an **AI classifier** decides category,
**line of business**, priority, owning team, **and the governing regulatory deadline**, extracts key
**entities** (policy/claim number, broker code, LEI), handles attachments via **document IDP/OCR**, then
writes an idempotent **SharePoint ticket**. Employees triage in **Power Apps**, **Power Automate** drives
assignment + **approval** workflows (e.g. claim-payment authorisation thresholds) + Teams/Outlook
notifications, and **Power BI** reports operations **and compliance-SLA** KPIs.

```mermaid
flowchart TB
  classDef mbox fill:#f1f8e9,stroke:#558b2f,color:#1a1a1a;
  classDef svc fill:#fff3e0,stroke:#ef6c00,color:#1a1a1a;
  classDef store fill:#e8f0fe,stroke:#1a73e8,color:#1a1a1a;
  classDef m365 fill:#ede7f6,stroke:#5e35b1,color:#1a1a1a;

  subgraph MB[Insurance shared mailboxes]
    direction LR
    M1["claims@"]
    M2["submissions@"]
    M3["complaints@"]
    M4["dpo@"]
    M5["broker@"]
    M6["renewals@"]
  end

  GRAPH["Microsoft Graph API<br/>delegated → app-only · access-policy-scoped"]

  subgraph SVC[Python FastAPI service]
    direction TB
    AI["Ollama local LLM + rules engine"]
    CLS["classify<br/>category · line of business · priority/CAT · owning team"]
    EXT["extract<br/>policy# · claim# · broker code · LEI · dates"]
    ENR["enrich<br/>attachment OCR/IDP · fraud/SIU signal · regulatory-deadline stamp"]
    AI --> CLS --> EXT --> ENR
  end

  TICK[("SharePoint List: EmailTickets<br/>metadata + audit history · bodies stay in Exchange")]

  PAPPS["Power Apps<br/>triage + My Tickets + Approvals<br/>6+ screens · role-based"]
  PAUTO["Power Automate<br/>assignment · approval chains<br/>Teams/Outlook alerts · SLA breach escalation"]
  PBI["Power BI<br/>operations + regulatory-SLA<br/>classification-accuracy dashboards"]

  MB -->|reads| GRAPH
  GRAPH --> SVC
  ENR -->|"idempotent write · dedup on Graph immutable id"| TICK
  TICK --> PAPPS
  TICK --> PAUTO
  TICK --> PBI

  class M1,M2,M3,M4,M5,M6 mbox
  class AI,CLS,EXT,ENR svc
  class TICK store
  class PAPPS,PAUTO,PBI m365
```

**Committed poster (C4 / data-flow view)** - diagrams-as-code (`docs/diagrams/mailroom_pipeline.py`), regenerable:

[![EnterpriseMail AI mailroom pipeline - C4 data-flow view](/img/architecture/mailroom_pipeline.svg)](/img/architecture/mailroom_pipeline.svg)

**↗ Open full-size:** [SVG (vector, zoomable)](/img/architecture/mailroom_pipeline.svg) · [PNG](/img/architecture/mailroom_pipeline.png)

**Architecture style:** modular monolith (one Python service, clear modules), **not** microservices -
matches `architecture-strategy.md` "monolith-first, extract on a forcing function". Deterministic
**rules + AI reasoning + human decision** on anything regulatory (never LLM-alone for a compliance
outcome - the same discipline as `reference_retrieva_ai_native_dora`).

---

## 2. The 30-day plan (trial-window aware)

**Key sequencing principle:** front-load everything that **depends on the M365 trial tenant**
(Exchange, SharePoint, Power Platform) into weeks 1–2, because that access is what expires. The
**Python / AI / AKS** work (weeks 3–4) does **not** depend on the trial and can continue after
2027-01-24 even if you don't renew.

Suggested cadence: **~3–4 h/day**. Each day ends with a **Git commit** (code/docs) - the commit log is
your progress proof.

### Week 1 - Identity, tenant & Graph foundation `(trial-dependent)`

| Day | Objective | Deliverable | Repo artifact |
|---|---|---|---|
| 1 | Confirm trial active + expiry; enable **MFA** on admin; record tenant `onmicrosoft.com`; create app-source repo `enterprise-mail-ai` | Documented tenant baseline | `docs/runbooks/m365-tenant-baseline.md` |
| 2 | Entra ID: users, **security groups** (`EmailOps-Agents`, `EmailOps-Managers`), roles | Groups + 2–3 test users | `terraform/` (azuread) or runbook |
| 3 | Exchange Online: create **2 shared mailboxes** (`support@`, `billing@`) | Mailboxes live | `scripts/m365/provision-mailboxes.ps1` |
| 4 | Mailbox delegation - Full Access / Send As; **permission matrix** | Who-can-access table | `docs/runbooks/mailbox-permission-matrix.md` |
| 5 | **Graph Explorer** - read mailbox messages, list folders, categories | Verified Graph reads | notebook / screenshots |
| 6 | **App registration** + OAuth2; **delegated** permissions first (`Mail.Read`); MSAL auth prototype | Python can authenticate | `enterprise-mail-ai` repo |
| 7 | Review + **architecture diagram** + **security baseline** | Diagram + least-privilege note | `docs/` + `drawio` (ADR-0006 skill) |

**Milestone:** Python app authenticates and retrieves test emails from a shared mailbox using
**delegated** permissions. *Do not grant tenant-wide application permissions just to make the prototype
work* - escalate to app-only `Mail.Read` **only** when the unattended service needs it, and scope it
with an **application access policy** to the two mailboxes.

### Week 2 - Power Platform (data model + workflow + UI) `(trial-dependent)`

| Day | Objective | Deliverable |
|---|---|---|
| 8 | SharePoint + Microsoft Lists; build **`EmailTickets`** list | Data model live |
| 9 | Power Automate - **auto-acknowledgement** flow (instant "received, ref #TICKET") | Flow 1 |
| 10 | Conditions/expressions/loops - **routing + assignment (round-robin)** flow | Flow 2 |
| 11 | **Approvals** (payment/refund threshold) + **SLA-breach escalation** + retry/failure-handling | Flows 3–4 + retry pattern |
| 12 | Power Apps Canvas - first employee dashboard screen | App skeleton |
| 13 | Power Fx - filter/search/sort; forms + galleries; role-based views | Triage interface |
| 14 | Integration test + refine | **Power Apps MVP published** |

**`EmailTickets` SharePoint list schema:**

| Column | Type | Purpose |
|---|---|---|
| `TicketID` | Text | Unique, immutable ticket id |
| `GraphMessageID` | Text | Graph **immutable** message id (dedup key) |
| `MailboxAddress` | Text | Source shared mailbox |
| `Subject` / `Sender` | Text | Email metadata |
| `Category` | Choice | Billing / Support / Sales / General |
| `Priority` | Choice | Low / Medium / High / Critical |
| `AssignedTo` | Person | Responsible employee |
| `Status` | Choice | New / Assigned / In Progress / Resolved |
| `ReceivedAt` / `ResolvedAt` | DateTime | Arrival / resolution |
| `ClassificationConfidence` | Number | AI confidence score |

**Data-protection rule:** store **metadata, not bodies**. Do not copy raw email bodies into SharePoint
unless a feature truly requires it (minimize PII at rest - `application-security.md`).

**Power Apps - 7 screens:** Dashboard (team queues + aged backlog) · Inbox (classified mail) · Ticket
Details (metadata + extracted entities + attachments) · My Tickets · **Approvals** (pending sign-offs) ·
Analytics · Administration (categories + routing rules). **Milestone (Day 14):** a published app where
an employee can view, filter, assign, approve, and move a ticket through its lifecycle.

> ⚠️ **Security honesty:** a role-based Power Apps UI is **not** a security boundary. The real control
> is **SharePoint list/item permissions + Entra group membership**. Build both.

### Week 3 - Python, Graph & AI (the engine) `(trial-independent)`

| Day | Objective | Deliverable |
|---|---|---|
| 15 | FastAPI + Pydantic project skeleton | Backend service scaffold |
| 16 | Graph ingestion module (MSAL + HTTPX) | Pulls mail reliably |
| 17 | **Ollama** local LLM - first classifier | Classification v0 |
| 18 | Structured outputs + Pydantic validation | Reliable classification pipeline |
| 19 | Confidence threshold → **human-review queue** | Uncertain cases flagged |
| 20 | Graph **write** ops - apply categories / mark processed | Round-trip to Graph |
| 21 | Integration tests + **labeled-set evaluation (≥100 synthetic mails)** | E2E AI demo + accuracy number |

**Classifier contract (structured output - insurance operations shape):**
```json
{
 "category": "FNOL",
 "line_of_business": "Marine",
 "priority": "High",
 "owning_team": "Claims - Marine Adjusters",
 "extracted": {
  "policy_number": "MAR-2026-004821",
  "claim_number": null,
  "broker_code": "BRK-0097",
  "incident_date": "2026-12-19"
 },
 "sla": { "type": "fnol_acknowledgement", "due_in_hours": 24 },
 "fraud_signal": "none",
 "confidence": 0.94,
 "requires_human_review": false,
 "reason": "Broker reports cargo damage on an active marine policy; routes to marine adjusters"
}
```
The AI does three operational jobs at once: **route** (category + LOB + owning team), **extract**
(the identifiers ops staff would otherwise copy by hand), and **prioritise** (urgency + the SLA clock).
That is the operational payoff - a mail becomes a fully-formed, pre-populated work item.
**AI-safety rules:** treat **email content as untrusted input** (prompt-injection aware); **never
trust the LLM's self-reported confidence as a calibrated probability** - calibrate it against a labeled
synthetic test set; route low-confidence / critical cases to human review.

**Enterprise reliability the backend must have:** idempotent ticket creation (dedup on
`GraphMessageID`), Graph **throttling/429 retry with backoff**, structured logging, AI-response
validation, safe attachment handling, recovery after transient API failures. **MVP = poll on a timer;**
learn Graph **change-notifications + delta queries** as a stretch.

**Recommended structure** (`enterprise-mail-ai` repo):
```
app/ api/ auth/ graph/ classification/ assignments/ sharepoint/ monitoring/ config/
tests/ unit/ integration/ fixtures/
docs/ scripts/ .env.example pyproject.toml README.md
```
Stack: FastAPI · Pydantic · MSAL · HTTPX · Ollama · pytest · Ruff · GitHub Actions.

**Milestone:** a new email arrives → Python classifies it → it appears as a SharePoint ticket.

### Week 4 - Reporting, governance, deploy, portfolio `(mixed)`

| Day | Objective | Deliverable |
|---|---|---|
| 22 | Power BI Desktop + Power Query model | Reporting model |
| 23 | DAX measures + dashboard | Operational KPI dashboard |
| 24 | Collaboration hand-off (Teams channel from a ticket) + **Bookings** adjuster-visit scheduling | Ops integrations |
| 25 | **Security review + threat model** (use `docs/templates/threat-model.md`) | Threat model + access review |
| 26 | Monitoring/logging + **operations runbook** | Runbook |
| 27 | **CI**: GitHub Actions - lint/test/build; (stretch) image → ACR → cosign/SBOM/Trivy | Green pipeline |
| 28 | E2E + performance test | Test report (≥70% core coverage) |
| 29 | Docs + demo prep (architecture, API, user guide) | Portfolio docs |
| 30 | **Final demo + skills self-assessment** | Portfolio-ready project |

**Power BI KPIs:** total received · by category · by priority · open tickets · avg resolution time ·
tickets/employee · classification accuracy · % needing manual review. (Power BI **Desktop** is free;
publishing/sharing needs Power BI Pro - keep reporting local for the portfolio.)

---

## 2b. What a real insurer needs this to DO (business-operations scope)

This platform earns its keep as a **business-operations engine**, not a compliance archive. The value is
operational: fewer mails read by hand, faster acknowledgements, work routed to the right desk the first
time, nothing dropped, and managers who can see the backlog. The capabilities below are the enterprise
features an insurance back-office actually runs on - build the ones in **Core** during the 30 days,
**design** the rest (document them; several need higher M365 licensing - see §5).

### Core operational capabilities (build these - standard-connector / Business Basic friendly)

| Capability | What it does for operations | How |
|---|---|---|
| **Auto-acknowledgement** | Customer/broker gets an instant "we've received your mail, ref #TICKET" | Power Automate reply on ingest |
| **Smart routing & triage** | Each mail lands in the correct team's queue pre-classified + pre-filled | Python AI → `owning_team` → SharePoint view |
| **Work-item creation** | A mail becomes a structured, assignable ticket (not an inbox item) | idempotent SharePoint write |
| **Assignment & load-balancing** | Distribute tickets across available staff; "My Tickets" per person | Power Apps + Power Automate round-robin |
| **Approval workflows** | Claim-payment / refund / goodwill above a threshold → manager approval | Power Automate **Approvals** |
| **SLA tracking & escalation** | Every ticket has a due-time; breaches escalate automatically | Power Automate timer + escalation flow |
| **Backlog & queue management** | Managers see open/aged/unassigned per team and per LOB | Power Apps Analytics + Power BI |
| **Status lifecycle** | New → Assigned → In Progress → Pending Customer → Resolved | SharePoint choice + audit history |
| **Attachment handling / IDP** | Loss photos, invoices, bordereaux, medical reports attached to the ticket; key fields read out | Graph attachment API + OCR/IDP (local) |
| **Collaboration hand-off** | Complex claim → a Teams channel/thread with the ticket context | Graph Teams / Power Automate post |
| **Adjuster-visit scheduling** | Book a loss-adjuster site inspection from a claim ticket | Microsoft **Bookings** / Graph calendar |
| **Task fan-out** | Sub-tasks (request docs, call broker) assigned and tracked | Planner / To Do via Graph |
| **Operational dashboards** | Volume, by-LOB, avg handle time, resolution time, per-employee throughput, reopen rate | Power BI Desktop |

### Governance that *supports* operations (design-level in the trial - see licensing §5)

Keep these **lightweight and operational**, not a compliance project of their own:

- **Per-ticket audit trail** - who touched it, when, what changed (built into SharePoint versioning - free).
- **Data minimisation** - ticket holds metadata; the body stays in Exchange (operational *and* privacy win).
- **Retention / records** - policy & claim correspondence must survive for years → **retention label** design.
- **DLP / sensitivity labels** - flag mails carrying bank details, health data (claims), PII before they spread.
- **Chinese walls** - keep underwriting and claims correspondence separate where conflicts exist (**Information Barriers**).
- **Conditional Access** - BYOD-aware access (matches this IS's BYOD scope decision, `project-governance.md`).

> ⚠️ **Licensing honesty (critical):** **Purview DLP, retention policies, eDiscovery, Information
> Barriers, and most Conditional Access** are **NOT in Business Basic** - they need **E3/E5 or
> compliance add-ons**. In the trial you **design** them (threat model + architecture +
> `docs/runbooks/`), and build the audit-trail/data-minimisation parts that *are* free. Treat the rest
> as an **accepted gap with a documented revisit trigger** (the house style - `project-governance.md`).
> Showing you know *where the licensing line is* is itself an enterprise skill.

### Operational KPIs that prove the value (Power BI)

Volume received (by mailbox / LOB / day) · auto-acknowledged % · **first-response time** · **average
handle time** · **resolution time** · open & aged backlog · tickets per employee · reassignment rate ·
reopen rate · **SLA-met %** · classification accuracy · % routed to human review. These are the numbers
an operations manager actually asks for - they're the headline of the demo.

## 2c. Core use case - sinistres → gestionnaire routing

The flagship scenario and the demo's spine: a **déclaration de sinistre** (claim notification) arrives in
the shared `sinistres@` / `claims@` mailbox. The platform reads it, determines the **type de sinistre /
branche**, and routes it to the **gestionnaire** (claims handler) responsible for that branch - with the
file pre-populated and the acknowledgement already sent. No human reads an inbox to decide "who gets this".

### Sinistre taxonomy → gestionnaire mapping (configurable reference list)

| Type de sinistre (branche) | Gestionnaire / équipe | Example routing signals |
|---|---|---|
| **Automobile** | Gest. Auto | "constat amiable", "collision", "bris de glace", policy prefix `AUTO-` |
| **Multirisque Habitation (MRH)** | Gest. MRH | "dégât des eaux", "vol", "incendie", prefix `MRH-` |
| **Dommages aux biens / Entreprise** | Gest. Dommages | "sinistre entreprise", "devis", "expert", prefix `DAB-` |
| **Responsabilité Civile (RC)** | Gest. RC | "mise en cause", "tiers lésé", "préjudice" |
| **Marine / Transport** | Gest. Marine | "cargo", "avarie", "connaissement", prefix `MAR-` |
| **Construction / Dommages-ouvrage** | Gest. Construction | "DO", "réception travaux", "désordre" |
| **Santé / Prévoyance** | Gest. Santé | "arrêt de travail", "feuille de soins" |
| **Protection Juridique** | Gest. PJ | "litige", "assistance juridique" |

This table is **reference data** (a SharePoint `RoutingRules` list, editable from the Power Apps
*Administration* screen) - **not** hard-coded. That is what lets ops change routing without a redeploy,
and what makes the model survive the licensing change below.

### How a sinistre is routed (the assignment pipeline)

```
sinistres@ mail → Graph ingest
  → AI + rules classify: type de sinistre / branche (keywords + policy prefix + broker code + attachment type, e.g. "constat amiable" ⇒ Auto)
  → look up RoutingRules: branche → gestionnaire team
  → load-balance within team (least-loaded / round-robin) → AssignedTo
  → confidence below threshold OR ambiguous ⇒ "corbeille" (unassigned triage queue) for a human
  → write SharePoint ticket (branche, gestionnaire, SLA, extracted policy/claim #)
  → auto-acknowledge the sender + notify the gestionnaire (Teams/Outlook)
  → SLA timer starts; breach ⇒ escalate to team lead
```

**Signals, strongest first:** policy-number **prefix / product code** (deterministic) → **attachment
type** (a *constat amiable* ≈ auto accident) → **subject/body keywords** → broker portfolio. Prefer the
deterministic signals; use the LLM for the ambiguous residue, and send low-confidence to the human
*corbeille* rather than guessing. **Never auto-assign a claim-payment decision** - routing is operational,
the payout stays a human + Approvals decision.

**Trial demo (with 25 users):** create 3–4 real gestionnaire users (`gest.auto@`, `gest.mrh@`,
`gest.marine@`) in an `EmailOps-Gestionnaires` group, each granted access to the shared mailbox, each
seeing only *their* queue in Power Apps. This shows genuine multi-handler routing + delegation +
role-based views - exactly what an insurer's claims desk looks like.

## 2c-bis. Insurance claims / document back-office - automate ktayl's own claims desk (internal, not a product)

> **Scope: this is built FOR the ktayl organisation's own use (the insurance IS), NOT a product to
> sell.** It extends the §2c routing into full document-handling automation of *our* claims desk. The
> two-layer model holds - ktayl-solution is the organisation's information system, not a GaaS we sell to
> third parties. (A sellable version is a *separate* startup-track question; here the beneficiary is ktayl.)

**Why we build it - the internal cost it removes.** Industry baselines show how expensive this work is to
do by hand, which is exactly what ktayl's own claims desk pays in staff time today: manual claims-document
handling ~**70 min/claim**, **labour ≈ 90% of the per-claim cost**, adjusters/handlers spend **30-40% of
their time on admin** (data entry + document retrieval), a manual claim takes **4-6 weeks** to extract/
validate/route vs **24-48h** automated, with a **3-5% field-error rate** on manual entry. For ktayl the
ROI is **our** handler-hours freed, faster turnaround, and fewer errors - not revenue.

**The operating model - the "$15/hour expert" (claims desk).** Framing after Brad Flora's YC thesis *"The
$15-an-Hour Expert"*: AI does not replace the claims worker - it turns an **ordinary generalist into an
expert** wherever a **credential is the bottleneck**, and he names **insurance claims** as a prime example
(alongside benefits, taxes, medical billing, immigration). For ktayl this is a **staffing model, not just
a tool**: a smart generalist handler, backed by the agent (ingest → **extract (IDP)** → classify/route §2c
→ draft the assessment), does work that used to require a credentialed adjuster. The **credentialed
expert's time is reconcentrated** on what only they should do - **validating the decision (HITL), the
hard / ambiguous / high-value claims, and supervising the agent** - instead of per-claim data entry.

**Effect on the claims desk.** A broader, faster-to-onboard handler pool; the specialist becomes a
**reviewer / escalation authority**, not the per-claim doer; capacity scales without one-adjuster-per-claim.
It **augments** ktayl staff - internal, not a product. Guardrails hold: the payout/decision keeps a
**human + Approvals** sign-off (§2c), AI-Act limited-risk + **HITL** (§2g), and hard cases **always** route
to the credentialed expert (never LLM-alone). *A credential should gate the judgement, not the paperwork -
the agent removes the paperwork bottleneck so the expert's scarce judgement goes where it matters.*

**Reuse map - the pieces already exist.** §2c routing + Claim intake FNOL (§2i) + **Claims Copilot (#27)**
+ Document Intelligence/IDP + the AI-platform gateway (§2g) + MCP tools (§2g-bis) + NATS/events (§2k).
This is the **internal assembly** of capabilities already on the roadmap, pointed at ktayl's own claims
operations.

**Guardrails (unchanged).** Extraction/routing is automated; the **payout stays a human + Approvals
decision** (§2c). EU-AI-Act: limited-risk + **HITL** (§2g); GDPR data-minimisation; every action cited +
audited; access scoped to the assigned ktayl gestionnaire (PBAC §2j).

**Acceptance (adds to §3).** extraction accuracy on a labelled ktayl claims set ≥ target · turnaround beats
our manual baseline (weeks → hours) · handler admin-time per claim down vs baseline · **0** unauthorised
cross-claimant access.

## 2d. Enterprise intranet (SharePoint) - the digital-workplace front door

SharePoint isn't just the ticket store - it's the **employee intranet**: the single, SSO-gated,
browser-first front door where staff find news, procedures, documents, their department workspace, **and
the mailroom app**. This is the **M365-native realization of the ktayl Digital Workplace** (product board
**#10**) - the real-Microsoft version of the capability the old self-hosted stack approximated. It fits
this IS's **BYOD / browser-first** posture perfectly (`project-governance.md`): nothing to install,
identity is the perimeter (Entra SSO + MFA).

### Site architecture (hub-and-spoke)

| Site | Type | Purpose |
|---|---|---|
| **ktayl Intranet - Accueil** | Communication site (**hub**) | Company home: news, regulatory bulletins (ACPR/EIOPA), CAT-event alerts, global mega-menu nav, search |
| **Sinistres / Claims desk** | Team site (joined to hub) | FNOL procedures, adjuster directory, **the EmailTickets queue + Power Apps triage embedded**, SLA board |
| **Souscription / Underwriting** | Team site | Guidelines, rating-table links, submission-intake status |
| **Distribution & Courtage** | Team site | Broker directory, binders, commission docs |
| **Conformité / Compliance** | Team site | GDPR procedures, DPIA templates, complaints procedure, retention policy |
| **Finance & Comptabilité** | Team site | Billing procedures, IFRS-17 refs |
| **RH / People** | Team site | Onboarding, org chart, leave, policies |
| **IT / Support** | Team site | Service catalogue, how-to, ITSM (GLPI #16) link |
| **Centre de documents** | Document library (links DMS #24) | Policy wordings, templates, procedures - single source |

**Hub pattern:** one **hub site** gives all spokes a **shared top navigation, theme, and scoped search**
- join/unjoin a department site without rebuilding nav. Brand it with the ktayl theme + logo.

### Integration with EnterpriseMail AI (why this matters here)

The intranet is where the mailroom app **meets its users**. On the **Claims desk** page, embed:
- the **Power Apps** gestionnaire triage app (SharePoint/Teams web part),
- the live **EmailTickets** queue (list web part, filtered per team / per *gestionnaire*),
- the **Power BI** operational snapshot (or a link to the Streamlit dashboard, §5c),
- the **RoutingRules** admin list for ops to edit routing without a redeploy.

So a gestionnaire's day starts on **one page**: news + their claim queue + their tasks - not four apps.

### Governance (do it right, it's a portfolio signal)

- **Permissions via Entra groups**, never per-user - `EmailOps-Gestionnaires`, `Compliance`, `All-Staff`;
 site access = group membership. Communication sites = read for all-staff, edit for owners.
- **Navigation** = hub mega-menu, curated - not auto-sprawl.
- **Search** = Microsoft Search (tenant-wide), promoted results for key procedures.
- **Viva Connections** = the **Teams/mobile** surface of the intranet (dashboard cards + feed +
 resources) - the **core experience is included** in your plan; it turns the intranet into the Teams
 home tab. (Viva **Suite** - Topics/Learning/Engage premium - is extra; design-only.)
- **Lifecycle** = a site-provisioning + naming + retention convention (even one page of it shows maturity).

### Licensing & lifecycle reality

- **Business Basic covers it:** communication sites, hub sites, team sites, news, document libraries,
 lists, Microsoft Search, and **Viva Connections core** are all included. ✅
- **Multi-user needs licensed users** to *access* - so the **full intranet is a trial-period demo**
 (with your 25 users). **Post-trial (1 user)** it becomes a **single-user showcase** → capture it with
 a screen-recorded tour + screenshots for the portfolio, same export discipline as Power BI (§5).
- **Broker extranet** (external guest access to a site) is possible via **Entra B2B guest** sharing but is
 governance-heavy - **design-only** for now; don't open external sharing in a demo tenant.

### Suggested build (runs alongside Week 2's SharePoint work - you're already in SharePoint)

| Step | Deliverable |
|---|---|
| Provision the **hub** + Accueil communication site; apply ktayl theme | branded home live |
| Create **3 department team sites** (Sinistres, Souscription, Conformité) + join to hub | hub nav working |
| Build the **Claims desk** page - embed Power Apps + EmailTickets + Power BI/Streamlit | the integrated front door |
| Add news + a document library + Microsoft Search promoted results | content + findability |
| Wire **Viva Connections** dashboard (Teams home) + Entra-group permissions | Teams/mobile front door + RBAC |

> Scope discipline: **one branded hub + Accueil + ~3 department sites + the integrated Claims desk** is a
> credible intranet MVP. Don't build 9 polished sites in the trial - build the pattern once and show it
> scales. (Provision repeatably with **PnP PowerShell** → `scripts/m365/provision-intranet.ps1`.)

## 2e. Deployment substrate - the AKS **golden path** (multi-branch IDP)

**The principle (platform-as-a-product).** ktayl runs **one shared AKS platform**, operated by the **HQ
platform team**. Branch dev teams (ktayl France, Côte d'Ivoire, Cameroun, …) **do not learn Kubernetes,
Helm, Terraform, ingress, TLS or secrets**. Their entire cognitive load stays on **their source-code
repo**. A **golden path** (paved road) carries their code from `git push` to a running, TLS'd,
observable, policy-compliant app on the org's AKS - automatically. Developers ship **code**; the platform
ships **everything else**.

This is the **Internal Developer Platform (IDP)** for the whole org, and EnterpriseMail AI's Python
backend is its **first tenant** (dogfooding - §0 Path B).

### The golden path (what a branch developer actually does)

```
Developer self-service in Backstage ("Create → New Service" scaffolder)
    │ picks: service name · language · branch/team
    ▼
A new repo is generated, PRE-WIRED with: CI (lint/test/scan/cosign/SBOM) · Dockerfile ·
    Helm wrapper chart · ArgoCD Application · env overlays · Entra/OIDC config
    │ developer writes ONLY their application code + pushes
    ▼
CI builds the image → pushes to ACR (GitHub-Actions OIDC federation, no stored secret)
    ▼
GitOps (ArgoCD app-of-apps) sees the manifest → syncs → deploys to AKS
    ▼
App is live: TLS (cert-manager DNS-01) · DNS (external-dns) · secrets (ESO → Key Vault via
    Workload Identity) · autoscaling (HPA/KEDA) · dashboards/logs/traces · NetworkPolicy · quotas
```

**The developer never writes a Dockerfile, a Helm chart, a kubectl command, or a TLS config.** The
scaffolder template provides them; the platform provides the runtime. That is the golden path.

### What the paved road gives every app "for free" (maps to this repo's `platform/`)

| Capability | Provided by | Dev does |
|---|---|---|
| CI: lint · test · **Trivy** · **cosign** · SBOM | scaffolder CI template (`.github/workflows`) | nothing |
| Image registry | **ACR** (OIDC federation) | nothing |
| Deploy / GitOps | **ArgoCD** app-of-apps (`gitops/`, `platform/argocd`) | nothing |
| TLS + DNS | **cert-manager** + **external-dns** (`platform/`) | nothing |
| Secrets | **ESO → Azure Key Vault** + **Workload Identity** | reference a key |
| Ingress / routing | **Traefik Gateway API** (`platform/ingress`) | declare a host |
| Observability | **Prometheus/Grafana** (+ Loki/Tempo) | emit standard metrics/logs |
| Policy / guardrails | **Kyverno** (`platform/kyverno`) | stay inside the rails |
| Identity | **Entra ID** OIDC (runtime, env-agnostic image) | nothing |

The paved road is **opinionated on purpose**: stay on it and everything works; step off it only with an
ADR. (Same `conventions.md` deployment-vs-code rule - app source in the branch's repo, deployment config
in `azure-cloud-platform/workloads/`.)

### The CI/CD backbone - a shared Workflow Library (reusable workflows + approved actions)

The golden path says "a scaffolded repo arrives with CI pre-wired" - the **Workflow Library is where that
CI actually lives**. It's the delivery-automation standardization layer (the sibling to the VM/AI/app
substrates), and it generalises a model you **already run**: the BMAD sync is a **shared reusable workflow
with ~15-line thin callers per repo** (`bmad.md` - *shared logic, thin callers, no drift*). Extend that to
all CI/CD.

- **Shape:** a central **org `.github` (or `ci-workflows`) repo** holds **reusable workflows**
 (`workflow_call`) + **composite actions** + a curated, SHA-pinned **approved marketplace-actions** list.
 Each product repo carries only a thin caller that `uses:` them - so `lint→test→Trivy→cosign→SBOM→build→
 **ACR**→deploy` is defined **once** and every repo inherits it; fix it in one place, no drift.
- **Encodes the Azure-native keyless pattern once:** GitHub-Actions **OIDC federation → ACR** (no stored
 secret, `cloud-ops.md`), keyless **cosign** + **SBOM** + **Trivy** + **dep-audit** - the supply-chain
 floor (twelve-factor #2) centralised, not re-implemented per repo.
- **This IS the golden-path CI:** the Backstage scaffolder (above) emits the **thin caller**; the library
 provides the logic behind it. Platform tooling / deployment-config - **not app code** (`conventions.md`).

**Discipline (so it doesn't backfire):**
- **WET-first - extract on the 3rd repeat, not speculatively** (`clean-code.md`/`reuse-first.md`). Start
 with the 2–3 workflows that genuinely recur (standard build→scan→sign→push · docs-deploy · release-please),
 not a 20-workflow library on day one.
- **Version + pin or it's a single point of failure** - consumers pin the reusable workflow to `@v1`/a SHA,
 never `@main`; third-party actions pinned to **SHA** (slopsquatting / supply-chain - the approved-actions
 list *is* a security control).

### Multi-branch tenancy - HQ platform, country branches as tenants

ktayl HQ owns the platform; each **country branch is a governed tenant** on it:

| Concern | Model |
|---|---|
| **Isolation** | one **namespace per branch** (`ktayl-fr`, `ktayl-ci`, `ktayl-cm`), or a **dedicated cluster** per branch where regulation demands (below) |
| **Access** | **Entra group per branch team** → namespace-scoped RBAC (a France dev can't touch Cameroun's workloads) |
| **Guardrails** | per-tenant **ResourceQuota**, **NetworkPolicy** (default-deny cross-branch), **Kyverno** policies, **Pod Security** |
| **Self-service** | a **branch-scoped Backstage** view - a branch sees its own services, catalog, and golden-path templates |
| **Promotion** | each branch gets **dev → prod** via GitOps (CODEOWNERS-gated prod), independently |

**Data residency (insurance-critical).** Insurance is regulated per-country; policyholder PII often must
**stay in-region**. So the tenancy model has a fork:
- **Namespace-per-branch on one regional cluster** where residency allows (cheapest; the lab default).
- **Cluster-per-region** (`terraform/clusters/{primary,secondary}`) when a branch's regulator requires
 in-country/in-region data - ArgoCD multi-cluster deploys the *same* golden-path app to the branch's
 own cluster. This is the S11 multi-cluster/DR track of the learning roadmap. **→ ADR** (residency vs
 cost: don't spin a cluster per branch until a regulator forces it - the need-first gate).

### How EnterpriseMail AI proves the platform

The `enterprise-mail-ai` backend is scaffolded **through** the golden path (Backstage → repo → CI → ACR →
ArgoCD → AKS), deployed into the **HQ/Claims tenant namespace**, pulling its Graph credential from **Key
Vault via Workload Identity**. One real workload riding the paved road end-to-end = the proof that a
branch team could do the same with *their* app and never see a YAML file. Future branch apps (a local
claims portal, a country-specific pricing tool) onboard the **identical** way.

### Lifecycle & cost (lab honesty)

The AKS platform is **ephemeral** (`down.sh` + `nightly-destroy`, ADR-0004) - the golden path is stood up
and demonstrated **per session**, not left running (€0 when idle). Multi-branch = **namespaces on one
cheap cluster** for the demo; **cluster-per-region is a residency stretch** with real cost, done on a lab
day and destroyed after. The IDP pattern is what's portable - the running cluster is disposable.

> **Portfolio framing (Platform Engineer role):** *"I built an Internal Developer Platform on AKS with a
> Backstage golden path so stream-aligned branch teams deploy to the org's cluster without Kubernetes
> knowledge - multi-tenant, policy-guardrailed, with a data-residency escape hatch to per-region
> clusters."* That sentence is a Platform/DevOps interview in one line.

## 2f. ktayl Assist - self-hosted Copilot alternative (permission-aware enterprise RAG)

**Why:** Microsoft 365 **Copilot ≈ $30/user/mo on annual commitment** (on top of base licenses) - a
non-starter for a cost-floor tenant, the same per-seat economics rejected for BI (§5c). Instead, build a
**self-hosted, permission-aware RAG assistant** over Graph-accessible content (SharePoint documents per
service + the shared mailboxes). Lead with the honest name - **"ktayl Assist: a permission-aware
enterprise RAG assistant"**, *not* "a Copilot clone".

### Reuse map - ~80% already exists (reuse-first, don't rebuild)

| Capability | Already have | New work |
|---|---|---|
| LLM gateway + **budget hard-cap** | **LiteLLM** (shared-infra) | - |
| Vector store | **Qdrant** | ACL-aware payload schema |
| Embeddings | `text-embedding-3-small` (Azure) | - |
| Doc → text / OCR / IDP | **Indra / Docling / markitdown** | wire to Graph source |
| Chat UI | **Open WebUI** (custom) | SSO + per-user identity passthrough |
| Obs + evals | **Langfuse** | retrieval-quality + leak evals |
| PII guard | **Presidio** | sensitivity labelling |
| RAG pipeline | minicloud `rag-ingest` pattern | **Graph connectors + security trimming** |

**The genuinely new work is small and bounded:** Graph **connectors** (SharePoint + mail, *with ACLs*)
+ **security-trimmed retrieval** + **delta/freshness** sync. A connector + authorization layer on an AI
platform you already run.

### THE make-or-break requirement: security trimming (non-negotiable)

Naïve "index all SharePoint docs" RAG is a **data-leak**: a Claims user could get an answer sourced from
a Compliance/HR/PII document they may never open. For an insurer (claims health data, policyholder PII)
that is a governance failure, not a bug. **Rule: ingest each document *with* its permissions; filter
retrieval by the asking user's identity.**

```
Ingest: Graph → doc + metadata + ACL (Entra groups/users allowed to read) + sensitivity
     → OCR/IDP (Indra/Docling) → chunk → embed
     → Qdrant payload { text, service, source_url, acl:[group/user ids], sensitivity }

Query:  user asks (Entra SSO) → embed query
     → Qdrant search FILTERED by acl ∋ the user's Entra groups  ← security trimming
     → LiteLLM (grounded context + CITATIONS) → only answers this user is allowed to see
```

**Demo this as the headline:** ask the *same* question as two different users → different, correctly
scoped answers. That one demo is the whole enterprise differentiator.

### Cost model - beats Copilot by decoupling "who can ask" from "who holds an M365 seat"

- **Ingestion = app-only Graph** (`Sites.Selected` per-site grant + `Mail.Read`, access-policy-scoped) →
 **license-independent** (same trick as §5b). Prefer **`Sites.Selected`** over `Sites.Read.All` for
 least privilege - grant only the service sites that are indexed.
- **Users authenticate with their Entra identity (cheap/free)** and are trimmed by **group membership**
 - no $30 Copilot seat needed to ask.
- You pay **usage** (embeddings + tokens, **capped by LiteLLM `max_budget`**), **not per-seat** - scales
 for an org where most people query occasionally.
- *Caveat:* serving M365-sourced content to Entra users without M365 seats is a standard internal-LOB-app
 pattern, but **verify tenant licensing terms**; frame it clearly as an **internal knowledge tool**, not
 content redistribution. **→ ADR.**

### Honest limits - where Microsoft still wins (so scope it)

- Copilot has maintained connectors to **all** of M365 (Teams chats, OneDrive, calendar) + a real-time
 semantic index with exact ACL fidelity (nested groups, sharing links, item-level perms). Matching that
 breadth + freshness is real engineering.
- **Graph throttling** at scale + **permission-sync complexity** (nested groups, sharing links) are the grind.
- **Do NOT try to index all of M365.** **v1 scope:** SharePoint document libraries + the shared mailboxes
 for **2–3 services** (Claims, Compliance, Underwriting), access-trimmed, grounded Q&A **with citations**.
 Agentic actions (draft a reply, create a ticket → into the mailroom app) are a **stretch**.

### Freshness

**Delta queries / change notifications** (not full re-crawl) keep the index current - incremental
upsert/delete into Qdrant, mirroring ACL changes too (a revoked permission must drop the chunk's access).

### Fit with the rest of the platform

- **Deploy via the golden path on AKS** (§2e) - ktayl Assist is a golden-path tenant like the mailroom backend.
- **Surface it in the intranet** (§2d) - an **"Ask ktayl"** box on Accueil + a per-service assistant on
 each department page (a Claims assistant grounded only in claims docs, still user-trimmed).
- It's the **AI capstone** of the learning roadmap (S9/S12 AI track); evals + tracing in **Langfuse**.

### Risks to hold the line on

1. **Security trimming done wrong = leak** - it's the *core requirement*, not a feature. Add an **eval
  that tries to leak** (user A must never retrieve a doc only user B can read).
2. **Scope creep** - resist "index all of M365"; do 2–3 services well, with citations.

> **Portfolio framing (AI / Platform Engineer):** *"I built a permission-aware enterprise RAG assistant -
> a self-hosted Copilot alternative - with document-level security trimming, grounded citations, and
> usage-capped cost, reusing an existing LiteLLM/Qdrant/Langfuse platform and avoiding per-seat Copilot
> economics."*

## 2g. ktayl AI Platform - shared foundation for enterprise AI agents (the paved road for AI)

**Reference model:** large regulated European insurers run an internal **enterprise AI platform** for
**developing, deploying and operating AI agents securely**. It is **not** one business app (e.g. a claims
agent or a cyber-underwriting agent); it is the **technical foundation** every department builds *on*.
ktayl needs the same thing.

### The problem it solves (duplication)

Several ktayl departments want AI, each a distinct use case:

- **Claims** → an agent to analyse incoming claim documents (the mailroom classifier, §2c).
- **Underwriting** → an agent to evaluate submissions.
- **Finance** → an agent to explain financial reports.
- **Operations** → an agent to classify and route requests.

Without a shared platform, **each team re-establishes the same nine things**: model access · Azure infra ·
authentication · network security · app hosting · deployment pipelines · monitoring · compliance controls
· evals. **The AI Platform eliminates that duplication** - one standardized, secure, governed environment;
teams bring the *agent logic*, the platform provides the rest. (It is the **AI-specialised profile of the
golden path (§2e)** - golden path = how any app ships; AI Platform = the model/agent capabilities that app
inherits.)

### What the ktayl AI Platform provides (mapped to the stack you already run)

| Capability | ktayl implementation - **self-hosted** (cost-floor, sovereign) | ktayl **Azure-native** variant (enterprise-managed) |
|---|---|---|
| **Model access** | **LiteLLM gateway** - one endpoint, per-team/per-agent **keys + budget caps** | **Azure OpenAI** behind the same gateway |
| **AI dev environment** | repo scaffold + notebooks + Langfuse | **Azure AI Foundry** (managed) |
| **Hosted agents** | agent containers on **AKS** via the golden path (agent / crew-agent patterns) | Foundry **hosted agents** |
| **Vector / RAG** | **Qdrant** + the §2f ingest pipeline | Azure AI Search *variant* |
| **Private networking** | egress **default-deny NetworkPolicies** + **ADR-0007** private networking | **Private Endpoints** to Azure OpenAI/Foundry |
| **Managed infra** | the golden path (§2e) - teams configure no Azure resources | Foundry-managed |
| **Security hardening** | Entra OIDC · Workload Identity · Key Vault via ESO · Kyverno | corporate baseline, consistently |
| **CI/CD** | the scaffolder pipeline (build→ACR→cosign/SBOM→ArgoCD) | same |
| **Monitoring / evals** | **Langfuse** (tracing + evals) + Prometheus/Grafana; **`agent-evaluation.md`** | Foundry eval + Azure Monitor |
| **FinOps / cost control** | LiteLLM **`max_budget` hard-cap** per team; **`agent-finops.md`** | Azure budgets |
| **Compliance** | **Presidio** PII redaction, model allow-list, audit; `llmops.md` | corporate controls |

**The LiteLLM gateway is the key abstraction:** it fronts Azure OpenAI **and** Bedrock/Anthropic/self-
hosted behind one API with per-agent keys + budgets, so a department agent is written once and the
platform decides the backing model (your **Bedrock-primary + Azure-fallback** model strategy) - plus
per-team **isolation + spend caps** for free. Governance is already codified: `agent-engineering-
principles.md`, `agent-evaluation.md`, `agent-finops.md`, `llmops.md`, the `wire-llmops` skill.

### AI-Act-by-design - tier EVERY AI use case at the gate (before build)

With many AI systems on the platform (mailroom classifier §2c · ktayl Assist §2f · the **Claims Copilot** ·
the **Underwriting Copilot** · department agents · reserve/error explainability), **EU AI Act risk
classification is a GATE before each build, not a bolt-on** - compliance-by-design (`bmad-compliance.md`
regulatory layer + the `ai-act-gate`). Every AI use case is tiered at the governance gate; **controls
scale with the tier**, and they **spike the moment AI influences a decision with consequences for a person.**

**Proportionate tiering (don't over-classify):**
- **Prohibited** - N/A (no social scoring etc.).
- **High-risk (Annex III)** - insurance **life & health risk-assessment + pricing for *natural persons***.
 **ktayl is B2B / industrial P&C → MOSTLY *limited-risk*, NOT Annex-III high-risk.** Classify
 proportionately (per `bmad-compliance.md`); **GDPR Art. 22** (no solely-automated decision with
 legal/significant effect) often bites harder than the AI Act here.
- **Limited-risk** - transparency obligations: **disclose it's AI** (a copilot/chatbot tells users),
 label AI-generated content. Most ktayl copilots live here.
- **Minimal-risk** - the rest.

**HITL is the primary mitigation** - the ktayl posture (**deterministic rules + AI reasoning + human
decision**; copilots *augment, the human decides*) is *exactly* what keeps assistive copilots out of
high-risk **and** satisfies GDPR Art. 22. Never LLM-alone for a material/regulatory decision.

**Per AI system (the conformity evidence):** a **system card** (purpose + tier + data + limits), an
**eval report** (`agent-evaluation.md` - accuracy/robustness), **data lineage**, and **traceability**
(Langfuse) - the `documentation-standard.md` #9 AI docs. **Maintained in an AI use-case register** (tier ·
controls · owner · evidence per system) - with this many AI systems, that register *is* the AI-governance
map (the same discipline as the obligations register).

### AI use-case register - the agent portfolio (covered + to-build)

Benchmarked against a 65+-agent enterprise catalogue (StackAI, Insurance section). **Discipline:** a
RAG-chat "ask-the-docs" use case is **NOT a new agent** - it's a scoped instance of **ktayl Assist (§2f) /
Knowledge Assistant #18** (the #19 differentiation test: an agent must do a thing Open WebUI can't - tools/
actions/cross-check/route). Each agent is HITL + evaluated + AI-Act-tiered (above).

**✅ Covered:**

| Catalogue agent | ktayl home | Type |
|---|---|---|
| Underwriting Assistant | **Underwriting Copilot** = ktayl-ai-copilot UW (#19) | agent |
| Claim Preparation | **Claims Copilot** = ktayl-ai-copilot claims (#19) | agent |
| FNOL Agent | **mailroom §2c + claim intake §2i** | agent |
| Claim Processing | **ktayl-claims + Claims Copilot + §2c routing + PBAC** | agent |
| Policy Q&A / Form Processing | **ktayl Assist §2f** (RAG) / **OCR-IDP §2f** | assistant / capability |

**➕ To build (missing/under-named) - add to the roadmap:**

| Agent | Home | Why / discipline | Tier |
|---|---|---|---|
| **IT Help Desk Agent** | ITSM **#16** (on GLPI) | resolve common tickets, route complex *with context* - agentic (not chat) | minimal/limited |
| **Regulatory Compliance Agent** | Compliance **#15** | cross-check docs vs rules, flag gaps, audit-ready - **deterministic-rules + AI + HITL, never LLM-alone** | limited |
| **Billing/Payment Reconciliation Agent** | Finance **#14** / Billing | match payments↔policies, flag discrepancies - reuses the **reconciliation engine** (Retrieva-proven) | limited |
| **Data/Analytics Q&A (text-to-SQL)** | Data Platform **#5** | NL queries over the warehouse - **read-only, HITL** (no decision; text-to-SQL accuracy risk) | limited |
| **Broker Policy Helpdesk** | Distribution **#13** | policy-grounded Q&A for brokers - **a scoped ktayl Assist instance** (via broker portal/CIAM), *not* a new engine | limited |
| **Meeting/Call Summarizer** | cross-cutting | summarize claims/UW meetings → decisions/actions - **low prio**; M365-native option | minimal |

All run on the AI platform (§2g) via the golden path; each gets a system card + eval + tier before build.

### The decision rule - call the gateway vs build a hosted agent

For any new AI use case, pick the lightest option that fits:

| | **Option A - inference in an existing app** | **Option B - a hosted agent on the AI Platform** |
|---|---|---|
| **When** | basic LLM inference: classify / extract / summarise inside an app you already run | multiple tools, complex reasoning, multi-step, or a **reusable** capability several teams share |
| **How** | the app just **calls the LiteLLM gateway** (an approved endpoint + key) | scaffold a **hosted agent** (golden path) with tools, memory, evals |
| **Example** | the **mailroom classifier** (§2c) - one call, structured output | **ktayl Assist** (§2f) - RAG + tools + citations, shared across departments |

Default to **A**; graduate to **B** only on a forcing function (reuse, tools, complexity) - the same
monolith-first discipline as `architecture-strategy.md`. **Before either**, verify the **approved model
endpoint, the auth method, and private-network routing** (don't assume egress/endpoint).

### Decision: Azure AI Foundry - cost-controlled via the gateway (hybrid)

**Chosen path:** build the AI Platform on **Azure AI Foundry + Azure OpenAI** (managed models, hosted
agents, Foundry evals, Private Endpoints) - the enterprise-native substrate - **but keep the self-hosted
LiteLLM gateway in front of it as the cost-enforcement layer.** This is the best of both: Foundry's
managed capabilities + the gateway's **hard budget caps** (which Foundry/Azure Budgets do **not** give
you). Self-hosted Qdrant + Langfuse are retained to avoid fixed Azure add-on costs.

> **The core reason the gateway stays:** **Azure Budgets only _alert_ - they never stop spend.** A
> runaway loop or a leaked key would blow the budget before an email alert lands. **LiteLLM `max_budget`
> is a _hard_ cap** that *blocks* calls when hit. So every Foundry/Azure OpenAI call routes through the
> gateway → per-team/per-agent key + spend cap + rate limit. You already run this pattern (LiteLLM
> `max_budget` in front of Azure OpenAI, `text-embedding-3-small`/`gpt-4.1-mini`) - Foundry extends it.

### How we don't exceed budget (Foundry cost controls - concrete)

| Lever | Rule | Why |
|---|---|---|
| **Pay-go, NOT PTU** | Use **standard pay-as-you-go** token pricing; **never Provisioned Throughput Units** | PTU is a large fixed hourly commitment - the opposite of cost-floor |
| **Gateway hard cap** | Every call via **LiteLLM**; per-team/per-agent **`max_budget`** + RPM/TPM limits | the only mechanism that *stops* spend, not just warns |
| **Cheap models + allow-list** | `gpt-4.1-mini` / mini-tier + `text-embedding-3-small`; block expensive models at the gateway | 10–30× cheaper per token; no accidental GPT-4-class calls |
| **Deployment TPM quota** | Set a **conservative Tokens-Per-Minute** limit on each Azure OpenAI deployment | caps throughput → caps worst-case cost |
| **No AI Search Standard** | Keep **Qdrant** (self-hosted) for RAG, or Foundry's built-in vector store | Azure AI Search Standard is a ~$75+/mo fixed cost |
| **Minimal Private Endpoints** | Only the PEs you need (each ≈ $7/mo + data) | PE sprawl is a silent fixed cost |
| **Monitoring OFF by default** | No Container Insights / heavy Log Analytics (ADR-0004); rely on **Langfuse** per-request cost | Log Analytics ingestion balloons |
| **Caching** | LiteLLM response + prompt caching | repeat queries cost ~0 |
| **Dedicated budget + action group** | A **Foundry/AI resource-group budget** with alerts **20/25/30** wired to an **action** (disable the deployment key / page you), not just email | makes the alert actionable, not passive |
| **Ephemeral where possible** | Tear down hosted-agent compute per session; Foundry hub idles cheap if no PTU/AI-Search/always-on compute | €0 when idle, the lab discipline |
| **Spend observability** | **Langfuse** (per-request token cost) + LiteLLM per-key spend + **Azure Cost Management** | catch drift the day it happens, not month-end |

**Budget fit:** this rolls into the existing **token budget ≤ €20/mo** (ADR-0004); the **LiteLLM
`max_budget` is the hard ceiling**, Azure Budgets are the early-warning. If the subscription is
credit-based (student/sponsored), the **credit itself is a hard cap** - the best guardrail of all.

**→ ADR:** *AI Platform on Azure AI Foundry with gateway-enforced hard budget caps* - record the pay-go/
no-PTU choice, the model allow-list, the gateway-as-enforcement decision, and the teardown policy.

### Fit - this unifies the whole AI story

The mailroom classifier (§2c), **ktayl Assist** (§2f), and future department agents (Underwriting,
Finance, Operations) are all **tenants of the ktayl AI Platform**, not bespoke builds. Each is
Option-A-or-B on the *same* governed foundation - the apps-are-apps, platform-is-the-foundation
distinction. It's the capstone of the learning roadmap's AI track (S9/S12).

> **Portfolio framing (AI Platform Engineer):** *"I built an internal AI Platform - a governed paved road
> for enterprise AI agents (model gateway with per-team budgets, hosted agents on AKS, private networking,
> evals + tracing, PII + compliance controls) - so business teams ship agent logic without reinventing
> secure AI infrastructure."*

### Model customization - when to fine-tune (and how)

**Default = prompt-first.** Start with the best-fit model via the gateway + a good prompt + RAG grounding.
**Fine-tune only on a forcing function** - and the proof is always **held-out examples never seen in
training** (`agent-evaluation.md`); that's where you measure whether the gain holds. Two main reasons to
fine-tune a model for a task:

1. **Same quality, lower cost.** A large model does the task well but costs too much at your volume. Test a
   **small model + a good prompt** first; if a gap remains, fine-tune it and check it reaches the target
   quality at a **lower total cost - training + maintenance included.**
2. **Better decisions on hard/edge cases.** The model has the right information but errs on certain edge
   cases. Fine-tune on **annotated examples showing which decision to take - including when to abstain**
   if the evidence is insufficient (the HITL / never-LLM-alone discipline, §2g).

**Other legitimate cases:** produce a deliverable to a team's expected format/vocabulary (train on corrected
reports) · **better tool use** in an agent (choose the right tool + fill its args) · **shrink a very long
prompt** (same quality with fewer tokens after learning the repeated examples → token savings, same model) ·
**language/domain adaptation** for under-represented jargon (that's **continued pre-training** on raw domain
text, different from SFT - but if the need is just to know a document's content, give it the document at
answer time first - RAG).

**Distillation (the cost path, = reason 1):** a **teacher** (large) generates target answers, a **student**
(small) is SFT'd to reproduce them, then both are evaluated on new, verified examples. **Caveat:** if the
teacher errs on hard cases, those errors transfer to the student → use **expert-corrected examples or
verifiable business rules** as targets (reason 2). E.g. invoice-field extraction: teacher → `invoice→JSON`
pairs → SFT the student → eval both on new invoices with verified values.

**The two axes (combine one of each - e.g. SFT + LoRA):**

| What you teach it | Data | When |
|---|---|---|
| **SFT** (supervised) | `input → expected output` pairs | you can show exactly what to produce |
| **DPO** (preference) | same input, a preferred + a rejected answer | you can compare two answers (e.g. prefer the one that cites evidence + abstains) |
| **RL fine-tuning** | generated answers you can **score automatically** | the result is verifiable (e.g. code that passes tests) |
| **Continued pre-training** | raw domain/language text | expose the model to domain vocabulary (precedes an SFT) |

| How you change params | What changes |
|---|---|
| **Full fine-tuning** | all weights - most memory/compute |
| **LoRA** | base frozen, train small added adapters |
| **QLoRA** | LoRA adapters on a 4-bit-quantized base - least memory |

**On this platform:** fine-tuning/distillation runs are an **AI-platform capability (§2g)**, cost-metered
(`agent-finops.md` - training is a one-off cost that must beat the inference saving), gated by a **held-out
eval** (a regression is a blocker), traceable in Langfuse, and tiered by the AI-Act gate like any model
change. **Default to prompt+RAG; fine-tune on a forcing function; prove it on unseen data.**

### 2g-bis. MCP - the governed tool & data layer for every agent (`ktayl-mcp`)

**The problem it solves (N×M → N+M).** The roadmap has many agents (Claims Copilot #27, Underwriting
Copilot #29, ktayl Assist §2f, the 6 to-build agents §32) and many systems (ktayl-core modules, claims,
policy, Odoo, data platform, SharePoint/Graph, the integration platform §2i). Wiring each agent to each
system by hand is the exact **N×M fragmentation** §2l warns against. **MCP (Model Context Protocol)** is
the standard that makes it **N+M**: each system exposes **one MCP server** (tools + resources + prompts),
and every agent speaks one protocol to all of them. It is the **AI-agent twin of the integration
platform** (§2i): ktayl-integration carries system↔system events/APIs; **ktayl-mcp** carries
system→agent capabilities.

**Why it will be highly needed (not optional).** As agent count grows, MCP becomes the paved road for
tool/data access - without it every agent re-implements auth, pagination, schemas and guardrails per
system, and you rebuild a distributed monolith of glue. With it, a new agent gets ktayl's capabilities
"for free", and a system upgrade is one MCP server change, not N agent changes.

**What `ktayl-mcp` provides (mapped to the stack).**

| Concern | How |
|---|---|
| **Servers** | one MCP server per domain/system - `claims`, `policy`, `mdm`, `data-platform` (text-to-SQL, read-only §32), `docs/SharePoint`, `integration` - exposing scoped **tools** (actions) + **resources** (read) + **prompts** |
| **Auth & identity** | the agent calls with an **Entra**-issued token; the MCP server enforces **PBAC** (§2j) + per-tool scopes - the agent never gets broader access than the user/service it acts for |
| **Security trimming** | resources are **permission-trimmed** by Entra group (the same non-negotiable as ktayl Assist §2f) - an agent only ever sees what its caller may see |
| **Governance** | every tool call **audited + traced in Langfuse** (§2g), rate-limited + cost-metered via the gateway; destructive tools gated by **HITL/Approvals** (never auto-payout, §2c) |
| **Discovery** | MCP servers registered in **Backstage** (the integration platform catalog §2i) so an agent/author finds the right capability |
| **Transport** | internal (Streamable HTTP) on AKS; the same servers are what ktayl Assist / Copilots / Claude-Code-style tools consume |

**Build discipline (need-first, same as everything else).** Start by extracting MCP tools from the
**first two agents that share a system** (Claims Copilot + the mailroom §2c both need claims/policy) -
WET until the 3rd consumer, then make it a shared `ktayl-mcp` server. **Reuse, do not rebuild**: wrap the
existing ktayl-core/integration APIs as MCP tools; do not write new business logic in the MCP layer (it is
a *protocol adapter + policy gate*, not a service). Boundary (RI-05): reusable capability → the MCP
platform; business-specific logic → the domain.

**Decision (→ ADR).** **Adopt MCP as the agent↔system standard**; `ktayl-mcp` is a thin protocol+policy
layer over existing APIs, auth via Entra + PBAC, trimmed + audited. Externalise a shared MCP gateway only
on the forcing function of **≥2 agents sharing ≥2 servers** (else in-repo tools). Ties §2f (Assist) · §2g
(AI platform) · §2i (integration/MDM) · §2j (PBAC) · §2l (cohesion) · §32 (agent portfolio).

## 2h. ktayl VM Platform - governed VM infrastructure (the IaaS paved road)

**Reference model:** enterprises run a **VM platform** that provisions, manages and operates virtual
machines in a standardized, secure, maintainable way - the IaaS foundation on which applications,
databases, scheduled jobs, and **automation workloads** run. It is **not** a business app; it provides the
*machine*, the business workload provides the automation. ktayl needs the same, as the **counterpart to
the container golden path (§2e)**.

### The problem it solves (duplication, again - but for VMs)

Some workloads can't be containers. Without a shared VM platform, each team would separately: buy/maintain
servers, configure VMs ad-hoc, arrange networking + firewall rules, manage backups + patching, wire
monitoring, and coordinate security. The VM Platform **standardizes all of that** behind one Terraform
module - even a VM is governed.

### Containers-first - the VM platform is the sanctioned escape hatch, not the default

> **Default remains containers on AKS (§2e).** The VM Platform is for the **minority of workloads that are
> genuinely forced off containers**, each justified by an ADR:
> - **Windows-only** desktop apps / **RPA / UI-automation bots** (a browser/GUI-driving automation that
>  needs a real Windows desktop session - the canonical VM case).
> - **Legacy / vendor appliances** that ship as a VM image and aren't containerizable.
> - **Un-containerized databases** or software with hard host dependencies.
> - **Specialised compute** (certain GPU / licensing-bound software).
>
> If it *can* be a container, it goes on the golden path. The VM is chosen only on a forcing function.

### App hosting on a VM - justify it over AKS (the decision gate)

The VM platform **can host applications**, not just automation/legacy workloads - but **AKS (§2e) is the
default**, and choosing a VM for an app means **forfeiting everything the golden path gives for free**
(autoscaling, self-healing, GitOps deploy, TLS/DNS/secrets/observability wired in, density - many apps on
one cheap cluster). So VM-hosting an app requires a **written justification (ADR)** that one of these
genuinely holds:

| Justified reason to host an app on a VM | Why AKS doesn't fit |
|---|---|
| **Vendor-certified on a specific OS/VM only** (COTS insurance software) | unsupported/uncertified in containers → you lose vendor support |
| **Host-bound licensing** (per-core/per-socket, dongle, MAC-locked) | container scheduling breaks the license model |
| **Windows desktop / GUI / RPA session** | needs a real interactive OS session, not a pod |
| **Monolith with hard host dependencies** / not containerizable without a costly refactor | re-platform effort ≫ value right now |
| **Lift-and-shift (rehost) migration** - fastest path to cloud now, containerize later | time-to-cloud beats refactor; schedule the replatform as follow-up |
| **Kernel / driver / specialised host access** (certain GPU, custom networking) | pod abstraction can't grant it |

**If none of these holds → it's an AKS app.** "A VM is simpler for one app" is **not** a valid reason here
- the golden path makes AKS the *simpler* path for a container-ready app, and the cluster is shared, so a
VM is usually *more* cost + ops, not less. Record the chosen reason in the app's ADR; if it's a
lift-and-shift, record the **containerize-later trigger** too.

### Capabilities (standardized via Terraform `vm` module → `terraform/modules/`)

| Capability | ktayl implementation |
|---|---|
| **Virtual Machines** | approved images + sizes + mandatory tags; **B-series burstable / Spot** by default |
| **Access & Permissions** | **Azure Bastion** (no public RDP/SSH), **Entra login to the VM**, **Just-In-Time** access (privileged, time-boxed) |
| **Storage** | **Azure Files** share between VMs + **Blob** for installers/scripts; managed disks (30–64 GB Std SSD, ADR-0004) |
| **Networking** | VNet/subnet/**NSG**, a firewall-rule **request flow**, publish a service privately (**ADR-0007**) |
| **Backup & Maintenance** | **Azure Backup** (Recovery Services Vault) + **Azure Update Manager** (patching schedule) |
| **Troubleshooting / Obs** | **Grafana** + Azure Monitor metrics/logs - reuse the platform observability stack |
| **Identity for workloads** | **Managed Identity** → Key Vault (same zero-secret model as the containers) |

### Cost reality - VMs don't idle to €0 as cleanly as AKS (be honest)

A running VM bills continuously - it breaks the "destroy rather than stop" model (ADR-0004) more than AKS
does. Controls:
- **Auto-shutdown schedules** + **deallocate when idle** (a deallocated VM bills only for its disk).
- **Spot / B-series** sizing; smallest viable SKU.
- **Ephemeral per-session** for demo VMs (Terraform `apply`/`destroy` like the cluster).
- **The real tension:** an **always-on** workload (an RPA bot that must run on a schedule) is a genuine
 standing cost - size it minimally, deallocate between runs, and **ADR the always-on exception**.

### Fit - the three-substrate picture is now complete

ktayl now has the full substrate story a real insurer runs:
- **Containers → AKS golden path (§2e)** - the default for all new apps.
- **VMs → VM Platform (§2h)** - the governed escape hatch for non-container workloads.
- **AI agents → AI Platform (§2g)** - the model/agent capabilities apps inherit.

All three share the same spine: **Terraform IaC · Entra identity · private networking (ADR-0007) ·
Key Vault secrets · Grafana observability · budget guardrails (ADR-0004).** That consistency *is* the
platform.

> **Portfolio framing (Cloud / Platform Engineer):** *"I built both paved roads - a container golden path
> on AKS and a governed VM platform (Bastion, JIT access, Azure Backup, Update Manager, private
> networking) via Terraform - so teams run containers by default and VMs only on a justified exception,
> every workload governed the same way."*

## 2i. ktayl enterprise application portfolio - domain backlog + service-extraction strategy

The substrates (§2e–§2h) are **where** things run; this is **what** business software runs on them - the
insurance IS domains. Governing rule (`architecture-strategy.md`): **modular-monolith-first** - new
business domains are **modules in `ktayl-core`** (Spring Boot + Spring Modulith, Java 21); a domain is
extracted into its **own service only on a forcing function.**

### The rule - you don't extract for a language, you extract for a reason

**You don't carve out a service because you want Go/C# - you carve it out because the domain has a
_forcing function_ that justifies it. The language follows the reason.** Invert that order and you build a
**distributed monolith**: all the cost of distributed systems, none of the benefit.

### The independence test - 6 real reasons

A domain earns its own service if **at least one** is true - otherwise it stays a `ktayl-core` module:

1. **Different runtime** - needs a tech the Java monolith can't host well (Python AI stack, GPU).
2. **Different load profile** - radically different throughput/latency (high-read lookup, heavy periodic batch) → must scale alone.
3. **External boundary** - faces third parties (brokers, reinsurers, EDI/SFTP) → distinct integration + security surface.
4. **Own lifecycle / cadence** - releases on a different rhythm (experimental, quarterly close).
5. **Fault isolation** - must be able to fall without taking the core down (bulkhead).
6. **Distinct data ownership** - owns a data domain others consult but don't own.

> **"I want to learn Go/C# / have it in the portfolio" is NOT an architecture reason.** It's legitimate -
> but **own it in the ADR as an accepted trade-off**, don't disguise it as a scaling need.

### Domain build backlog (source = each repo's README epic backlog)

> ⚠️ **SI consolidation (2026-11-13):** most domains below are **modules in `ktayl-core`**, not standalone
> services/repos. "To build" usually = a ktayl-core module. Exceptions = `ktayl-integration` (transverse
> platform), `ktayl-mdm`, `ktayl-ai-copilot` (full products).

### ktayl-core = the core insurance-administration backbone

`ktayl-core` (#28) is the ktayl equivalent of a classic **core insurance-management system**
- the operational backbone for running industrial insurance across many carrier entities/countries. Its
scope maps 1:1 onto the six core domains, as a **modular monolith** surrounded by a few
forcing-function-extracted services + Odoo:

| Core-system domain | ktayl home |
|---|---|
| **Contract** (policy lifecycle, renewals, endorsements, cancellations) | ktayl-core **`policy` module** (folded-in PAS, ADR-014) |
| **Premium** (calc, taxes, receivables, coinsurance) | ktayl-core **Billing (BILL-01)** + **ktayl-underwriting** (rating) + coinsurance (distribution) |
| **Claims** (FNOL → reserves → payments → settlement) | **ktayl-claims** (live service; next fold-into-core candidate) |
| **Closing** (monthly / annual financial close) | **Odoo** (finance SoR, FIN-05) - ktayl-core posts to it |
| **User Administration** (users, roles, permissions, tenant) | **Entra + ktayl-iam (IGA) + PBAC** (§2j) - externalized, not per-app |
| **Global Operations** (multi-entity carriers, branches, countries) | multi-branch tenancy (§2e) + **International Programs #23** + entity-scoped PBAC |

**Three deliberate improvements over a classic monolithic core (the interview points):**
1. **Modular monolith, not a big ball of mud** - Contract/Premium/Closing are bounded *modules* (Spring
  Modulith `verify()`), cohesive but not entangled.
2. **Externalized identity, not embedded user-admin** - the "User Administration" domain is replaced by
  **Entra + ktayl-iam + PBAC** (§2j): centralized, governed, auditable.
3. **Finance to a dedicated SoR (Odoo)** - "Closing" isn't bolted into the core; ktayl-core *posts* to Odoo
  (the gross→finance seam done right).

**Required domain concept to make explicit - the legal-entity / carrier dimension.** A multinational
insurer runs **many carrier entities** (which entity carries/participates in a policy, coinsurance shares,
entity-scoped data). ktayl has the *deployment* side (multi-branch tenancy §2e) and the *authz* side (PBAC
entity boundaries §2j), but the **carrier/entity dimension inside the ktayl-core domain model** must be
explicit - a first-class dimension on policy/premium/claim (entity-scoped data + entity-boundary authz),
not an afterthought. **→ note in the ktayl-core architecture / data model.**

### Reserving - case + actuarial, with the ground-up-vs-covered dual value

Claims **reserving** (estimating the insurer's financial exposure on an open claim) is covered at two levels:

| Level | ktayl home |
|---|---|
| **Case reserve** (per claim - the ground-up calc) | **ktayl-claims** (the core system's Claims domain: reserves) |
| **Actuarial / portfolio reserving** (IBNR, ultimate, triangles → pricing) | **FIN-03** + the **C# actuarial/IFRS-17 engine** (§2i carve-out, decision #13) |
| **Contract-data integration** (limits/deductibles/layers) | **ktayl-claims → ktayl-core `policy` module** (in-process, not manual entry) |
| **Validation / data-quality / explainability** | domain rules + Grafana/Power BI DQ dashboards + **AI-copilot** reserve-explainability (§2f/§2g) |

**Required domain-model concept - the dual-value reserve (the ground-up reserving core insight).** A reserve must capture
**two values, not one**: the **ground-up (total economic) loss** suffered by the customer **and** the
**covered/insured amount** after applying the policy's **deductible + limit + layers** (pulled from
ktayl-core policy). Recording only the payable amount (the historical anti-pattern) loses the true loss
size → degrades actuarial models + pricing. Capturing both is the fix → make it **first-class in the
ktayl-claims reserve model.** The data chain this feeds: **ktayl-claims (ground-up data) → actuarial engine
(FIN-03/C#) → ktayl-underwriting (pricing)** - better claims data → better models → better pricing.

### Claim Management - the most-integrated node (validates the architecture) + 2 gaps

`ktayl-claims` consumes from ~12 services and provides to 3 - its full dependency graph lands on decisions
already made, which **validates** the integration platform + MDM + async-first. **Consumes:** the policy system→ktayl-core `policy` ·
a partner-master system + MDM + an identifier service(IDs) + an FX service(FX)→**ktayl-mdm** · a risk-object registry(risk objects)→Submission Hub #27 ·
Premium-Paid→Billing BILL-01 · Taskmanagement→the BPM engine · DMS + Textmanagement→**ktayl-dms #24** ·
Tracking→OTel/audit. **Provides:** reserves/payments→**Odoo** · RI data→**ktayl-reinsurance RI-05** ·
reporting→**Data Platform #5**. **Transport:** APIM→**ktayl-integration INT-01** · Service Bus/Event
Hub→**NATS INT-02**. The enterprise wires claims↔everything via **events, not synchronous chains** -
real-world proof of the `architecture-strategy.md` async-first rule.

**Two gaps this surfaces:**
1. **Cumul / accumulation control (an accumulation service) - under-named.** Tracking **total exposure accumulation** to a
  single risk/event/zone (CAT aggregation, aggregate limits), consumed by **both claims and underwriting**.
  Touched by underwriting "cat" (#12) + risk-eng (#21) but not a **named** capability → make it one
  (a shared accumulation service/module).
2. **Messaging transport = a §2k managed-vs-self-host call.** Enterprise uses **managed Azure Service Bus +
  Event Hub**; ktayl defaults **NATS self-hosted** (sovereign/cost-floor). *Verdict: default NATS;
  ASB/Event Hub only if a managed guarantee is worth the per-op billing.*

**Evidence artifact:** a **C4 integration diagram** of the claims node + its ~15 dependencies (diagrams-as-code)
- the `evidence-and-proof.md` system-design interview piece.

### Claim intake (group-accident) - multi-channel FNOL → PreClaim → routed claim

The "Business Process group-accident" flow = the **claim-intake workflow**, a composition of existing
pieces: FNOL arrives **multi-channel** - via the **customer portal (CIAM §2j, Distribution #13)** *or*
**email (mailroom §2c `sinistres@`)** *or* phone - all converging into **one intake workflow → one
PreClaim → routed claim**. Steps: employer-admin verify (BPM human task) → **ktayl-claims** creates the
PreClaim (ID from ktayl-mdm/an identifier service) → **BPM engine (#24)** orchestrates verify→policy-handler (coverage check
vs ktayl-core `policy`)→claims-handler, routed by the **§2c gestionnaire routing**; NATS events (INT-02);
docs via **ktayl-dms #24**.

**Two things to make explicit:**
1. **Multi-channel FNOL = ONE intake workflow.** The portal (CIAM) and the mailroom (§2c) are two
  *channels* into the **same** claim-intake path - not two parallel intake systems. Converge them on one
  PreClaim so they don't diverge.
2. **PreClaim / provisional-claim state** (the "grey claim number") - a lifecycle state in the ktayl-claims
  model: provisional → registered.

**The validation (the AI thesis confirmed):** the enterprise notes the technical PreClaim creation is
automated but the **business workflow stays heavily manual** → its flagged *future automation* = coverage
verification, document generation, handler assignment, workflow transitions. That is **exactly** what
ktayl's **AI-copilot (§2f/§2g, the Claims Copilot) + §2c routing + the BPM engine (#24)** are built to
automate. The enterprise identifies the opportunity; ktayl is architected to deliver it.

### Claim preparation (Claims Copilot) = ktayl-ai-copilot's flagship use case (#19)

The "Claims Copilot" AI claim-preparation engine = **`ktayl-ai-copilot` claims-preparation (#19)** - the flagship
use case of the AI platform (§2g) + copilot (§2f). It sits **between FNOL intake (above) and the claims
handler**: a **9-step prep pipeline** - receive → **extract from docs (OCR/IDP §2f)** → check completeness
→ identify policy (ktayl-core `policy`) → history/duplicates (+ktayl-mdm) → enrich (claims dep graph) →
prepare PreClaim + e-file (ktayl-dms #24) → **grounded AI summary with citations** → **suggest next actions
(human decides)**.

**Its 5 engineering challenges = your already-codified AI guardrails (the acceptance criteria):**
document-understanding → **OCR/IDP**; integration → **ktayl-integration**; AI accuracy → **`agent-
evaluation.md`** (evals/Ragas/LLM-judge, never-LLM-alone); traceability → **citations + Langfuse**; human
oversight → **HITL** (`workload-profiles`: governed, deterministic-rules-then-AI). Passes the #19
differentiation test (agentic + integration + HITL, **not** chat-on-docs). Value prop = *augment the
handler, reduce time-from-claim-to-ready, handler stays responsible* - the copilot thesis, concretely.
**This is the strongest AI flagship candidate** (ties platform + copilot + IDP + mailroom + claims to one
production-proven, high-ROI use case).

### Data Platform - the analytical layer (self-host dbt, not Snowflake)

The enterprise analytics warehouse (Snowflake-style) maps to **Data Platform #5** (`ktayl-data-platform` = dbt + ingest + Metabase)
- the **analytical/reporting** layer (distinct from operational). Flow: **ingest** (the data-provider
seams - claims/policy/… → "reporting data", via CDC/events or batch) → **transform (dbt** - the
`schema-erd.md` dbt carve-out: model contracts + `dbt parse`) → **warehouse** → **consume** (Metabase +
Power BI + Streamlit, §5c) → **feed AI** (historical data for the **actuarial engine FIN-03** + **AI
evals/datasets** §2g, `agent-evaluation`).

**Confirms the 3-layer data distinction:** operational stores (schema-per-module in ktayl-core) ≠ **MDM**
(operational golden-record identity) ≠ **Data Platform** (analytical warehouse). §5c's analytical BI reads
*from* this warehouse (Data Platform #5 + §5c = warehouse + distribution).

**DECISION (§2k) - warehouse engine = self-hosted dbt, not Snowflake.** Snowflake = managed cloud DW with
**per-compute billing** (cost trap + non-sovereign). Default = **self-hosted dbt warehouse**
(Postgres/DuckDB/ClickHouse - sovereign, cost-floor); managed (Snowflake / Azure Synapse / Fabric) **only
on a forcing function** (scale/concurrency the self-host genuinely can't handle). Same per-compute-avoidance
thread as the rest.

### Underwriting copilot = ktayl-ai-copilot #19, the Claims Copilot's twin

The **Underwriting Copilot** (AI cyber-underwriting assistant) = **`ktayl-ai-copilot` underwriting (#19, "souscription v1")**
- the **underwriting-side twin of the Claims Copilot (claims-side)**: *the Underwriting Copilot decides whether/how to insure; the Claims Copilot prepares
the claim.* Both are instances of the **same copilot on the same AI platform (§2g)** - the clearest proof
§2g is a *platform*, not a point tool. Its parts are all already ours: **multi-agent** (Doc-Classification
+ Risk-Assessment + policy-review) on §2g hosted agents · doc-classification = classifier + **OCR/IDP**
(§2c/§2f) · risk-assessment consumes **ktayl-underwriting #12** + **Submission Hub #27** · **RAG-grounded**
in guidelines (Qdrant §2f) · **Workload Identity** (§2j) · golden-path deploy (§2e) · **Langfuse** obs ·
**HITL** (underwriters stay responsible).

**Its 3 limitations validate §2g + name two disciplines:**
1. *"Two AI runtimes, consolidation open"* → **already resolved by §2g**: Foundry **behind the LiteLLM
  gateway** = one abstraction (ktayl is ahead of exactly this open question).
2. *"Checkpointing disabled → can't resume interrupted workflows"* → name **durable agent workflows**:
  long-running multi-agent orchestration needs **durable state** (LangGraph checkpointer→Postgres, or
  **Temporal**) - the **agent-side of the workflow-orchestration decision (#24)** + twelve-factor #9.
3. *"Manifest field requires coordinated producer/consumer changes"* → **versioned contracts**
  (OpenAPI/AsyncAPI + L3 contract tests - the integration platform §2i discipline); the manifest is a contract.

### Complex-injury claims module + the reserving sophistication ladder

Complex **medical-liability / major personal-injury** claims = a **specialized module *inside*
ktayl-claims**, not a separate service - it **complements** the primary claims system,
and per modular-monolith-first it's coupled to the claim (no forcing function to extract). Its three parts:
**extended claim documentation** (a complex-BI claim sub-type with extra attributes) · **PreClaim
management** (reuses the named PreClaim provisional state, above) · **specialized long-tail reserving** (the
net-new piece).

**Reserving sophistication ladder (name it - the claim reserve model must support all three):**
1. **ground-up reserving dual-value** - ground-up vs covered, every claim (§2i reserving).
2. **complex-injury long-tail / heads-of-damage** - complex BI runs for *years* with multiple **heads of damage**
  (future medical · rehabilitation · long-term care · loss of earnings), often **structured/periodic
  payments (annuities) + discounting** → leans on the **C# actuarial engine (FIN-03)**.
3. **Actuarial portfolio reserving** - IBNR / ultimate (FIN-03 + C# engine).

So the ktayl-claims reserve is **not a single number** - it carries dual-value + (for complex BI) a
heads-of-damage long-tail structure.

### Workflow orchestration (BPM) - the Camunda / a policy-management system capability

Policy/contract management itself (a policy-management system's IPM core - lifecycle, search, data model) is the
**ktayl-core `policy` module** (the core system's Contract domain above). The one capability it surfaces that
isn't yet named is **workflow orchestration** - the **Camunda** engine driving long-running
policy-management *processes* (approval chains, multi-step contract modification, cross-department
coordination, human tasks). Insurance has lots of it: policy approval, underwriting referral, claims
lifecycle, **complaints with statutory deadlines (#30)**.

**DECISION - embed first, externalize only on a forcing function (modular-monolith discipline):**

| Process shape | Approach |
|---|---|
| short, synchronous (create/endorse a policy) | **in-process** in ktayl-core (state machine + domain events) - no engine |
| long-running + **human tasks** + needs an **auditable/visible BPMN** model + multi-step/department | a **BPM engine embedded in ktayl-core** - **Camunda 7 Community** or **Flowable** (FOSS, Java/Spring-embeddable; BPMN + human tasks + DMN decision tables) |
| cross-service durable orchestration at scale | externalize - **Temporal** (or Zeebe) as a service - **only on a forcing function** |

**Embed as a library inside ktayl-core (Spring), NOT a separate sync orchestration service** - a standalone
engine making synchronous calls back into the domain rebuilds the distributed monolith (`architecture-
strategy.md`). Embed → externalize (Temporal/Zeebe) only when cross-service orchestration genuinely demands
it (same embed-first pattern as PBAC §2j). **Litmus for needing an engine at all:** long-running (days/
weeks) + human-in-the-loop + visible/auditable process + spans steps/departments - else in-process
(need-first; don't stand up Camunda for a two-step approval - §2b already does payment approval simply).

### Adopted business-apps suite - Odoo (self-hosted), replacing ERPNext

**DECISION (owner): ERPNext is dropped; Odoo is the adopted horizontal business-apps / CRM suite,
self-hosted on the infra** - chosen for its **integration capacity** (XML-RPC/JSON-RPC API, large module
ecosystem, webhooks → a strong integration hub). This is an **adopt** decision (reuse-first), run through
the `software-evaluation` gate and recorded in an ADR. It covers the **horizontal** layer only:

| Layer | Home |
|---|---|
| **CRM, sales pipeline, contacts/opportunities, partner mgmt** | **Odoo** (adopted) |
| **Finance / accounting SoR** - GL · AR · AP · partner ledgers · credit terms · financial reports | **Odoo** (CE + OCA) - covers the **a partner-accounts ledger + SAP-S/4HANA-finance function** (see mapping) |
| Generic back-office (HR, invoicing, project) | **Odoo** modules *(verify CE coverage - see caveats)* |
| **Insurance LOB** (policy, claims, underwriting, billing, **binders/commissions/co-insurance**) | **ktayl-core** modules - Odoo does **not** do these |
| Golden records / entity identity | **ktayl-mdm** - Odoo resolves customer/broker IDs against it (no duplicate records) |
| Enterprise integration backbone (API gateway, events, EDI) | **ktayl-integration** - Odoo's *app-level* connectors ≠ the platform integration layer; don't conflate |

**Odoo is the finance/accounting system of record** - no separate finance app, and **no SAP needed**. It
covers *both* enterprise finance functions: the **partner-financial-account** function (per-partner AR/AP
+ credit terms → Odoo `res.partner` + receivable/payable accounts + payment terms + partner ledger) **and**
the **GL/AP/AR + reporting** function (Odoo `account` + OCA `account-financial-reporting` / `mis-builder`).
The reference systems map 1:1 onto the ktayl stack:

| Enterprise reference | Function | ktayl |
|---|---|---|
| contracts / premiums / claims system | insurance LOB | **ktayl-core** |
| partner-master system | partner golden records | **ktayl-mdm** |
| partner-financial-accounts + GL/AP/AR finance | finance / accounting SoR | **Odoo** (CE + OCA) |

**Flow:** **ktayl-core Billing (BILL-01)** computes the insurance-specific premium→cash, then **posts
journal entries / invoices into Odoo via its API** (the integration strength Odoo was chosen for);
**ktayl-mdm** supplies the partner identity so the Odoo account is never a duplicate. *Boundary:* insurance
logic (binders, commission calc, reserving) stays in **ktayl-core** - Odoo is the **accounting it posts
to**, not the insurance engine. **ADR must verify the OCA module set covers the required reports** (GL,
trial balance, aged partner balance, MIS) on **CE** before relying on it (full Accounting is EE = the per-seat trap).

**Why it's coherent:** Dynamics CRM (the enterprise reference) is **per-seat Microsoft licensing** - the
same trap rejected for Copilot/Power BI/Entra P2. **Odoo Community = FOSS, self-hosted, sovereign,
cost-floor** → fits the thesis; its integration strength is the stated forcing reason.

**Consequences / caveats to verify in the ADR (honest):**
1. **Use Odoo Community (CE), NOT Enterprise.** Odoo **Enterprise is per-seat licensing** - the exact trap.
  Stay on CE to keep the cost-floor/sovereign posture.
2. **Accounting gap on CE.** Recent Odoo moves **full double-entry Accounting/GL to Enterprise**; CE ships
  *Invoicing*, not full accounting. Dropping ERPNext (which had **full FOSS accounting**) means **verify
  Odoo CE + OCA community accounting modules cover the finance/GL need** (FIN-05) - or keep GL elsewhere.
  Don't assume CE = ERPNext's finance depth.
3. **Deployment = adopted-tool, stateful.** Odoo = Postgres + a filestore → deploy like GLPI/itsm (a
  standalone/stateful chart, §2h-style), **not** the stateless wrapper; Entra **SSO via OIDC** (Odoo OAuth
  module), secrets via Key Vault/ESO, data backed up in the daily-rebuild seam.
4. **Boundaries:** Odoo = horizontal CRM/back-office; **ktayl-core = insurance LOB**; **ktayl-integration =
  the integration backbone**. "Odoo integrates well" ≠ "Odoo is the integration platform."
5. **Overlap watch:** Odoo also has Helpdesk/ITSM + HR - but **GLPI (#16) stays the ITSM**; don't let Odoo
  modules silently duplicate an already-adopted tool (reuse-first). Decide per-module which suite owns what.
6. **Rules to update:** `reuse-first.md` + `architecture-strategy.md` name *ERPNext* as the adopted
  GL/finance/HR tool ("don't rebuild ERPNext") - those references are now **stale** and must be updated to Odoo.

**LOB assurance (→ ktayl-core modules):**

| Domain (board) | Epics | First to build (P1) |
|---|---|---|
| **Compliance** #15 | RC-01 GDPR Art.30 + DPA · RC-02 AML/KYC (LCB-FT) screening · RC-03 PIA/AIPD · RC-04 PCA/BCP · RC-05 registre + evidence hub · **RC-06 Regulatory-Compliance AI agent** (doc↔rules cross-check, deterministic+AI+HITL) | **RC-01 GDPR Art.30** (+ RC-02 AML/KYC) |
| **Distribution & CRM** #13 | DST-01 portail courtier/agent · DST-02 CRM pipeline · DST-03 délégation/binders · DST-04 coassurance · DST-05 commissions · **DST-06 Broker policy helpdesk** (scoped ktayl Assist §2f, not a new engine) | **DST-01 portail distribution** |
| **Finance & Billing** #14 | FIN-01 billing prime + encaissement · FIN-02 IFRS 17 · FIN-03 reserving actuariel · FIN-04 bordereaux réassurance · FIN-05 clôture/GL (**Odoo** - verify CE/OCA accounting depth) · **FIN-06 Billing/payment reconciliation AI agent** (match payments↔policies; reuses Retrieva recon engine) | **FIN-01 billing prime** *(premium Billing already = ktayl-core BILL-01)* |
| **Reinsurance** #22 | RI-01 traités · RI-02 facultatif · RI-03 cessions & bordereaux · RI-04 recoveries · **RI-05 cession data pipeline + monitor & reconciliation** (gross→RI via events; validate→transmit→settle; gross↔settlement reconciliation; error-classification as an AI-copilot hook) | **RI-01 gestion des traités** |
| **Risk Engineering** #21 | RE-01 survey/audit de site · RE-02 recommandations prévention · RE-03 scoring qualité-risque → souscription | **RE-01 survey de site** |
| **International Programs** #23 | IP-01 police master+locales · IP-02 coordination réseau (PO/SO) · IP-03 flux premium/sinistres cross-border · IP-04 conformité locale | **IP-01 police master/locale** |

**IS foundations:**

| Product (board) | Status | Epics |
|---|---|---|
| **Integration** #25 | transverse (stays a product) - the **the integration platform-equivalent integration *platform*** (3 pillars, composed; see below) | INT-01 API gateway + APIs courtiers · INT-02 event backbone (NATS) · INT-03 ETL/batch · INT-04 MFT/SFTP + EDI → **INT-01** |
| **MDM** #20 | BMAD Path C (brief sign-off) | Golden records dédupliqués + lookup APIs (clients/courtiers/entités assurées/sites) + référentiels; **thin-slice = résoudre les entités d'une submission → IDs golden** |
| **AI Copilot** #19 | BMAD Path C (brief) | Système IA qui prend/exécute des décisions métier validées+auditées (souscription → sinistres); **test de différenciation : chaque capacité doit être une chose qu'Open WebUI ne peut structurellement pas faire** (sinon → Knowledge Assistant #18, pas de "chat-sur-documents"); socle LiteLLM·Qdrant·Langfuse·Ragas·agents·Presidio·MLflow → **souscription v1** |

> **AI agents on the IS-foundation boards (the §2g register, to build):** **IT Help Desk agent** → ITSM
> **#16** (on GLPI; resolve/route tickets with context) · **Data/Analytics Q&A (text-to-SQL)** → Data
> Platform **#5** (NL over the warehouse, **read-only + HITL**) · **Meeting/Call Summarizer** → cross-cutting
> (low prio, M365-native option). Each is AI-Act-tiered + eval'd before build (§2g); a RAG-chat use case is a
> scoped **ktayl Assist §2f**, not a new agent.

### P1 quick-read - the "first to build" of each domain

The keystone (P1) epic per domain, at a glance:
**RC-01** GDPR Art.30 · **RC-02** AML/KYC · **DST-01** distribution portal · **FIN-01** premium billing ·
**RI-01** treaties · **RE-01** site survey · **IP-01** master/local policy · **INT-01** API gateway ·
**MDM** thin-slice resolver (resolve a submission's entities → golden IDs) · **AI-copilot** underwriting v1.

> **Next step (your call):** either **write the extraction ADR** first (which domains become services, why
> - the 6-reason test - and the 4 integration contracts), **or** build **ktayl-integration (Go) - INT-01**
> as the first extracted service (it's already legitimately independent). Most other P1s are **ktayl-core
> modules**, not new repos (modular-monolith-first).

### ktayl-integration = the integration platform, composed not bought

`ktayl-integration` (#25) is not just runtime plumbing - it's the **integration *platform***: a shared,
standardized, reusable integration capability so teams don't each rebuild API auth,
comms, error-handling, monitoring and docs. **3 pillars, each already homed - composed, not a new product:**

| Integration-platform pillar | ktayl home |
|---|---|
| **Infrastructure** - API gateway · event backbone · ETL/MFT · observability · **API catalogue** | `ktayl-integration` INT-01..04 + Grafana obs + **Backstage** (`kind:API` catalogue) |
| **Tooling** - self-service · API clients · **interface description languages** | **Backstage** scaffolder (§2e) + the committed **OpenAPI/AsyncAPI** contracts (SA #8) |
| **Guidelines** - standards · style guides · **linters** | the **CI/CD Workflow Library** (§2e) + `clean-code`/`testing`/`code-review` + OpenAPI linting |

**Compose-not-buy (the recorded API-management decision):** APIM = **Entra + Backstage + Cilium**; an
external **Kong OSS** gateway is added **only at the INT-01 trigger** (a real external API surface) -
east-west internal is already solved (Cilium + Entra). Don't buy an APIM product.

**Boundary (platform vs domain-specific integration):** `ktayl-integration` provides the **reusable** integration platform;
**business-specific** integration logic (e.g. prepare/validate/transmit reinsurance data) lives in the
**domain** (`ktayl-reinsurance` RI-05), **not** in the platform. Reusable → platform; domain-specific → the domain.

### Polyglot extraction decisions (each needs an ADR citing the test it passes)

**✅ Already legitimately independent (real reason, by design):**

| Service | Lang | The real reason |
|---|---|---|
| **ktayl-integration** | 🟦 Go | Tests **3** (external boundary) + **2** (bursty EDI/batch) + **5** (isolation) - a transverse edge layer, never a LOB → never a module. Idiomatic Go fit. |
| **ktayl-mdm** | 🟦 Go | Tests **6** (owns entity-identity data) + **2** (read-heavy, low-latency, cached resolution APIs). Every domain consults it → shared by nature. |
| **ktayl-ai-copilot** | 🟨 Python | Test **1** (AI runtime) + **4** (experimental cadence) + **5**. Can't be hosted well in the Java monolith. |

**✅ Extractable to C# with a real reason (if carved correctly):**

| To extract | Lang | The real reason |
|---|---|---|
| **Actuarial / IFRS-17 engine** (carve-out of finance) | 🟥 C# | Test **2** (heavy batch calc) + **4** (quarterly-close cadence) + specialist domain. Transactional billing **stays** ktayl-core (BILL-01); only the calc/reporting engine leaves. |
| **ktayl-reinsurance** | 🟥 C# | Test **3** (external reinsurer counterparties) + **4** (own settlement/bordereaux cycle). In real insurance it's almost always a separate system. |

C# is justified here by **decimal + financial-contract modelling + regulatory reporting** - and by a real
cut, not preference.

**❌ Stay ktayl-core modules (no forcing function):** ktayl-distribution · ktayl-compliance ·
ktayl-international-programs · ktayl-risk-engineering - tightly coupled to the policy/claims domain model,
no need to scale/fail/release alone. Extracting them would be dishonest architecture. Want one as a C#
showcase? Own it as a portfolio trade-off in the ADR - but the correct default = module.

### Keeping independence clean (don't recreate a distributed monolith)

For every service you extract, **4 non-negotiable contracts:**
1. **Database per service** - zero shared schema, zero cross-service FK. ktayl-core and a C# service never share a table.
2. **Async-first via NATS** (`ktayl-integration` = the event backbone) - domains publish business events; others react. Sync calls only for a strict immediate-query need.
3. **Versioned API contract** (OpenAPI/AsyncAPI committed) at every boundary - tested by **L3 contract tests** (`testing.md`).
4. **MDM as identity resolver** - no service redefines "who is this client/broker"; all resolve golden IDs against `ktayl-mdm`. This is what makes the cut viable.

> **In one line:** extract the 3 that already deserve it (**integration→Go, mdm→Go, ai-copilot→Python**),
> 1–2 defensible **C# carve-outs** (actuarial/IFRS-17, and/or reinsurance), keep the rest as **ktayl-core
> modules** - and formalise every extraction with an ADR citing the test passed (or, for portfolio, the
> accepted trade-off). Result: a **Java + Go + C# + Python** landscape where every service has a reason an
> architect would sign.

## 2j. Identity - IdP (Entra ID) vs IGA (ktayl-iam), two layers that stack

Identity is **two different layers**; the platform needs both, and they don't compete.

| | **Microsoft Entra ID** | **ktayl-iam (MidPoint - board #17)** |
|---|---|---|
| Category | **IdP** - Identity Provider | **IGA** - Identity Governance & Administration |
| Answers | *"Who are you? Can you log in?"* (authN) | *"**Should** you have this access? Who approved it? Still needed? Provision/revoke it **everywhere**."* |
| Scope | the **directory + SSO/MFA** - the front door | **entitlements across the whole app estate**, above the IdP |
| Owns | users, groups, authentication, OIDC/SAML federation, Workload Identity | role model · JML lifecycle · access certification · SoD · provisioning connectors · audit evidence |

### The IdP: Entra-ID-only (cloud-first, NOT hybrid)

The ktayl enterprise profile is **architecture "B - Entra ID only"**: **no on-prem Active Directory
(AD DS)**, no domain controllers, no GPO, no Kerberos/LDAP domain-join. This is coherent with the
**BYOD / no-managed-endpoints** scope decision (`project-governance.md`) - nothing to domain-join, apps
are browser-first behind **Entra SSO + MFA**, identity *is* the perimeter.

- **Substrate note:** Entra ID is the IdP on the **Azure lab**; the always-on **Contabo** showcase uses
 **Authentik** (same env-agnostic image, OIDC issuer per-env). Both are pure OIDC - no AD DS either way.
- **Same-tenant check (do this):** the M365 Business Basic trial tenant
 (`andreyvankanmegne.onmicrosoft.com`) and the Azure subscription's Entra should be the **same tenant**
 so the EnterpriseMail AI app registration, golden-path RBAC and branch tenants share one identity plane.
 Verify `az account show` vs the M365 admin center; if separate → a consolidation **ADR**.
- **LDAP/Kerberos escape hatch (need-first):** if a future legacy/COTS VM app (§2h) genuinely needs LDAP /
 Kerberos / Windows domain-join, the answer is **Entra Domain Services** (a managed domain fronting
 Entra) - **not** standing up AD DS. ADR-gated, only when a real app forces it.

### The IGA: why Entra alone isn't enough for a regulated insurer

Entra governs access to *Entra-connected* apps and *login*. It does **not**, on its own:
1. govern the **internal roles** of every non-Entra system (ktayl-core modules, GLPI, ERPNext, Grafana,
  ArgoCD, databases) - IGA sits **above** them as the single entitlement source of truth and
  **provisions/deprovisions** into each (SCIM/connectors);
2. run **JML** (joiner-mover-leaver) across the *whole* estate from one role model;
3. run **access-certification** recertification campaigns (a DORA / Solvency II / audit requirement);
4. enforce **Separation of Duties** (block "can create *and* approve a payment");
5. produce the **"who approved, last reviewed when"** audit trail.

Per `project-governance.md`, under BYOD **IAM/IGA (#17) is *the* primary control** - so this layer is a
hard requirement for the regulated profile, not optional polish.

### The decision: MidPoint (self-host) vs Entra ID Governance (P2) - same per-seat logic as the rest

Entra **does** have a governance tier - **Entra ID Governance (P2)** (entitlement management, access
reviews, PIM) - but it's **expensive per-user licensing** and **Entra-centric** (weak at governing
non-Entra app internals + on-cluster workloads). **MidPoint (ktayl-iam)** is **FOSS, self-hosted, governs
any system via connectors** → the **sovereign, cost-floor** choice. This is the **same decision** already
made for Copilot (§2f), Power BI (§5c) and the AI platform (§5b): **avoid per-seat economics by
self-hosting the capability.**

> **Honesty / need-first caveat:** a full MidPoint deploy is heavy for a solo portfolio. Legitimate to
> **start with Entra groups + a documented role catalog** (the role model as data) and bring MidPoint when
> the entitlement count + audit need are real. Record the staging in the **ktayl-iam ADR** (adopt-vs-build +
> need-first, `reuse-first.md` / `software-evaluation.md`).

> **In one line:** **Entra = border control** (identity + entry); **ktayl-iam = the clearance office**
> (what you may do in each building, who signed off, reviewed quarterly, revoked when you leave, provable
> to an auditor). Entra is necessary but not sufficient; IGA stacks on top.

### PBAC - fine-grained runtime authorization (the third authz layer)

Identity is really **four** layers, not two. Entra answers authN; ktayl-iam (IGA) answers *should you have
this entitlement*; **PBAC answers *may you do THIS action on THIS resource under THESE conditions, right
now*** - then the app enforces the decision.

| Layer | Question | Home |
|---|---|---|
| **AuthN** | who are you? | **Entra ID** |
| **IGA / access requests** (incl. **PIM**) | *should* you hold this entitlement? (admin-time, coarse, governed) - **PIM** = *temporarily become* a privileged role (JIT, time-bound, approved) | **ktayl-iam** |
| **PBAC / PDP** | may you do **this action on this resource under these conditions** *now*? (runtime, fine-grained) | **this layer** |
| **Enforcement** | allow / block | the **app** (ktayl-core module, …) |

**Not the same as PIM.** PIM (a ktayl-iam/IGA slice) governs **privileged** roles by making standing power
**just-in-time** - "can you *become* DB-Admin for 2h, approved?". PBAC governs **everyday business** actions
for **ordinary** users - "can this handler approve *this* €50k payment against *their* €25k limit for *this*
entity?". Different axes (privileged-elevation vs business-action; activation-time vs every-request) → they
**complement**: PIM controls who holds the approver role, PBAC checks each approval against the limit/entity.

**The requirement already exists, implicitly:** `application-security.md` mandates per-resource authz +
ownership + SoD + **approval-limit** checks, and §2b has the claim-payment Approval threshold. PBAC is just
**where that decision is made as policy-as-data** instead of hard-coded through the app.

**DECISION - scale to the architecture (need-first / YAGNI):**
- **`ktayl-core` (monolith) → an *in-process* policy layer, NOT a network PDP.** A per-action synchronous
 call to an external PBAC service across the monolith is a chatty anti-pattern (`architecture-strategy.md`).
 Use **Spring Security + policies-as-data** or an **embedded** engine (OPA/Rego, Cedar, or Casbin) - the
 decision point lives in-process.
- **Externalize to a shared PDP only on a forcing function** - when **≥2 services** (ktayl-core +
 ktayl-reinsurance C# + underwriting Python) must share the *same* policies → stand up a shared **OPA /
 OpenFGA** PDP (FOSS, self-hosted, sovereign). One-or-two services ≠ a platform.
- **Litmus** (the doc's own): two fixed roles → RBAC suffices; multi-condition (limits, entity boundaries,
 ownership) → policy-as-data. Insurance is clearly the latter → **embed now, externalize on the forcing function.**

### Customer identity (CIAM) ≠ workforce identity - two planes, never mixed

The internal identity above (Entra + ktayl-iam + PBAC) is **workforce** identity - employees. A
**customer-facing portal** (corporate insureds + their employees - the "customer portal" surface) needs
**CIAM (Customer Identity & Access Management)**, an **architecturally separate plane**. External customers
**never** go in the workforce Entra tenant.

| Plane | Who | Engine |
|---|---|---|
| **Workforce IAM** (above) | employees / gestionnaires | Entra ID + ktayl-iam (IGA) + PBAC |
| **CIAM** (this) | external corporate customers + their employees | **self-hosted Keycloak / Authentik** (default) **or** Entra External ID (managed) |

**The customer portal** = the external twin of the intranet (§2d): a customer-facing frontend
(Distribution #13 surface) composing CIAM login + app-navigation + self-service + business-process entry
(FNOL/accident reporting → ktayl-claims §2c, submissions → #27, policy self-service → ktayl-core). The
portal is the *door*; the insurance processes live in the domains. Customer identity resolves to a
**ktayl-mdm** golden record (no duplicate customers).

**DECISION - self-host-and-extend, NEVER build the auth engine from scratch.** Building a CIAM *engine*
from scratch (password crypto, OIDC/SAML, MFA, recovery flows, sessions, tokens) is the one near-absolute
"don't roll your own auth" - enormous unforgiving security surface, a home-rolled bug = a **reportable
GDPR/DORA PII incident**, zero business value, and a **negative** portfolio signal. `application-security.md`
forbids it. The distinction that gives full control + deep learning + sovereignty **safely**:

| | |
|---|---|
| ❌ **The engine** (crypto · OIDC/SAML · MFA · sessions · tokens) | **adopt** - use an open-source engine, don't reinvent |
| ✅ **On top of it** (custom registration/self-service flows · branded portal UX · provisioning + lifecycle · custom authenticators/SPIs · ktayl-core + MDM integration) | **build** - the differentiated layer, where the real learning is |

**So: self-host Keycloak (or Authentik) as the CIAM engine and build the differentiated layer on top** -
sovereign, €0 per-MAU, deep OIDC/OAuth/SAML/MFA/federation learning, full control - *without* owning
crypto/protocol correctness. **Entra External ID** (managed CIAM, free MAU tier) is the alternative if
operating the engine isn't worth it (the managed-vs-self-host call, §2k). *"Own the differentiated layer,
adopt the commodity"* = the senior pattern; *"I built my own CIAM engine"* = the junior red flag.

### Deliberate scope-out - AD-account helpdesk tooling (an AD-account helpdesk tool / ActiveRoles class)

**An AD-account helpdesk-delegation tool (the an AD-account helpdesk tool / Quest-ActiveRoles class - search user · reset
password · unlock account) is OUT of scope** - a documented, justified exclusion, not a gap (same style
as the BYOD/MDM endpoint scope-out in `project-governance.md`).

**Why it's coherent:** that tool class exists to administer **on-prem Active Directory** accounts - and
ktayl has **no AD DS** (Entra-ID-only, above). Its three functions are already **native in Entra**:
account self-service = **Entra SSPR** (the user resets/unlocks their own → no ticket), assisted ops = the
built-in **Helpdesk / Password Administrator** roles, and lifecycle/entitlement governance =
**ktayl-iam (IGA)**. BYOD + SSO + MFA also means the lockout/reset ticket volume the tool is built for
barely occurs. Adopting it would be standing up a bolt-on for a problem the architecture removed
(reuse-first / need-first both fail).

**Revisit trigger:** even if a legacy VM app later forces **Entra Domain Services** (the LDAP escape hatch
above), Entra still manages those accounts - an an AD-account helpdesk tool-class tool only becomes relevant if ktayl ever ran a
real **on-prem AD DS** fleet, which the BYOD/cloud-first design deliberately avoids.

## 2k. Cloud-managed vs self-host on AKS - the decision discipline (cost-controlled)

**The governing principle for every §2 choice.** The aim is to become a **cloud expert** - so we *do* use
Azure services, deliberately and broadly. But **always in cost-controlled mode (within budget)**, and the
real expertise is **knowing *when* a managed cloud service is right vs when to just self-host it on AKS.** A
cloud expert is not someone who turns on every managed service - it's someone who can **justify each
choice** (cost · sovereignty · operational burden · the learning) and **knows when to say no**. Knowing
when *not* to use a cloud service is the signal.

### The decision rule (apply to every service - record the verdict in the ADR)

**Prefer a managed Azure service when:**
- it's **free or cheap within budget** (Key Vault, ACR, Azure DNS, Entra, Managed Identity - foundational, ~€0);
- it's **undifferentiated heavy lifting** not worth operating (identity, DNS, registry, KMS/secret backing, managed certs);
- it removes a **security/compliance burden you can't match** (KMS, HSM-backed keys);
- the **lesson is the integration**, not the self-host; or it's needed **intermittently + billed cheaply per-use**.

**Self-host on AKS when:**
- the managed option has a **high FIXED cost** (Container Insights / Log Analytics, AI Search Standard, PTU) - the cost-floor killer;
- **sovereignty / data-residency** matters (the platform thesis - self-host obs + ingress by default);
- **the lesson IS the self-host** (deliberate SRE/platform learning - you self-host Prometheus/Grafana/Loki/Tempo to *learn* observability);
- it's **always-on** and per-use managed billing would exceed the cluster's marginal cost (you already run AKS → one more workload ≈ €0);
- you need **control / portability / no lock-in** (the `cloud-adoption.md` exit test: *can we leave in one command?*).

> **Litmus (one line):** if I'm about to turn on an Azure service, I can say *what it costs, why managed
> beats self-host here (or vice-versa), and how we'd exit* - or I haven't decided, I've just clicked.

### Cost-controlled mode (how we use Azure safely - non-negotiable)
- **Everything via Terraform; portal read-only** (`cloud-ops.md` golden rule 2) - so `destroy` reclaims it; no click-ops leaks.
- **Destroy, don't stop** - ephemeral by default (`down.sh` + `nightly-destroy` + `check-orphans`); €0 when idle.
- **Budgets alert, they don't stop** (infra ≤30 € / tokens ≤20 €, ADR-0004) → the real controls are **teardown + hard caps at the gateway** (LiteLLM `max_budget`, §5b) + **pay-go not PTU** + **OFF switches off** (Container Insights/Defender/Log Analytics).
- **Need-first gate** (`cloud-adoption.md`): name the gap before adopting; **no `terraform apply`/spend without the owner**.

### Worked examples from this stack (the discipline, applied)

| Capability | Verdict | Why |
|---|---|---|
| Identity · DNS · registry · secrets backing | **managed** (Entra · Azure DNS · ACR · Key Vault) | foundational, ~€0, undifferentiated |
| Observability (metrics/logs/traces) | **self-host** (Prometheus/Grafana/Loki/Tempo) | Container Insights/Log Analytics = high fixed cost **+** the lesson *is* the self-host |
| Ingress | **self-host** (Traefik Gateway API) | control/portability; sovereignty thesis |
| Vectors (RAG) | **self-host** (Qdrant) | Azure AI Search Standard = ~€75+/mo fixed |
| AI models/agents | **managed** (Azure AI Foundry) **behind a self-hosted cap** (LiteLLM gateway, §2g/§5b) | managed capability, but pay-go + hard budget cap, no PTU |
| Postgres | **either** - CNPG-on-AKS (default, cheap) **or** Azure Flexible Server (when managed HA/backup is worth it) | `datastore-selection` need-first call, per workload |

### Why this is the career signal (`evidence-and-proof.md`)
Each of these is a **case study with options + trade-offs + the number** - "I used managed X because it's
€0 and undifferentiated; I self-hosted Y because the managed one was a €75/mo fixed floor and I wanted the
SRE lesson; here's the cost evidence." That decision record - *when to use the cloud and when not to* - is
exactly what separates a cloud **expert** from someone who can only wire managed services together.

## 2l. Integration-first & automation-first - a cohesive IS, not a fragmented sprawl

**The governing principle for building the whole IS.** In most enterprises systems are **fragmented** -
islands that don't talk - so **ops/production teams carry the burden**: swivel-chair between consoles,
re-key data between systems, reconcile duplicates, chase broken cross-system processes by hand. *Every*
enterprise reference examined here named fragmentation as **the** problem (core systems + policy systems → "manual
coordination", data platforms → "fragmented data", reinsurance integration → "manual extract/transform/transfer", integration
layers → "fragmented integrations"). So a hard build rule: **every new system is built to integrate and automate from day one -
never a standalone island.** An IS is judged by how well its parts **connect + automate**, not by how many
systems it has. **Cohesion over collection.**

**The anti-fragmentation mechanisms (already in the roadmap - now named as one cohesion strategy):**

| Fragmentation symptom | The mechanism that closes it |
|---|---|
| point-to-point integration spaghetti | **the integration platform / ktayl-integration** (§2i) - one gateway + **event backbone (NATS)**; systems **react to events**, not sync chains |
| duplicate data / reconciliation toil | **ktayl-mdm** golden records - one source of truth per entity |
| per-system logins | **Entra SSO + PBAC** (§2j) - one identity/authz plane |
| too many services to operate | **modular-monolith-first** (§2i) - fewer moving parts |
| per-system bespoke build/deploy/ops | the **golden path + Workflow Library** (§2e) - uniform delivery |
| many consoles to watch | **one observability pane** (Grafana/Langfuse, §2e/§2g) |
| manual cross-system handoffs | **automation** - BPM (#24) + the **AI agents** (§2g) + mailroom routing (§2c) + reconciliation (FIN-06) close the handoffs end-to-end |

**The ops payoff (why this matters for production/ops):** fewer consoles, no swivel-chair, no manual
reconciliation, no re-keying, automated cross-system flows (FNOL → claim → reserve → finance → reinsurance
flow *automatically* via events). That is **light ops** - the opposite of the fragmented enterprise's heavy
operational load. It's the SRE/platform value: reduce toil by design.

**The business outcome = operational leverage ("do more with the same headcount").** Closing fragmentation
+ automating handoffs means the **same team absorbs more volume** and the org **scales output with business
growth without hiring proportionally** - a productivity multiplier, not just a tidy architecture. Honest
framing (the AI is **HITL** - §2g): it **augments**, it doesn't replace - staff time shifts **from toil**
(data entry, reconciliation, swivel-chair) **to judgment** (the decisions AI can't own). This is the
**ROI / business-case** articulation of the platform - and the strongest way to pitch it: *"I didn't just
build integrations; I let the organisation handle more with the same people."* Make it **measurable**:
**per-FTE throughput** (claims/policies/tickets per employee) · **straight-through-processing rate** ·
**cost-per-transaction** · **average handle time** - all trending *down/up the right way while volume
grows and headcount holds* (the §2b/§5c operational KPIs, read as a *leverage* trend). This is the
`evidence-and-proof.md` **Business/ROI** competency - the number an executive and an interviewer both want.

**Per-system design litmus (an SA/SDD gate - `project-governance.md`):** when building *any* system, answer
two questions **at design time**, not after: **(1) How does it integrate?** - its **API contract**
(OpenAPI/AsyncAPI) + the **events it publishes/consumes** + how it **resolves identity via MDM**.
**(2) What manual handoff does it automate away?** A system that can't answer both is an **island →
re-scope it.** (These become part of the SA integration/data-flow artefact #6.)

### The cohesion diagram - the whole IS as one integrated graph

The anti-fragmentation principle, visualized: **every channel and system connects *through* the
integration + identity spine** (the integration gateway + events + MDM + Entra), and **AI + BPM automate the handoffs** - so the
IS is one cohesive graph, not islands. *(Logical/conceptual view - not a liveness claim. Solid = request;
dashed = business event, async via NATS.)*

```mermaid
flowchart TB
 classDef spine fill:#e8f0fe,stroke:#1a73e8,stroke-width:2px;
 classDef ai fill:#fff3e0,stroke:#ef6c00;

 subgraph CH[Channels - one front door each]
  direction LR
  MR[Mailroom §2c<br/>FNOL / correspondence]
  CP[Customer portal<br/>CIAM §2j]
  BP[Broker portal #13]
  IN[Intranet §2d]
 end

 subgraph SPINE[Integration + identity spine - the anti-fragmentation core]
  direction LR
  IGW[ktayl-integration<br/>API gateway + NATS events]
  MDM[(ktayl-mdm<br/>golden records)]
  ID[Entra SSO · IGA · PBAC]
  BPM[BPM / workflow #24]
 end

 subgraph CORE[ktayl-core - insurance LOB backbone]
  direction LR
  POL[Policy]
  BILL[Billing]
  UW[Underwriting]
  CL[Claims · complex-injury · reserving]
  RI[Reinsurance #22]
 end

 subgraph SYS[Adopted / shared systems]
  direction LR
  ODOO[Odoo<br/>finance SoR · GL/AR/AP]
  DMS[ktayl-dms #24]
  GLPI[GLPI ITSM #16]
  DP[Data Platform #5<br/>dbt warehouse]
 end

 subgraph AIP[AI platform §2g - augments, HITL]
  direction LR
  CCP[Claims Copilot]
  UWC[Underwriting Copilot]
  AG[Agents: compliance · recon · helpdesk]
 end

 OBS[One observability pane<br/>Grafana + Langfuse]

 CH -->|request| IGW
 IGW -.routes / events.-> CORE
 CORE -.business events.-> IGW
 IGW -.events.-> SYS
 CL -.reserves · payments.-> ODOO
 RI -.cessions.-> ODOO
 CORE -.reporting.-> DP
 CCP -.prepares.-> CL
 UWC -.prepares.-> UW
 AG -->|acts via| IGW
 MDM -.resolves.-> CORE
 MDM -.resolves.-> SYS
 ID -.gates.-> CH
 ID -.gates.-> CORE
 BPM -.orchestrates.-> CORE
 OBS -.-> CORE
 OBS -.-> AIP

 class IGW,MDM,ID,BPM spine
 class CCP,UWC,AG ai
```

**Committed evidence poster (C4 container / technology-topology view)** - diagrams-as-code (mingrammer
`diagrams` + Graphviz), source at `docs/diagrams/ktayl_is_container.py`, regenerable. Solid blue =
principal flow · dashed orange = async business event (NATS) · dashed grey = backing dependency.

[![ktayl IS cohesion - C4 container view](/img/architecture/ktayl_is_container.svg)](/img/architecture/ktayl_is_container.svg)

**↗ Open full-size:** [SVG (vector, zoomable)](/img/architecture/ktayl_is_container.svg) · [PNG](/img/architecture/ktayl_is_container.png) - *(the poster is detailed; click to open it standalone and zoom).*

> The **Mermaid** above is the in-page capability map; **this poster** is the committed
> `evidence-and-proof.md` system-design artifact (rebuild: `cd docs/diagrams && python ktayl_is_container.py
> && python embed_svg.py ../../website/static/img/architecture/ktayl_is_container.svg`).

## 3. Acceptance targets (project gates, not guarantees)

| Metric | Target |
|---|---|
| End-to-end test scenarios | 100% pass |
| Duplicate tickets under retry | **0** |
| AI classification + **routing** accuracy (labeled ≥100 synthetic insurance set) | **≥85%** |
| Entity extraction (policy#/claim#/broker code) on labeled set | **≥80%** correct |
| Auto-acknowledgement sent on every ingested mail | **100%** |
| **SLA breach** → automatic escalation fires | every overdue ticket |
| Approval workflow blocks payment above threshold without sign-off | enforced |
| Unauthorized mailbox-access tests | **0** succeed |
| Critical/uncertain cases flagged for review | all |
| Core Python test coverage | **≥70%** |
| **ktayl Assist - security-trimming leak test** | **0** cross-permission retrievals (user A never gets user-B-only docs) |
| **ktayl Assist - grounded answers carry citations** | **100%** of answers cite their source docs |
| Documentation | every major module |
| Demo | full operational workflow (mail → routed ticket → assign → approve → resolve → dashboard) |

---

## 4. Enterprise-grade practices (what makes it "not a tutorial")

| Area | Practice |
|---|---|
| Identity | Entra ID auth, one app registration per purpose |
| Authorization | **least-privilege** mailbox scope (application access policy → the 2 mailboxes) |
| Secrets | **nothing** in Git - `.env` local / Key Vault on AKS; `pre-commit.md` secret scan |
| Data protection | metadata only; minimize PII at rest |
| Auditability | ticket change history + processing log |
| Reliability | retries, dedup, idempotency, recovery |
| Testing | unit + integration (`testing.md` L0–L4 where it applies) |
| AI safety | untrusted-input handling; calibrated confidence |
| Monitoring | structured logs, actionable errors |
| Governance | documented permissions + data-retention note |

---

## 5. Licensing & cost guardrails (trial reality)

| Tech | Trial approach | Cost flag |
|---|---|---|
| Exchange Online / SharePoint / Graph | included | free in trial |
| Power Automate / Power Apps | **standard connectors only** | premium connectors / Dataverse = **extra license** |
| Power BI Desktop | local reporting | publish/share = **Pro** |
| Copilot Studio | basic only | advanced = **billing** |
| Python / Ollama | local | free |
| AKS (Path B) | **ephemeral only** | obey `down.sh` + `nightly-destroy` (ADR-0004) |

- A standalone Python app calling Graph does **not** need Power Automate Premium. Calling your Python
 API **through** a premium Power Automate connector **does**.
- **Decide before 2027-01-24:** renew (paid) or export everything (solutions, Power BI `.pbix`, docs)
 and keep only the trial-independent Python/AI/AKS portfolio. Record the decision in an ADR.

### 5b. Licensing lifecycle - 25-user trial → 1-user production (design for the cliff)

**The constraint you flagged:** the trial gives **25 user licenses**, but after it you intend to keep
**one** paid user + still use the **shared mailbox**. The architecture must be built so the downgrade
costs you *nothing functional*. It can - if you decouple three things that beginners conflate:

| Concern | Trial (25 users) | Production (1 user) | Why it survives |
|---|---|---|---|
| **Shared mailbox** | free | **still free** | shared mailboxes never consume a license |
| **Mailbox ingestion (read)** | delegated via user is fine | **app-only Graph** (app registration + client credentials) | app-only auth needs **0 user licenses** - it is not a person |
| **Routing / assignment** | real gestionnaire users get queues | gestionnaires become **reference data** (`RoutingRules` + an assignee list); the 1 human triages | assignment is a **SharePoint data field**, not an Exchange delegation |
| **Power Apps / Automate** | up to 25 users can use it | the **1 licensed user** operates the app; that user **owns** the flows | standard connectors are per-user; one owner is enough to run the ops app |
| **Replies "as" the mailbox** | any delegated user | the 1 user has **Send As** on the shared mailbox | Send As is a permission, not a license |

**The one decision that makes it work: ingest with _app-only_ Graph, not a user session.** Application
permissions (`Mail.Read` as the app) let the Python service read the shared mailbox with **no user
license at all** - so ingestion is completely independent of how many humans you license. Because
app-only is tenant-wide by default, you **MUST** scope it least-privilege with an **Application Access
Policy** bound only to the sinistres/claims shared mailbox(es):

```powershell
New-ApplicationAccessPolicy -AppId <app-id> -PolicyScopeGroupId sinistres@yourtenant.com `
 -AccessRight RestrictAccess -Description "EnterpriseMail AI → sinistres mailbox only"
```

**So the production shape (post-trial, €-minimal):** shared mailboxes (free) → **app-only Graph**
ingestion (0 licenses) → Python routing → SharePoint tickets → **one** licensed user triages in Power
Apps + owns the flows + replies Send-As. The gestionnaire *routing* is fully preserved as data; only the
number of *humans* shrinks. The valuable IP (the routing engine) never depended on the 25 users.

> This is itself an **enterprise skill to showcase**: "I designed the identity/licensing model so the
> solution scales from a 25-seat pilot to a 1-seat cost floor without a rebuild." Capture it as an ADR
> (*app-only ingestion + routing-as-data = license-independent*).

### 5c. Reporting & BI distribution strategy (avoid per-seat BI economics)

There are **two different reporting needs**, and only one is Power BI's job. Conflating them is what
makes teams overpay for BI seats. Split them by audience + intent:

| Need | Audience | Right tool | Cost in the 1-user model |
|---|---|---|---|
| **Operational** - queues, My Tickets, backlog, SLA status, **assign/approve/write-back** | every gestionnaire, live + action | **Power Apps over SharePoint** (already the plan) | **€0 extra** - per-user Business Basic connector; **no BI seat** |
| **Analytical** - trends, avg handle time, LOB mix, classification accuracy, mgmt KPIs | analyst + manager | **Power BI Desktop** (author) | **€0** (Desktop is free) |
| **Custom / ML / public demo** - cross-system, Python, portfolio link | broad / recruiters | **Streamlit or FastAPI** reading the data store direct, app-layer RBAC | **€0 BI seats** - runs on the AKS lab / Contabo |

**The embed trap - do NOT do this.** Wrapping a Power BI **Pro** workspace report inside Power Apps
gives **zero** license savings: internal "user owns data" embedding still requires a per-viewer
**Pro/PPU** for every viewer **unless** the content sits on **Fabric F64+** capacity (a large fixed
cost). In a 1-user tenant it's pure integration work for no benefit. Operational data is served
**natively in Power Apps**; it is never embedded-BI.

**Pricing reality (verify in-portal - it changes):** Power BI **Pro ≈ $14/user/mo**, **PPU ≈
$24/user/mo**, **Fabric F64+** is the threshold that lets Free-licensed internal users *view* without
per-seat Pro. **Microsoft/Office 365 E5** already bundle Pro - but E5 (~$57/user/mo) is irrelevant to a
cost-floor tenant; know it exists, don't buy it for this.

**The rule for this project (priority order):**
1. **Operational numbers live in Power Apps, not Power BI** - queue counts, aged backlog, SLA breaches,
  per-gestionnaire load are live reads over SharePoint under the license you already have; write-back
  (assign/approve/status) lives here too. *No Power BI seat for what employees use daily.*
2. **Power BI = analyst/management layer only** - author in **Desktop** (free); distribute the cheap
  way: **scheduled PDF/snapshot export to SharePoint**. Add **one** Pro seat (~$14/mo) later *only* if a
  live link is genuinely required.
3. **Streamlit/FastAPI = the portfolio-strongest option** - you already run Python + Postgres + AKS in
  this lab. A Streamlit operational dashboard reading the ticket store directly, with RBAC at the app
  layer, serves all-staff BI at **zero per-seat cost**, shows data-engineering skill, and gives
  recruiters a **live URL** (stronger than a report they can't open without a license). Deploy on the
  ephemeral AKS lab (`workloads/`) or the Contabo showcase.

**Data-store upgrade (→ ADR).** SharePoint-as-ticket-store is fine for the trial/demo, but both Power BI
and Streamlit are far nicer over a **real database**. Since the lab already runs **Postgres**, the
production-grade shape writes tickets to **Postgres** (not just SharePoint) and points *both* the analyst
Power BI and the all-staff Streamlit at it. Capture as an ADR
(*ticket store: SharePoint for trial → Postgres for production BI*).

**Bottom line:** 1–2 analyst Power BI seats (or Desktop-only) · daily operational data from **Power
Apps** (free under this plan) · broad/ML/portfolio dashboards from **Streamlit** - **never** from an
embedded Pro report.

**Mac constraint (the builder runs a MacBook Air / Apple Silicon):** **Power BI Desktop is Windows-only** -
no native macOS build. So **default daily BI = the cross-platform Metabase + Streamlit** (both run natively
on the Mac, free, no VM). Use **Power BI Desktop only when the skill/role specifically needs it**, via a
**Windows 11 ARM VM** (VMware Fusion free / UTM free / Parallels paid, Desktop runs under x64 emulation) or
an **ephemeral Azure Windows VM over RDP** (on-brand with the §2h VM platform; deallocate when idle).
Power BI **Service** (browser) covers viewing + light edits. *(Boot Camp is not an option on Apple Silicon.)*
This reinforces §5c: Power BI being Windows-bound is one more reason the cross-platform Metabase/Streamlit
layer is the sensible default, Power BI the analyst-tool-when-needed.

---

## 6. Certifications this project earns toward

Priority for month 1: **PL-900** (Power Platform Fundamentals), Graph development, Entra security.
Then **MS-900**, **SC-900**, and later **PL-400** (Power Platform Developer). Building the project
≠ passing the exam - book only after checking current availability.

---

## 7. Day-1 checklist (do today)

- [ ] Confirm Business Basic trial active; **record expiry 2027-01-24**; check cancellation/renewal setting.
- [ ] Identify tenant `*.onmicrosoft.com` (`andreyvankanmegne.onmicrosoft.com`).
- [ ] Confirm admin account has required roles; **enable MFA**.
- [ ] Create app-source repo **`enterprise-mail-ai`** (public, so org CI secrets apply - `feedback_repos_public_free_plan`).
- [ ] `README.md` with business problem + scope; first architecture diagram (draw.io skill, ADR-0006).
- [ ] Document tenant config **without exposing credentials** → `docs/runbooks/m365-tenant-baseline.md`.
- [ ] In **this** repo: scaffold `scripts/m365/` + `workloads/enterprise/enterprise-mail-ai/` placeholders.

**Day-1 deliverable:** a documented M365 dev environment ready for Exchange + Graph.

---

## 8. Open decisions to confirm (→ ADRs)

1. **Run location of the Python service** - local only (Path A) vs AKS GitOps (Path B). *Recommend: A
  now, B as one lab-day stretch.*
2. **Delegated vs app-only Graph permissions** - start delegated for the week-1 prototype, but plan to
  **flip ingestion to app-only** (Application Access Policy scoped to the sinistres mailbox) because
  that is what makes the 1-user production model work (§5b). *ADR when you flip.*
3. **Renew or export at trial end** - decide by week 3 so week 4 can export cleanly.
4. **IaC coverage of M365** - Entra pieces → Terraform (`azuread`); Exchange/SharePoint → PnP/Graph
  PowerShell scripts (no clean Terraform path). *Accepted split.*
5. **Ticket store** - SharePoint List for the trial/demo vs **Postgres** for production BI (§5c). *Start
  SharePoint; ADR the move to Postgres when Power BI/Streamlit analytics warrant it.*
6. **BI distribution** - Power Apps (operational, free) + Power BI Desktop (analyst) + Streamlit
  (broad/portfolio); **no embedded Pro report** (§5c). *ADR the three-layer split.*
7. **Branch tenancy & residency** - namespace-per-branch on one regional cluster (default) vs
  **cluster-per-region** when a regulator forces in-country data (§2e). *Start namespace-per-branch;
  ADR the move to a per-region cluster only when residency demands it (need-first).*
8. **ktayl Assist - permission-aware retrieval** (§2f) - security trimming by Entra group is a hard
  requirement, not a feature. *ADR the trimming model + the leak-eval.*
9. **ktayl Assist - index licensing** - serving M365-sourced content to Entra users without M365 seats
  (§2f). *ADR after verifying tenant licensing terms; frame as internal knowledge tool.*
10. **ktayl AI Platform - substrate** (§2g) - **DECIDED: Azure AI Foundry + Azure OpenAI**, with the
  **LiteLLM gateway kept in front as the hard-budget enforcement layer** (pay-go not PTU, model
  allow-list, Qdrant for RAG, minimal PEs, Langfuse spend obs). *ADR: Foundry + gateway-enforced caps.*
11. **VM Platform scope** (§2h) - **containers-first**; a VM is allowed only on a forcing function
  (Windows/RPA, legacy, vendor appliance, un-containerizable DB). *ADR each VM workload + any always-on
  VM cost exception.*
12. **VM app-hosting justification** (§2h) - hosting an *app* on a VM over AKS requires an ADR citing one
  gate reason (vendor-certified-OS, host-bound license, Windows/GUI, non-containerizable monolith,
  lift-and-shift, kernel access); *"simpler for one app" is not valid.* Lift-and-shift records a
  containerize-later trigger.
13. **Service extraction vs ktayl-core module** (§2i) - modular-monolith-first; extract only on a
  forcing function (the 6-reason test), language follows the reason. *DECIDED: integration→Go, mdm→Go,
  ai-copilot→Python, actuarial/IFRS-17 + reinsurance→C# carve-outs; rest stay modules. ADR each
  extraction + the 4 independence contracts.*
14. **Identity model** (§2j) - **DECIDED: Entra-ID-only IdP** (no AD DS; Entra Domain Services as the
  need-first LDAP escape hatch). *Verify M365-trial-tenant == Azure Entra tenant (ADR if separate).*
15. **IGA: MidPoint vs Entra P2 Governance** (§2j) - self-hosted **MidPoint (ktayl-iam)** over per-seat
  Entra P2 (sovereign/cost-floor, governs all systems). *Need-first: start Entra-groups + role catalog;
  ADR the MidPoint adoption when entitlement/audit need is real.*
16. **Business-apps suite: Odoo (self-hosted CE), ERPNext dropped** (§2i) - **DECIDED** for integration
  capacity; FOSS/sovereign (not Dynamics per-seat). **Odoo is also the finance/accounting SoR** (covers the
  a partner-accounts ledger + SAP-finance function; ktayl-core billing posts to it via API; ktayl-mdm feeds partner identity).
  *ADR must: pin **CE not EE**, verify **CE + OCA** accounting covers the required GL/AR/AP reports, scope
  which Odoo modules (vs GLPI ITSM / ktayl-core LOB), wire Entra OIDC SSO + MDM resolver, and update the
  ERPNext references in `reuse-first.md` + `architecture-strategy.md`.*
17. **CI/CD Workflow Library** (§2e) - adopt a shared org **`.github`/`ci-workflows`** repo of reusable
  workflows + composite actions + SHA-pinned approved actions = the golden-path CI backbone (the BMAD-sync
  thin-caller model generalised). *WET-first (extract on 3rd repeat); consumers pin `@v1`/SHA, never `@main`.*
18. **PBAC - fine-grained runtime authorization** (§2j) - the **third authz layer** (authN → IGA → **PBAC**
  → enforce); **distinct from PIM** (privileged JIT elevation, an IGA slice). **DECIDED: embed in-process**
  (Spring Security / OPA / Cedar / Casbin) in ktayl-core; **externalize to a shared OPA/OpenFGA PDP only on
  a forcing function** (≥2 services sharing policy). *ADR when externalized.*
19. **Integration platform = ktayl-integration, composed** (§2i) - the integration *platform* = 3
  pillars (Infrastructure/Tooling/Guidelines) composed from **ktayl-integration + Backstage + the
  OpenAPI/AsyncAPI standard + the Workflow Library**; **compose-not-buy** (Entra+Backstage+Cilium; Kong OSS
  only at the INT-01 trigger). *Boundary: reusable→platform, business-specific→the domain (RI-05).*
20. **Managed-vs-self-host decision discipline** (§2k) - use Azure broadly to build cloud expertise, but
  **always cost-controlled**; **managed** when free/cheap + undifferentiated, **self-host on AKS** when
  high-fixed-cost / sovereignty / the-lesson-is-self-host / always-on-cheaper. *Every service choice records
  the verdict + cost + exit in its ADR; the expert skill is knowing when to say no.*
21. **ktayl-core = the core insurance backbone** (§2i) - the 6 core domains map onto
  ktayl-core modules + extracted services + Odoo; identity externalized (Entra/IGA/PBAC). *Required: make
  the **legal-entity/carrier dimension** first-class in the ktayl-core domain model (entity-scoped data +
  PBAC entity boundaries) - the one implicit gap.*
22. **CIAM (customer identity) - separate plane, self-host-and-extend** (§2j) - a customer portal needs
  **CIAM distinct from workforce IAM** (never in the workforce tenant). **DECIDED: self-host Keycloak/
  Authentik as the engine + build the differentiated layer on top (flows/portal/provisioning/MDM);
  NEVER build the auth engine from scratch** (reportable-PII risk + junior red flag; `application-security.md`).
  *Entra External ID = managed alternative (§2k). Customer portal = external twin of the intranet (§2d),
  Distribution #13 surface, MDM-resolved customers.*
23. **Reserving - dual-value reserve model** (§2i) - case reserve in **ktayl-claims** + actuarial
  reserving in **FIN-03/C# engine**; contract terms from the ktayl-core policy module. *Required: the
  reserve model is **dual-value - ground-up (total loss) AND covered amount** (after deductible/limit/
  layers), not payable-only; feeds claims→actuarial→underwriting. Explainability via AI-copilot.*
24. **Workflow orchestration (BPM) - policy-mgmt/Camunda capability** (§2i) - policy mgmt = ktayl-core
  `policy` module; the new piece = BPM for long-running human-task processes. **DECIDED: embed Camunda 7
  Community / Flowable *in* ktayl-core (Spring, in-process), NOT a sync orchestration service; externalize
  to Temporal/Zeebe only on a forcing function.** *Litmus: long-running + human tasks + auditable BPMN →
  engine; else in-process (need-first).*
25. **Claims dependency graph (Claim Management) - 2 gaps** (§2i) - ktayl-claims' ~15 deps validate
  integration-platform/MDM/async-first. *(a) **Cumul/accumulation control** is under-named → name it a shared
  capability (claims + underwriting consume it). (b) Messaging transport = **§2k**: default **NATS
  self-hosted**, managed Azure Service Bus/Event Hub only if worth the per-op billing. (c) build the
  claims **C4 integration diagram** as evidence.*
26. **Claim intake (group-accident) - multi-channel FNOL** (§2i) - portal (CIAM) + mailroom (§2c) + phone
  converge on **one intake workflow → one PreClaim → BPM-routed claim**. *Make multi-channel-FNOL=one-workflow
  + the **PreClaim provisional state** explicit; the enterprise's "future automation" (coverage/doc/
  assignment/transitions) = the ktayl AI-copilot + §2c routing + BPM value prop.*
27. **Claim preparation (Claims Copilot) = ktayl-ai-copilot flagship (#19)** (§2i) - the 9-step prep pipeline between
  FNOL intake and the handler; its 5 challenges = the codified AI guardrails (OCR/IDP · integration ·
  evals · citations+Langfuse · HITL). **DECIDED: the AI flagship use case** (ties platform §2g + copilot
  §2f + IDP + mailroom §2c + claims). *Agentic + HITL, not chat-on-docs; augment-the-handler, human decides.*
28. **Data Platform - self-host dbt warehouse, not Snowflake** (§2i) - Data Platform #5
  (`ktayl-data-platform`, dbt+ingest+Metabase) = the analytical layer feeding BI (§5c) + AI (actuarial +
  evals). **DECIDED (§2k): self-hosted dbt warehouse** (Postgres/DuckDB/ClickHouse); managed Snowflake/
  Synapse/Fabric only on a forcing function. *Confirms the 3-layer split: operational ≠ MDM ≠ analytical.*
29. **Underwriting copilot = ktayl-ai-copilot #19, the Claims Copilot's twin** (§2i) - underwriting-side copilot
  (multi-agent on §2g, consuming #12 + #27, RAG-grounded, HITL). *Validates §2g (one-runtime-via-gateway);
  names **durable agent workflows** (checkpointing/Temporal - agent-side of #24) + **versioned contracts**
  (integration-platform discipline). Claims Copilot + Underwriting Copilot = two flagships on one AI platform.*
30. **Complex-injury claims module + reserving ladder** (§2i) - specialized complex medical-liability/
  personal-injury **module inside ktayl-claims** (complements, not a service); reuses the PreClaim state.
  *Names the **reserving ladder**: ground-up dual-value → **complex-injury long-tail heads-of-damage** (future-medical/
  rehab/care/earnings, periodic+discounted, via FIN-03/C#) → actuarial IBNR/ultimate. Reserve ≠ a single number.*
31. **AI-Act-by-design - tier every AI use case at the gate** (§2g) - with many AI systems, **EU AI Act
  classification is a pre-build GATE**, not bolt-on; controls scale with tier. *ktayl B2B/P&C → mostly
  **limited-risk**, not Annex-III high-risk (GDPR Art.22 bites harder); **HITL** is the primary mitigation.
  Per system: system card + eval + lineage + Langfuse traceability, tracked in an **AI use-case register**.*
32. **AI agent portfolio - 6 missing agents to build** (§2g) - benchmarked vs a 65+-agent catalogue; 5
  covered (Underwriting Copilot/Claims Copilot/FNOL/claims/Assist). **To build: IT-Help-Desk (#16) · Regulatory-Compliance (#15,
  rules+AI+HITL) · Billing-Reconciliation (#14) · Data-Q&A text-to-SQL (#5, read-only) · Broker-Helpdesk
  (#13, a scoped Assist) · Meeting-Summarizer (low-prio).** *RAG-chat ≠ new agent (→ Assist §2f); each
  agentic one gets system-card + eval + tier before build.*
33. **Integration-first & automation-first - cohesion over collection** (§2l) - fragmentation = the #1 ops
  toil; every system is built to **integrate** (API contract + events + MDM) and **automate** a manual
  handoff **from day one** - never an island. *Mechanisms: the integration platform/NATS · MDM · SSO/PBAC · modular-monolith ·
  golden path · one obs pane · BPM+agents. SDD gate: a system that can't say how it integrates + what it
  automates = re-scope it.*
34. **Model customization - prompt-first, fine-tune on a forcing function** (§2g) - default = best model +
  prompt + RAG; **fine-tune only** for (1) same-quality-lower-cost (+ distillation) or (2) better edge-case
  decisions (incl. **abstain**). *Axes: SFT/DPO/RL/continued-pretrain × full/LoRA/QLoRA; proof = held-out
  eval (regression blocks); training is a metered one-off that must beat the inference saving; HITL + AI-Act tier.*

> First real milestone, everything builds on it: **a shared mailbox reachable securely from Microsoft
> Graph via least-privilege Entra app registration.** Get that solid in week 1.
