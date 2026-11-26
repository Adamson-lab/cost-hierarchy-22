# Diagram Atlas — Billing Account & Cost Hierarchy Design

Sixteen diagrams. All are Mermaid, so GitHub renders them natively and they diff cleanly in pull requests.
Diagram 1 is the central idea; the rest elaborate it.

---

## 1. The Four Planes: why cost hierarchies fail

Most failed FinOps programs treat "the hierarchy" as one tree. There are four, with different owners, different change rates, and different tools.
A design is sound only when the **crosswalk** between planes is explicit and machine-checked.

```mermaid
flowchart TB
  subgraph P1["Plane 1 · CONTRACT (who we owe)"]
    direction LR
    C1["Enterprise agreement / MCA / PPA"] --> C2["Discount tiers, commitments, credits"]
  end
  subgraph P2["Plane 2 · BILLING (who gets invoiced)"]
    direction LR
    B1["Payer / billing account"] --> B2["Billing profile / invoice section"] --> B3["Invoice → ERP vendor record"]
  end
  subgraph P3["Plane 3 · GOVERNANCE (who may do what)"]
    direction LR
    G1["Org root"] --> G2["OU / Mgmt group / Folder"] --> G3["Account / Subscription / Project"]
  end
  subgraph P4["Plane 4 · ATTRIBUTION (who pays internally)"]
    direction LR
    A1["Business unit"] --> A2["Product"] --> A3["Cost center / GL code"]
  end
  P1 -->|"commitment pooling rules"| P2
  P2 -->|"1 account : exactly 1 billing parent"| P3
  P3 -->|"crosswalk table (validated in CI)"| P4
  P4 -.->|"showback / chargeback journal"| P2
  X{{"CROSSWALK<br/>(cloud, account_id) → product → BU → cost center"}}
  P3 --- X --- P4
  style X fill:#fde68a,stroke:#b45309,color:#111
```

---

## 2. Enterprise billing topology (three clouds, one finance view)

```mermaid
flowchart LR
  subgraph AWS["AWS"]
    AP["Management account<br/>(payer, consolidated billing)"]
    AP --> AOU["OUs → member accounts"]
    AP --> CUR["Data Exports (CUR 2.0)<br/>→ S3"]
  end
  subgraph AZ["Azure"]
    ZB["MCA billing account<br/>or EA enrollment"]
    ZB --> ZP["Billing profiles<br/>→ invoice sections"]
    ZP --> ZS["Subscriptions"]
    ZB --> ZX["Cost Mgmt exports → Storage"]
  end
  subgraph GC["Google Cloud"]
    GB["Cloud Billing account"]
    GB --> GP["Linked projects<br/>(folders for governance)"]
    GB --> GX["Billing export → BigQuery"]
  end
  CUR --> LAKE[("FinOps lake<br/>FOCUS-normalized")]
  ZX --> LAKE
  GX --> LAKE
  LAKE --> ENG["Allocation engine<br/>(this repo)"]
  XW[("Crosswalk<br/>hierarchy.json")] --> ENG
  ENG --> SB["Showback dashboards"]
  ENG --> CB["Chargeback journal → ERP / GL"]
  ENG --> GOV["Governance gap report<br/>(unmapped spend)"]
  AP -.-> INV1["Invoice 1"]
  ZP -.-> INV2["Invoices 2..n"]
  GB -.-> INV3["Invoice 3"]
  INV1 & INV2 & INV3 --> AP2["Accounts payable<br/>reconciliation"]
  CB --> AP2
```

---

## 3. AWS: payer, OUs, and the cost-category overlay

```mermaid
flowchart TB
  MGMT["Management account<br/>PAYER · no workloads · SCP-exempt but locked down"]
  MGMT --> ROOT["Organization root"]
  ROOT --> OUR["OU bu-retail"]
  ROOT --> OUT["OU bu-treasury"]
  ROOT --> OUM["OU bu-markets"]
  ROOT --> OUS["OU bu-platform-shared"]
  OUR --> A1["cards-aws-prod"]
  OUR --> A2["cards-aws-dev"]
  OUR --> A3["digital-aws-prod"]
  OUT --> A4["liq-aws-prod"]
  OUM --> A5["risk-aws-sbx"]
  OUS --> A6["net-hub-aws"]
  OUS --> A7["sec-tooling-aws"]
  MGMT -.->|"Cost Category 'BusinessUnit'<br/>LINKED_ACCOUNT rules"| CC(("Cost<br/>Category"))
  CC -.-> A1 & A4 & A5
  MGMT -.->|"Savings Plans / RI sharing"| SP["Org-wide commitment pool"]
  SP -.-> A1 & A3 & A4
  MGMT -.->|"Budgets + Anomaly Detection"| CTRL["Cost guardrails"]
  style MGMT fill:#7c2d12,color:#fff
  style CC fill:#fde68a,stroke:#b45309
```

---

## 4. Azure: the billing tree and the management-group tree are different trees

```mermaid
flowchart TB
  subgraph BILL["BILLING PLANE (MCA)"]
    BA["Billing account"] --> BP1["Billing profile: Retail<br/>(own invoice, own PO, own payment)"]
    BA --> BP2["Billing profile: Treasury"]
    BP1 --> IS1["Invoice section: Cards"]
    BP1 --> IS2["Invoice section: Digital"]
    BP2 --> IS3["Invoice section: Liquidity"]
  end
  subgraph GOV["GOVERNANCE PLANE"]
    TR["Tenant root group"] --> MG1["MG bu-retail"]
    TR --> MG2["MG bu-treasury"]
    TR --> MG3["MG platform-shared"]
  end
  S1["cards-az-prod"]
  S2["liq-az-prod"]
  S3["net-hub-az"]
  IS1 ==>|"billed to"| S1
  IS3 ==>|"billed to"| S2
  BP1 ==>|"billed to"| S3
  MG1 -.->|"policy, RBAC, budget"| S1
  MG2 -.->|"policy, RBAC, budget"| S2
  MG3 -.->|"policy, RBAC"| S3
  NOTE["EA variant: Enrollment → Departments → Enrollment accounts → Subscriptions.<br/>Same principle: billing scope ≠ management group."]
  BILL --- NOTE
  style NOTE fill:#f3f4f6,stroke:#9ca3af,color:#111
```

---

## 5. GCP: one billing account, many projects, folders for governance

```mermaid
flowchart TB
  ORG["Organization"] --> F1["Folder bu-retail"]
  ORG --> F2["Folder bu-markets"]
  ORG --> F3["Folder platform-shared"]
  F1 --> P1["digital-prod-482913"]
  F1 --> P2["digital-dev-482914"]
  F2 --> P3["risk-prod-771200"]
  F3 --> P4["obs-shared-110022"]
  BA["Cloud Billing account<br/>(payments profile + invoicing)"]
  P1 ==> BA
  P2 ==> BA
  P3 ==> BA
  P4 ==> BA
  BA --> EXP[("BigQuery billing export<br/>standard + detailed + pricing")]
  BA --> BUD["Budgets scoped by folder / project / label"]
  BA -.-> SUB["Billing sub-accounts<br/>(resellers / chargeback accounts)"]
  F1 -.-> LBL["Labels: cost_center, product, env<br/>(enforced by org policy + CI)"]
```

---

## 6. Cross-cloud vocabulary map (the "Rosetta stone")

```mermaid
mindmap
  root((Cost hierarchy<br/>vocabulary))
    Who is invoiced
      AWS
        Management account
        Consolidated billing family
        Billing Conductor billing group
      Azure
        MCA billing account
        Billing profile
        Invoice section
        EA enrollment and department
      GCP
        Cloud Billing account
        Billing sub-account
    Who governs
      AWS
        Organization
        OU
        SCP
      Azure
        Management group
        Azure Policy
      GCP
        Organization
        Folder
        Org Policy
    Where spend lands
      AWS Account
      Azure Subscription and resource group
      GCP Project
    How we attribute
      Tags and Cost Categories
      Tags and Cost Mgmt rules
      Labels and BigQuery views
```

---

## 7. Cost data pipeline (sequence)

```mermaid
sequenceDiagram
  autonumber
  participant Cloud as AWS / Azure / GCP
  participant Raw as Raw export bucket
  participant Norm as FOCUS normalizer
  participant XW as Crosswalk (hierarchy.json)
  participant Eng as Allocation engine
  participant Fin as Finance (ERP/GL)
  Cloud->>Raw: Daily export (CUR 2.0, Cost Mgmt export, BQ export)
  Raw->>Norm: New partition arrives
  Norm->>Norm: Map to FOCUS columns, currency, tag keys
  Norm->>Eng: Normalized rows
  Eng->>XW: Resolve (provider, sub_account) → node
  XW-->>Eng: Node, BU, product, cost center
  alt account not in crosswalk
    Eng->>Eng: Route to 'unallocated' pool + raise governance finding
  else mapped
    Eng->>Eng: Direct attribution or shared-pool accrual
  end
  Eng->>Eng: Run pool rules, assert Σ loaded = Σ billed
  Eng->>Fin: Monthly journal (BU x pool lines)
  Fin-->>Eng: Accepted / rejected with reason
```

---

## 8. Shared-cost allocation waterfall

```mermaid
flowchart LR
  BILL["Total bill<br/>$393,111.52"] --> D["Direct spend<br/>mapped to BU leaves"]
  BILL --> POOLS["Shared pools"]
  POOLS --> N["network<br/>proportional to direct spend"]
  POOLS --> S["security<br/>even split"]
  POOLS --> O["observability<br/>driver: 50 / 20 / 30"]
  POOLS --> SU["support<br/>proportional"]
  POOLS --> U["unallocated<br/>proportional + RED FLAG"]
  D --> R["Retail Banking"]
  D --> T["Treasury"]
  D --> M["Capital Markets"]
  N --> R & T & M
  S --> R & T & M
  O --> R & T & M
  SU --> R & T & M
  U --> R & T & M
  R & T & M --> FL["Fully-loaded cost per BU"]
  style U fill:#fecaca,stroke:#b91c1c
  style FL fill:#bbf7d0,stroke:#15803d
```

---

## 9. The conservation ledger (invariants that finance can audit)

```mermaid
flowchart TB
  I1["INV-1  Σ billed (cloud invoices) = Σ rows ingested"]
  I2["INV-2  Σ ingested = Σ direct + Σ pools"]
  I3["INV-3  Σ allocated(pool p) = billed(pool p), to the cent"]
  I4["INV-4  Σ fully-loaded = Σ billed + 0.00"]
  I5["INV-5  unmapped spend ≤ threshold (default 2%)"]
  I1 --> I2 --> I3 --> I4 --> I5
  I3 -.->|"largest-remainder rounding"| SC["split_cents()"]
  I4 -->|"fails"| STOP["Block the journal, page FinOps"]
  I5 -->|"fails"| GAP["Open governance ticket per orphan account"]
  style STOP fill:#fecaca,stroke:#b91c1c
  style GAP fill:#fde68a,stroke:#b45309
```

---

## 10. Account lifecycle with cost gates (state machine)

```mermaid
stateDiagram-v2
  [*] --> Requested
  Requested --> Rejected: no owner or cost center
  Requested --> Vended: crosswalk entry merged (PR + CI)
  Vended --> Tagged: baseline policies applied
  Tagged --> Active: budget attached
  Active --> Warning: forecast over 80%
  Warning --> Active: owner acts
  Warning --> Breached: actual over 100%
  Breached --> Throttled: non-prod only, deny new spend
  Throttled --> Active: budget increase approved
  Active --> Dormant: no spend 60 days
  Dormant --> Closed: owner confirms
  Closed --> [*]
  Rejected --> [*]
```

---

## 11. Monthly close and chargeback (sequence)

```mermaid
sequenceDiagram
  autonumber
  participant FA as FinOps analyst
  participant Eng as Allocation engine
  participant PO as Product owner
  participant BU as BU finance lead
  participant GL as General ledger
  FA->>Eng: Run month-end (day +3 after cloud invoices)
  Eng-->>FA: Showback report + conservation PASS/FAIL
  FA->>PO: Anomalies and unmapped spend for review
  PO-->>FA: Confirm or remap accounts
  FA->>BU: Fully-loaded statement per BU
  BU-->>FA: Approve / dispute (5 business days)
  FA->>GL: Post journal (debit BU cost center, credit IT recharge)
  GL-->>FA: Posted
  FA->>FA: Lock the period, snapshot hierarchy + rules (immutable)
```

---

## 12. Decision tree: where does a new workload go?

```mermaid
flowchart TD
  Q1{"Different legal entity,<br/>invoice, or payment terms?"}
  Q1 -->|yes| A1["Separate billing profile / billing account"]
  Q1 -->|no| Q2{"Different regulator or data class<br/>(PCI, CUI, sovereign)?"}
  Q2 -->|yes| A2["Separate OU / MG / folder + dedicated accounts"]
  Q2 -->|no| Q3{"Different owner who must<br/>see their own bill?"}
  Q3 -->|yes| A3["Separate account / subscription / project<br/>under the product node"]
  Q3 -->|no| Q4{"Different environment<br/>(prod vs non-prod)?"}
  Q4 -->|yes| A4["Separate account; non-prod gets hard budget"]
  Q4 -->|no| A5["Same account; separate by tag or label"]
  A1 & A2 & A3 & A4 & A5 --> Q5["Add crosswalk entry in hierarchy.json → CI validates"]
```

---

## 13. Data model (FOCUS-aligned ER diagram)

```mermaid
erDiagram
  ORG ||--o{ BUSINESS_UNIT : contains
  BUSINESS_UNIT ||--o{ PRODUCT : owns
  PRODUCT ||--o{ ACCOUNT : "runs in"
  ACCOUNT ||--o{ CHARGE : incurs
  BUSINESS_UNIT ||--o{ POOL_RULE : "receives via"
  POOL_RULE }o--|| SHARED_POOL : "distributes"
  ACCOUNT }o--o| SHARED_POOL : "feeds (shared accounts)"
  CHARGE ||--o{ ALLOCATION_LINE : "produces"
  ALLOCATION_LINE }o--|| BUSINESS_UNIT : "charged to"
  ORG { string id PK }
  BUSINESS_UNIT { string id PK string owner string cost_center }
  PRODUCT { string id PK string owner string cost_center }
  ACCOUNT { string cloud string account_id PK string env int budget_monthly }
  CHARGE { date ChargePeriodStart string ServiceName decimal BilledCost string ChargeCategory }
  SHARED_POOL { string pool PK }
  POOL_RULE { string method json driver }
  ALLOCATION_LINE { string pool int cents }
```

---

## 14. Guardrail control loops

```mermaid
flowchart LR
  subgraph PREVENT["Prevent"]
    P1["Org policy / SCP / Azure Policy:<br/>require owner + cost-center tags"]
    P2["Account vending only via PR"]
  end
  subgraph DETECT["Detect"]
    D1["Budgets 80% forecast / 100% actual"]
    D2["Anomaly detection daily"]
    D3["Unmapped-spend scan"]
  end
  subgraph RESPOND["Respond"]
    R1["Notify product owner"]
    R2["Auto-throttle non-prod"]
    R3["Escalate to BU finance"]
  end
  subgraph LEARN["Learn"]
    L1["Monthly review: forecast vs actual"]
    L2["Update pool drivers"]
  end
  PREVENT --> DETECT --> RESPOND --> LEARN --> PREVENT
```

---

## 15. Failure modes and blast radius

```mermaid
flowchart TB
  F1["Payer / billing account compromised"] -->|"blast radius: ENTIRE ORG"| C1["Mitigate: no workloads, hardware MFA,<br/>break-glass vault, SCP deny-lists, alerts on any login"]
  F2["Account placed under wrong BU"] -->|"blast radius: one BU's P&L"| C2["Mitigate: crosswalk in Git, CODEOWNERS = BU finance"]
  F3["Tag drift"] -->|"blast radius: attribution accuracy"| C3["Mitigate: structural attribution (account) first, tags second"]
  F4["Commitment pool shared without rules"] -->|"blast radius: inter-BU disputes"| C4["Mitigate: documented benefit-distribution policy"]
  F5["Reorg"] -->|"blast radius: history rewrite"| C5["Mitigate: effective-dated crosswalk, snapshot per closed period"]
  F6["Single export pipeline fails"] -->|"blast radius: blind month-end"| C6["Mitigate: invoice-level reconciliation as independent check"]
```

---

## 16. Rollout plan

```mermaid
gantt
  title 24-week rollout
  dateFormat  YYYY-MM-DD
  axisFormat  %b %d
  section Foundation
  Contract and billing-plane review     :a1, 2027-01-04, 14d
  Crosswalk v1 (all accounts mapped)    :a2, after a1, 21d
  section Controls
  Tag and label policy enforcement      :b1, after a2, 21d
  Budgets and anomaly detection         :b2, after a2, 14d
  section Engine
  FOCUS normalization pipelines         :c1, after a1, 35d
  Allocation engine and invariants      :c2, after c1, 21d
  section Finance
  Parallel run (shadow close)           :d1, after c2, 28d
  First chargeback journal              :milestone, d2, after d1, 0d
  section Maturity
  Commitment-pool policy                :e1, after d1, 21d
  Unit economics per product            :e2, after e1, 28d
```
