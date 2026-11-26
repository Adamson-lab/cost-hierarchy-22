"""Render the live hierarchy (optionally with cost roll-up) as a Mermaid flowchart."""
from __future__ import annotations
from .model import Node

STYLE = {"org": "fill:#1f2937,color:#fff", "bu": "fill:#0f766e,color:#fff",
         "product": "fill:#1d4ed8,color:#fff", "account": "fill:#f3f4f6,color:#111,stroke:#9ca3af"}
CLOUD = {"aws": "AWS", "azure": "AZ", "gcp": "GCP"}


def mermaid(root: Node, per_account: dict[str, int] | None = None) -> str:
    out = ["flowchart TB"]
    rollup: dict[str, int] = {}
    if per_account:
        def total(n: Node) -> int:
            rollup[n.id] = per_account.get(n.id, 0) + sum(total(c) for c in n.children)
            return rollup[n.id]
        total(root)
    for n in root.walk():
        label = n.name
        if n.kind == "account":
            label += f"<br/>{CLOUD[n.attrs['cloud']]} · {n.attrs['env']}"
        if per_account:
            label += f"<br/>${rollup[n.id]/100:,.0f}"
        nid = n.id.replace("-", "_")
        out.append(f'  {nid}["{label}"]')
        if n.parent:
            out.append(f"  {n.parent.id.replace('-', '_')} --> {nid}")
    for kind, style in STYLE.items():
        for n in root.walk():
            if n.kind == kind:
                out.append(f"  style {n.id.replace('-', '_')} {style}")
    return "\n".join(out) + "\n"
