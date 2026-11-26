"""Deterministic synthetic FOCUS-aligned billing data for Oct 2026 (seeded)."""
import csv, random, sys
from datetime import date, timedelta
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from costhier import model

random.seed(2210)
root = model.load("data/hierarchy.json")
SERVICES = {"aws": ["Amazon EC2", "Amazon RDS", "Amazon S3", "Data Transfer"],
            "azure": ["Virtual Machines", "Azure SQL", "Storage", "Bandwidth"],
            "gcp": ["Compute Engine", "BigQuery", "Cloud Storage", "Networking"]}
SHARE = [0.45, 0.30, 0.15, 0.10]
POOL_MONTHLY = {"network": 38000, "security": 22000, "observability": 14000, "support": 17000}
rows = []
start = date(2026, 10, 1)

def emit(prov, acct, day, svc, cost, tags):
    rows.append({"BillingPeriodStart": "2026-10-01", "ChargePeriodStart": day.isoformat(), "ProviderName": prov,
                 "SubAccountId": acct, "ServiceName": svc, "ChargeCategory": "Usage",
                 "BilledCost": f"{cost:.2f}", "Tags": tags})

for n in root.walk():
    if n.kind != "account":
        continue
    a = n.attrs
    if n.is_pool:
        monthly = POOL_MONTHLY[a["pool"]]
        if a["pool"] == "network":
            monthly /= 2  # two hubs
    else:
        monthly = a["budget_monthly"] * random.uniform(0.82, 0.99)
    for d in range(31):
        day = start + timedelta(days=d)
        for svc, sh in zip(SERVICES[a["cloud"]], SHARE):
            c = monthly / 31 * sh * random.uniform(0.9, 1.1)
            emit(a["cloud"], a["account_id"], day, svc, c, f"cost_center={n.cost_center or n.parent.cost_center}")
# orphan accounts: spend that exists in the bill but not in the hierarchy
for d in range(31):
    day = start + timedelta(days=d)
    emit("aws", "444444444444", day, "Amazon EC2", 95 * random.uniform(0.8, 1.2), "")
    emit("azure", "sub-orphan-0099", day, "Virtual Machines", 40 * random.uniform(0.8, 1.2), "")
with open("data/billing_2026-10.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0]))
    w.writeheader(); w.writerows(rows)
print(len(rows), "rows")
