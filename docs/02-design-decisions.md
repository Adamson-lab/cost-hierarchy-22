# Architecture Decision Records

| # | Decision | Status |
|---|---|---|
| 1 | Model four planes (contract, billing, governance, attribution) separately | Accepted |
| 2 | Attribute structurally by account first; tags are a second-order signal | Accepted |
| 3 | The crosswalk lives in Git, reviewed by BU finance via CODEOWNERS | Accepted |
| 4 | Money is integer cents; allocation uses largest-remainder apportionment | Accepted |
| 5 | Unmapped spend is never dropped: it becomes an explicit `unallocated` pool | Accepted |
| 6 | The payer / management account hosts no workloads | Accepted |
| 7 | Shared costs are allocated by declared rule, not by negotiation each month | Accepted |
| 8 | Normalize to FOCUS columns before allocation | Accepted |

## ADR-1 Four planes
**Context.** Billing scopes, governance scopes and finance structures change at different speeds and belong to different owners.
**Decision.** Keep them as separate trees joined by an explicit crosswalk.
**Consequences.** A reorg edits the attribution plane only; a legal-entity change edits the billing plane only.

## ADR-2 Structural attribution over tag-based
**Decision.** An account/subscription/project belongs to exactly one product. Tags refine within an account; they never decide which BU pays.
**Why.** Tags drift and cannot cover untaggable charges (support, tax, some commitments). Account boundaries cannot drift silently.

## ADR-3 Crosswalk in Git
**Decision.** `data/hierarchy.json` is the source of truth. A pull request is the only way to add or move an account. CI runs `costhier validate` and the tests.
**Consequences.** Every attribution change has an author, a reviewer and a timestamp, which is what auditors ask for.

## ADR-4 Integer cents
**Decision.** Parse decimals once, compute in integer cents, split with largest remainder.
**Consequences.** Invariant INV-4 (sum of loaded = sum billed) holds exactly. See `tests/test_costhier.py`.

## ADR-5 Explicit unallocated pool
**Decision.** Spend from accounts not in the crosswalk is accrued to `unallocated`, spread proportionally, and reported as a governance gap.
**Why.** Dropping it breaks reconciliation to the invoice; hiding it removes the incentive to fix it.

## ADR-6 Clean payer account
**Decision.** No workloads in the AWS management account, the MCA billing owner identities, or the GCP billing-admin project.
**Why.** It concentrates the largest blast radius in the estate (see Diagram 15).

## ADR-7 Declared allocation rules
**Decision.** Rules live in `data/allocation_rules.json`: `proportional`, `even`, `driver`, `fixed`. Changing a rule is a reviewed change effective from a period start.
**Consequences.** Month-end becomes a computation, not a meeting.

## ADR-8 FOCUS normalization
**Decision.** Normalize each cloud export to FOCUS-aligned columns (`ProviderName`, `SubAccountId`, `BilledCost`, `ChargePeriodStart`, `ServiceName`, `ChargeCategory`) before allocation.
**Why.** One engine, three clouds, no per-cloud branching in the allocation logic.
