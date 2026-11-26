"""Showback/chargeback engine. Money is integer cents; allocation conserves every cent."""
from __future__ import annotations
import csv
import json
from collections import defaultdict
from decimal import Decimal
from pathlib import Path
from .model import Node, account_index

UNALLOCATED = "unallocated"


def to_cents(s: str) -> int:
    return int((Decimal(s) * 100).to_integral_value())


def split_cents(total: int, weights: dict[str, int | float]) -> dict[str, int]:
    """Largest-remainder apportionment: sum(result) == total, always."""
    keys = list(weights)
    wsum = sum(weights.values())
    if not keys or wsum <= 0:
        raise ValueError("weights must be positive")
    raw = {k: total * weights[k] / wsum for k in keys}
    out = {k: int(raw[k] // 1) for k in keys}
    rem = total - sum(out.values())
    for k in sorted(keys, key=lambda k: (-(raw[k] - out[k]), k))[:rem]:
        out[k] += 1
    return out


def load_billing(path: str | Path) -> list[dict]:
    with open(path, newline="") as fh:
        return list(csv.DictReader(fh))


def attribute(root: Node, rows: list[dict]) -> tuple[dict[str, int], dict[str, int], dict[str, int]]:
    """Return (direct_by_bu, pools, per_account) in cents. Unmapped spend becomes the 'unallocated' pool."""
    idx = account_index(root)
    direct: dict[str, int] = defaultdict(int)
    pools: dict[str, int] = defaultdict(int)
    per_account: dict[str, int] = defaultdict(int)
    for r in rows:
        cents = to_cents(r["BilledCost"])
        node = idx.get((r["ProviderName"], r["SubAccountId"]))
        if node is None:
            pools[UNALLOCATED] += cents
            per_account[f"?{r['ProviderName']}:{r['SubAccountId']}"] += cents
        elif node.is_pool:
            pools[node.attrs["pool"]] += cents
            per_account[node.id] += cents
        else:
            direct[node.bu().id] += cents
            per_account[node.id] += cents
    return dict(direct), dict(pools), dict(per_account)


def allocate(root: Node, rows: list[dict], rules: dict) -> dict:
    direct, pools, per_account = attribute(root, rows)
    targets = rules["targets"]
    allocated: dict[str, dict[str, int]] = {t: defaultdict(int) for t in targets}
    for rule in rules["pools"]:
        amount = pools.get(rule["pool"], 0)
        if amount == 0:
            continue
        m = rule["method"]
        if m == "proportional":
            weights = {t: direct.get(t, 0) for t in targets}
        elif m == "even":
            weights = {t: 1 for t in targets}
        elif m == "driver":
            weights = {t: rule["driver"][t] for t in targets}
        elif m == "fixed":
            weights = {t: rule["split"][t] for t in targets}
        else:
            raise ValueError(f"unknown method {m}")
        for t, c in split_cents(amount, weights).items():
            allocated[t][rule["pool"]] += c
    unruled = {p: a for p, a in pools.items() if p not in {r["pool"] for r in rules["pools"]}}
    total_billed = sum(to_cents(r["BilledCost"]) for r in rows)
    total_loaded = sum(direct.get(t, 0) for t in targets) + sum(sum(v.values()) for v in allocated.values())
    return {
        "direct": direct, "pools": pools, "allocated": {t: dict(v) for t, v in allocated.items()},
        "unruled_pools": unruled, "per_account": per_account,
        "total_billed": total_billed, "total_loaded": total_loaded,
        "conserved": total_billed == total_loaded + sum(unruled.values()),
    }


def money(c: int) -> str:
    return f"${c/100:,.2f}"


def report_md(root: Node, result: dict, rules: dict) -> str:
    names = {n.id: n.name for n in root.walk()}
    lines = ["# Showback report", "", "| Business unit | Direct | Shared allocated | Fully loaded | Shared % |", "|---|---:|---:|---:|---:|"]
    for t in rules["targets"]:
        d = result["direct"].get(t, 0)
        s = sum(result["allocated"][t].values())
        lines.append(f"| {names[t]} | {money(d)} | {money(s)} | {money(d+s)} | {s/(d+s)*100:.1f}% |")
    lines += ["", "## Shared pools", "", "| Pool | Billed | Method |", "|---|---:|---|"]
    meth = {r["pool"]: r["method"] for r in rules["pools"]}
    for p, c in sorted(result["pools"].items()):
        lines.append(f"| {p} | {money(c)} | {meth.get(p, 'NO RULE')} |")
    un = result["pools"].get(UNALLOCATED, 0)
    pct = un / result["total_billed"] * 100
    lines += ["", f"**Total billed:** {money(result['total_billed'])}  ", f"**Fully loaded:** {money(result['total_loaded'])}  ",
              f"**Conservation check:** {'PASS' if result['conserved'] else 'FAIL'}  ",
              f"**Unmapped spend (governance gap):** {money(un)} ({pct:.2f}% of bill)"]
    return "\n".join(lines) + "\n"
