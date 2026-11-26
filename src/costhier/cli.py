from __future__ import annotations
import argparse
import json
import sys
from pathlib import Path
from . import model, validate as V, allocate as A, render as R


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="costhier")
    p.add_argument("command", choices=["validate", "render", "allocate"])
    p.add_argument("--hierarchy", default="data/hierarchy.json")
    p.add_argument("--rules", default="data/allocation_rules.json")
    p.add_argument("--billing", default="data/billing_2026-10.csv")
    p.add_argument("--out", default="-")
    a = p.parse_args(argv)
    root = model.load(a.hierarchy)
    text = ""
    if a.command == "validate":
        fs = V.validate(root)
        text = "\n".join(str(x) for x in fs) + ("\n" if fs else "") + f"{len(fs)} finding(s)\n"
        rc = 1 if V.has_errors(fs) else 0
    else:
        rc = 0
        rules = json.loads(Path(a.rules).read_text())
        rows = A.load_billing(a.billing)
        res = A.allocate(root, rows, rules)
        text = R.mermaid(root, res["per_account"]) if a.command == "render" else A.report_md(root, res, rules)
        if not res["conserved"]:
            rc = 2
    if a.out == "-":
        sys.stdout.write(text)
    else:
        Path(a.out).write_text(text)
    return rc


if __name__ == "__main__":
    sys.exit(main())
