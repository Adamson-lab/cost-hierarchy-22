"""Policy-as-code checks for the cost hierarchy. Each rule returns Findings."""
from __future__ import annotations
import re
from dataclasses import dataclass
from .model import Node, KIND_ORDER, account_index

ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{2,39}$")
ENVS = {"prod", "nonprod", "sandbox", "shared"}
MAX_DEPTH = 4


@dataclass(frozen=True)
class Finding:
    severity: str  # ERROR | WARN
    rule: str
    node: str
    message: str

    def __str__(self) -> str:
        return f"[{self.severity}] {self.rule} {self.node}: {self.message}"


def validate(root: Node) -> list[Finding]:
    f: list[Finding] = []
    seen: set[str] = set()
    for n in root.walk():
        if n.id in seen:
            f.append(Finding("ERROR", "H001-unique-id", n.id, "duplicate node id"))
        seen.add(n.id)
        if not ID_RE.match(n.id):
            f.append(Finding("ERROR", "H002-naming", n.id, "id must match ^[a-z0-9][a-z0-9-]{2,39}$"))
        if n.depth() > MAX_DEPTH:
            f.append(Finding("ERROR", "H003-depth", n.id, f"depth {n.depth()} exceeds {MAX_DEPTH}"))
        if n.parent is not None:
            pk, ck = KIND_ORDER.get(n.parent.kind, -1), KIND_ORDER.get(n.kind, -1)
            pool_under_bu = n.kind == "account" and n.parent.kind == "bu" and n.is_pool
            if ck <= pk or (ck - pk > 1 and not pool_under_bu):
                f.append(Finding("ERROR", "H004-kind-order", n.id, f"{n.kind} cannot sit under {n.parent.kind}"))
        if n.kind in ("bu", "product"):
            if not n.owner:
                f.append(Finding("ERROR", "H005-owner", n.id, "missing accountable owner"))
            if not n.cost_center:
                f.append(Finding("ERROR", "H006-cost-center", n.id, "missing cost center"))
        if n.kind == "account":
            a = n.attrs
            if a.get("cloud") not in {"aws", "azure", "gcp"}:
                f.append(Finding("ERROR", "H007-cloud", n.id, "cloud must be aws|azure|gcp"))
            if not a.get("account_id"):
                f.append(Finding("ERROR", "H008-account-id", n.id, "missing account_id"))
            if a.get("env") not in ENVS:
                f.append(Finding("ERROR", "H009-env", n.id, f"env must be one of {sorted(ENVS)}"))
            if a.get("env") != "shared" and not a.get("budget_monthly"):
                f.append(Finding("ERROR", "H010-budget", n.id, "non-shared account needs budget_monthly > 0"))
            if a.get("env") == "sandbox" and a.get("budget_monthly", 0) > 5000:
                f.append(Finding("WARN", "H011-sandbox-cap", n.id, "sandbox budget above 5000 - review"))
    # one (cloud, account_id) may appear only once
    keys: dict[tuple, str] = {}
    for n in root.walk():
        if n.kind == "account":
            k = (n.attrs.get("cloud"), n.attrs.get("account_id"))
            if k in keys:
                f.append(Finding("ERROR", "H012-multi-parent", n.id, f"account also registered as {keys[k]}"))
            keys[k] = n.id
    return f


def has_errors(findings: list[Finding]) -> bool:
    return any(x.severity == "ERROR" for x in findings)
