# Billing Account & Cost Hierarchy Design (Project 22)

A working reference implementation for designing and operating a multi-cloud billing and cost hierarchy across AWS, Azure and Google Cloud, aimed at executives, CFO offices and architects in banks, federal agencies, parastatals and large enterprises.

It ships three things:

1. **A diagram atlas** — 16 architecture diagrams, centred on the *Four Planes* model: contract, billing, governance and attribution are four different trees, and cost programs fail when they are collapsed into one. See [`docs/01-diagram-atlas.md`](docs/01-diagram-atlas.md).
2. **A live engine** (Python standard library only) that validates a hierarchy, ingests FOCUS-aligned billing rows, allocates shared costs, proves conservation to the cent, and renders the hierarchy with cost roll-ups.
3. **Terraform** for the per-cloud scaffolding: AWS OUs, Cost Category, budgets and anomaly detection; Azure management groups and budgets; GCP folders and billing budgets.

## Quick start

```bash
make all          # generate sample data, validate, report, diagram, test
```

or step by step:

```bash
python3 scripts/gen_sample.py                       # synthetic Oct 2026 bill, 2,046 rows
PYTHONPATH=src python3 -m costhier validate         # policy-as-code checks H001–H012
PYTHONPATH=src python3 -m costhier allocate         # showback report (stdout)
PYTHONPATH=src python3 -m costhier render           # Mermaid hierarchy with $ roll-ups
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

Exit codes: `0` ok, `1` validation errors, `2` conservation failure. Wire both into CI.

## Sample output (Meridian National Bank, October 2026)

| Business unit | Direct | Shared allocated | Fully loaded |
|---|---:|---:|---:|
| Retail Banking | $164,202.16 | $47,030.07 | $211,232.23 |
| Treasury | $45,060.40 | $19,116.69 | $64,177.09 |
| Capital Markets | $88,532.56 | $29,169.64 | $117,702.20 |

Total billed $393,111.52 = total fully loaded. Conservation: PASS. Unmapped spend: 1.09% of the bill, which is the number the governance team is expected to drive down.

## Layout

```
data/        hierarchy.json (crosswalk), allocation_rules.json, billing_2026-10.csv (synthetic)
src/costhier model, validate, allocate, render, cli
terraform/   aws/ azure/ gcp/
docs/        diagram atlas, ADRs, executive brief, generated showback report and live hierarchy
tests/       12 unit tests incl. cent-conservation and orphan-spend routing
```

## Using it on a real estate

1. Replace `data/hierarchy.json` with your accounts, owners and cost centers.
2. Export billing from each cloud (CUR 2.0, Cost Management exports, BigQuery export), normalize to the FOCUS columns in ADR-8, and write one CSV per period.
3. Edit `data/allocation_rules.json` to match your approved shared-cost policy.
4. Run in shadow mode for one close before posting any journal.

## Notes and limits

- All data and names are synthetic. Account IDs are fake.
- Terraform is scaffolding written against current provider schemas but has not been applied in this environment; run `terraform validate` and `plan` before use, and check provider versions.
- Cloud billing features change; verify product-specific behavior (for example, MCA versus EA scopes, or AWS Billing Conductor) against current vendor documentation.
