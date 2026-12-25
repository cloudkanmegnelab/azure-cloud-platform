"""
EnterpriseMail AI - mailroom pipeline (C4 container / data-flow view).

The committed poster for the section-1 Mermaid pipeline: insurance shared mailboxes
-> Microsoft Graph -> Python FastAPI (Ollama + rules: classify/extract/enrich) ->
SharePoint EmailTickets -> Power Apps / Power Automate / Power BI.

Quality bar (diagrams-as-code.md): every edge carries a verb; solid blue =
principal flow, dashed grey = backing; light high-contrast theme; label is
authoritative. No em dashes.

Build:  pip install -r requirements.txt   (system dep: graphviz `dot`)
        python mailroom_pipeline.py
Output: ../../website/static/img/architecture/mailroom_pipeline.{png,svg}
"""

from pathlib import Path

from diagrams import Diagram, Cluster, Edge
from diagrams.onprem.client import Client
from diagrams.onprem.network import Internet
from diagrams.programming.framework import Fastapi
from diagrams.programming.language import Python
from diagrams.generic.storage import Storage
from diagrams.generic.blank import Blank

OUT = Path(__file__).resolve().parents[2] / "website" / "static" / "img" / "architecture"
OUT.mkdir(parents=True, exist_ok=True)

GRAPH_ATTR = {
    "bgcolor": "white",
    "fontname": "Helvetica",
    "fontsize": "22",
    "labelloc": "t",
    "pad": "0.7",
    "nodesep": "0.6",
    "ranksep": "1.2",
    "splines": "spline",
}
NODE_ATTR = {"fontname": "Helvetica", "fontsize": "12", "fontcolor": "#1a1a1a"}
EDGE_ATTR = {"fontname": "Helvetica", "fontsize": "11", "color": "#444444", "penwidth": "1.6"}


def principal(label=""):
    return Edge(color="#1a73e8", penwidth="2.2", label=label)


def backing(label=""):
    return Edge(color="#888888", style="dashed", penwidth="1.3", label=label, constraint="false")


with Diagram(
    "EnterpriseMail AI - mailroom pipeline",
    filename=str(OUT / "mailroom_pipeline"),
    outformat=["png", "svg"],
    show=False,
    direction="TB",
    graph_attr=GRAPH_ATTR,
    node_attr=NODE_ATTR,
    edge_attr=EDGE_ATTR,
):
    with Cluster("Insurance shared mailboxes"):
        boxes = [
            Client("claims@"),
            Client("submissions@"),
            Client("complaints@"),
            Client("dpo@"),
            Client("broker@"),
            Client("renewals@"),
        ]

    graph = Internet("Microsoft Graph API\ndelegated -> app-only\naccess-policy-scoped")

    with Cluster("Python FastAPI service  (Ollama local LLM + rules engine)"):
        cls = Blank("classify\ncategory / line of business\npriority / CAT / owning team")
        ext = Blank("extract\npolicy# / claim#\nbroker code / LEI / dates")
        enr = Blank("enrich\nOCR/IDP / fraud-SIU signal\nregulatory-deadline stamp")
        svc = Fastapi("FastAPI + rules")
        svc >> Edge(color="#ef6c00", penwidth="1.6") >> cls
        svc >> Edge(color="#ef6c00", penwidth="1.6") >> ext
        svc >> Edge(color="#ef6c00", penwidth="1.6") >> enr
        ollama = Python("Ollama local LLM")
        ollama >> Edge(color="#888888", style="dashed", constraint="false") >> svc

    tickets = Storage("SharePoint List: EmailTickets\nmetadata + audit history\nbodies stay in Exchange")

    with Cluster("Microsoft 365 surfaces"):
        papps = Blank("Power Apps\ntriage / My Tickets / Approvals\n6+ screens, role-based")
        pauto = Blank("Power Automate\nassignment / approval chains\nTeams-Outlook alerts / SLA escalation")
        pbi = Blank("Power BI\noperations / regulatory-SLA\nclassification-accuracy dashboards")

    for b in boxes:
        b >> Edge(color="#1a73e8", penwidth="1.8", label="reads") >> graph
    graph >> principal("ingest") >> svc
    enr >> principal("idempotent write\ndedup on Graph immutable id") >> tickets
    tickets >> principal() >> papps
    tickets >> principal() >> pauto
    tickets >> principal() >> pbi
