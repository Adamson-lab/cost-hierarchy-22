# Executive Brief: Billing Account & Cost Hierarchy

**Decision requested.** Approve the four-plane model, a Git-controlled crosswalk, and a monthly close driven by the allocation engine.

**The problem.** Multi-cloud estates have three invoices, three hierarchies and no single answer to "who spent this, and who pays?". Finance reconciles by spreadsheet; engineering learns about overruns after month-end.

**What this design gives you**
- One fully-loaded cost per business unit that reconciles to the cent with the cloud invoices.
- A standing governance metric: unmapped spend as a share of the bill (sample data: 1.09%, target under 2%, trending to under 0.5%).
- Auditable change control: every account-to-owner mapping change is a reviewed pull request.
- Budget guardrails at the BU level in each cloud, wired to the same hierarchy.

**What it does not do.** It does not choose your cloud contracts, replace your ERP, or settle internal politics about drivers. It makes those choices explicit and reviewable.

**Controls an auditor can test**

| Control | Evidence |
|---|---|
| Every account has an owner and cost center | `costhier validate` output, H005/H006 |
| Allocation conserves value | INV-3/INV-4 checks, conservation line in each report |
| Mapping changes are authorized | Git history, CODEOWNERS approvals |
| Payer account is isolated | ADR-6, org policy exports |
| Periods are immutable once closed | Snapshot of hierarchy + rules per period |

**Risks and asks.** Executive sponsor from Finance and from Technology; BU finance leads named as CODEOWNERS; 24-week rollout (Diagram 16).
