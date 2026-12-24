"""
ktayl IS — Cohesion (C4 container / technology-topology view).

The committed evidence version of the §2l Mermaid "cohesion diagram": the whole
insurance IS as ONE integrated graph — every channel + system connects THROUGH the
integration + identity spine (GIP events + MDM + Entra), and AI + BPM automate the
handoffs. Logical/capability view (not a liveness claim).

Quality bar (diagrams-as-code.md): every edge carries a VERB; solid = principal
flow, dashed = backing dependency; light high-contrast theme; label is authoritative.

Build:  pip install -r requirements.txt  (system dep: graphviz `dot`)
        python ktayl_is_container.py
Output: ../../website/static/img/architecture/ktayl_is_container.{png,svg}
"""

from pathlib import Path

from diagrams import Diagram, Cluster, Edge
from diagrams.onprem.client import Users, Client
from diagrams.onprem.network import Traefik
from diagrams.onprem.queue import Kafka            # label = NATS (semantic fallback)
from diagrams.onprem.database import Postgresql
from diagrams.onprem.monitoring import Grafana
from diagrams.programming.framework import Spring, React
from diagrams.programming.language import Python, Csharp
from diagrams.generic.blank import Blank
from diagrams.generic.storage import Storage
from diagrams.azure.identity import ActiveDirectory

OUT = Path(__file__).resolve().parents[2] / "website" / "static" / "img" / "architecture"
OUT.mkdir(parents=True, exist_ok=True)

# light, high-contrast, print-safe
GRAPH_ATTR = {
    "bgcolor": "white",
    "fontname": "Helvetica",
    "fontsize": "22",
    "labelloc": "t",
    "pad": "0.7",
    "nodesep": "0.7",
    "ranksep": "1.4",
    "splines": "spline",
    "concentrate": "true",   # merge parallel edges → less clutter
}
NODE_ATTR = {"fontname": "Helvetica", "fontsize": "13", "fontcolor": "#1a1a1a"}
EDGE_ATTR = {"fontname": "Helvetica", "fontsize": "11", "color": "#444444", "penwidth": "1.6"}

# Only the main vertical flow CONSTRAINS layout; cross-cutting edges don't (constraint=false)
# → clean top-to-bottom ranks, far fewer crossings.
def principal(label=""):
    return Edge(color="#1a73e8", penwidth="2.2", label=label)

def event(label="", constrain=False):
    return Edge(color="#ef6c00", style="dashed", penwidth="1.9", label=label,
                constraint="true" if constrain else "false")

def backing(label=""):
    return Edge(color="#888888", style="dashed", penwidth="1.3", label=label, constraint="false")

with Diagram(
    "ktayl Insurance IS — Cohesion (integration-first, one graph)",
    filename=str(OUT / "ktayl_is_container"),
    outformat=["png", "svg"],
    show=False,
    direction="TB",
    graph_attr=GRAPH_ATTR,
    node_attr=NODE_ATTR,
    edge_attr=EDGE_ATTR,
):
    with Cluster("Channels — one front door each"):
        mailroom = Users("Mailroom §2c\nFNOL / correspondence")
        portal = Client("Customer portal\nCIAM §2j")
        broker = Client("Broker portal #13")
        intranet = Client("Intranet §2d")
        channels = [mailroom, portal, broker, intranet]

    with Cluster("Integration + identity spine  (the anti-fragmentation core)"):
        gip = Traefik("GIP · ktayl-integration\nAPI gateway")
        nats = Kafka("NATS event backbone")
        mdm = Postgresql("ktayl-mdm\ngolden records")
        entra = ActiveDirectory("Entra SSO · IGA · PBAC")
        bpm = Blank("BPM / workflow #24")

    with Cluster("ktayl-core — insurance LOB backbone (modular monolith)"):
        policy = Spring("Policy")
        billing = Spring("Billing")
        underwriting = Python("Underwriting #12")
        claims = Spring("Claims · MedEx · reserving")
        reinsurance = Csharp("Reinsurance #22")
        core = [policy, billing, underwriting, claims, reinsurance]

    with Cluster("Adopted / shared systems"):
        odoo = Storage("Odoo\nfinance SoR · GL/AR/AP")
        dms = Storage("ktayl-dms #24")
        glpi = Storage("GLPI ITSM #16")
        data = Postgresql("Data Platform #5\ndbt warehouse")

    with Cluster("AI platform §2g — augments, HITL"):
        eve = Python("EVE claims copilot")
        lumera = Python("Lumera UW copilot")
        agents = Python("Agents:\ncompliance · recon · helpdesk")

    obs = Grafana("One obs pane\nGrafana + Langfuse")

    # --- principal vertical flow: the ONLY constraining edges (drives the rank order) ---
    for c in channels:
        c >> principal() >> gip
    gip >> principal("routes") >> claims
    claims >> principal("posts") >> odoo
    claims >> Edge(color="#1a73e8", penwidth="1.8", label="reporting") >> data

    # --- events via the backbone (non-constraining) ---
    gip >> event("events") >> nats
    nats >> event("business events") >> claims
    nats >> event() >> odoo
    reinsurance >> event("cessions") >> odoo
    billing >> event("GL postings") >> odoo

    # --- cross-cutting spine services (backing, non-constraining, representative edges) ---
    for n in (claims, odoo, agents):
        mdm >> backing("resolves") >> n
    for n in (portal, claims, agents):
        entra >> backing("SSO+authz") >> n
    bpm >> backing("orchestrates") >> claims

    # --- AI augments the domains (principal, HITL) ---
    eve >> principal("prepares·HITL") >> claims
    lumera >> principal("prepares·HITL") >> underwriting
    agents >> Edge(color="#1a73e8", penwidth="1.8", label="acts via") >> gip

    # --- observability (backing, non-constraining) ---
    obs >> backing("scrapes") >> claims
    obs >> backing("traces") >> agents
