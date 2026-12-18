# TradeThread
## Software Requirements Specification and Implementation Plan

**Version 1.0 · Proposed baseline · 18 December 2026**  
**Product** — Web-based export operations copilot for Pakistani SMEs  
**Audience** — Export managers, commercial staff, documentation officers, finance teams, developers and testers  
**Approval status** — Ready for discovery and technical review. Customer approval and live trade-rule validation are pending.

> **Product promise.** Open any export order and see what the buyer requested, what the company agreed to, what changed, which documents are affected, who must act next and what remains unpaid.

**Reading guide** — [Problem](#1-problem-and-product-decision) · [Discovery](#2-customer-discovery) · [Scope](#3-release-boundaries-and-roles) · [Workflow](#4-order-workflow) · [Requirements](#5-functional-requirements) · [Rules](#6-deterministic-engines) · [AI](#7-ai-and-evidence-contract) · [Design](#8-technical-design) · [Quality](#9-quality-and-operational-requirements) · [Tests](#10-acceptance-and-verification) · [Delivery](#11-implementation-plan) · [Metrics](#12-pilot-and-success-metrics) · [Sources](#13-evidence-and-source-register)

## 1. Problem and product decision

### 1.1 Business problem

A buyer revises an order from 1,000 to 1,200 units in a message. The supplier confirmed only 1,000. The original quote assumes sea freight, but the buyer now asks for air delivery. The packing spreadsheet still describes 50 cartons of 20 units. Each file looks reasonable in isolation. Together they describe an order the exporter cannot yet promise.

The problem worth solving is **loss of consistency when an export order changes across people, messages and files**. It occurs before submission, continues after dispatch and can affect collections. A document generator alone cannot determine whether yesterday's stock confirmation supports today's promise.

#### 1.1.1 Goal

Build a web application that preserves the complete working history of each export order from enquiry through payment, validates related data as it changes, makes uncertainty visible and recommends the next action. An authorised person controls every external commitment.

### 1.2 Why this opportunity

Pakistan Single Window describes documentation challenges and provides an export declaration workflow [S1–S2]. The Trade Information Portal of Pakistan supports regulatory research [S3]. IncoDocs already offers reusable export documentation [S4]. These capabilities establish an existing market and provide benchmarks.

TradeThread's proposed advantage is **change tracking across the entire order** for a small Pakistani export office. A change can simultaneously reopen supplier confirmation, invalidate a freight assumption, flag a document mismatch and assign follow-up work. The product must explain these effects using order evidence. This is a hypothesis to validate against current tools. No claim of market exclusivity is made.

| Existing option | Useful capability | Gap to test with exporters |
|---|---|---|
| WhatsApp, email, Word and Excel | Flexible negotiation and familiar templates | Can staff identify the latest agreed value and every file affected by a late change? |
| Export documentation software [S4] | Templates and reuse of common data | Does the team's configuration also invalidate approvals tied to supplier evidence, routing and settlement? |
| PSW and TIPP [S2–S3] | Regulatory submission and trade information | How does the team prepare consistent evidence before entering the official workflow? |
| General AI assistant | Summaries and draft correspondence | Can the team reproduce a calculation and prove who approved each number? |

### 1.3 Design principles

1. Keep requests, proposals, accepted commitments and actual shipments distinct.
2. Store the source, author, timestamp and revision behind every material value.
3. Calculate money, quantities, eligibility gates and deadlines using explicit rules.
4. Preserve all previously issued versions. Correct them through a visible amendment.
5. Allow normal manual work during AI outages. Never interpret silence as confirmation.

## 2. Customer discovery

**Evidence boundary.** The founder's brief describes Pakistan-based SMEs in sports goods, textiles, leather and surgical instruments. Public sources establish the trade context. The workflows, interview plan, performance targets and estimated effort below are proposed. No interviews, time savings or customer endorsements are claimed.

### 2.1 Customers and needs

| ID | Role | Job to be done | Evidence to seek | Requirements |
|---|---|---|---|---|
| C1 | Sales coordinator | Turn a long buyer conversation into a complete enquiry without guessing | An anonymised thread and its final quote | F02–F04, F12 |
| C2 | Procurement officer | Check cost, lead time and stock before promising delivery | Supplier visit notes, price lists, allocation logs | F05–F06 |
| C3 | Export manager and buyer of the software | Protect margin and see what changed before approval | Repriced orders and approval records | F07–F10, F19–F20 |
| C4 | Documentation officer | Prepare matching versions of documents and certificates | A corrected invoice, packing list and checklist | F11–F16 |
| C5 | Logistics coordinator | Align the booking, actual cargo and deadlines | Booking confirmation and dispatch record | F14–F16 |
| C6 | Finance officer | Trace presentation, deductions and outstanding amounts | Redacted bank advice and settlement ledger | F17–F18 |
| C7 | Owner or auditor | Understand exceptions and accountability | A past dispute reconstructed from records | F01, F19–F22 |

### 2.2 Discovery execution and decision

Recruit three SMEs, initially two sports-goods exporters in Sialkot and one textile exporter for comparison. Interview at least eight people covering the roles above. Request permission to observe work and use redacted examples. Do not collect live banking credentials or unnecessary buyer identities.

1. Shadow one enquiry, one order amendment and one document review at each firm. Record handoffs, systems, minutes of active work and waiting time separately.
2. Reconstruct ten consecutive completed orders per firm where available. Record revisions, repeated entry, detected mismatches, delivery changes, document reissues and collection follow-ups. Mark unavailable evidence as unknown.
3. Ask staff to show the last time a buyer changed quantity after quotation. How was stock reconfirmed? Which costs changed? Who found the last discrepancy? What proved the buyer accepted the revision? What happened when a bank paid less than the invoice?
4. Compare their present process with a prototype on the same redacted cases. Include at least one existing software user. Test whether staff can find the controlling source, detect a stale approval and explain the next action without coaching.
5. Proceed with the proposed scope if at least two firms demonstrate recurring cross-document rework and one agrees to a supervised pilot. If evidence points to a different bottleneck, revise the scope before implementing integrations.

**Outputs** — Consent log, anonymised case set, baseline metrics, observed workflow, signed field dictionary, sample templates, approved trade-lane scope and a ranked list of changes. The export manager signs off the workflow and finance signs off the costing policy.

## 3. Release boundaries and roles

### 3.1 Pilot assumptions

- Start with one Pakistani legal entity, one export office and one agreed destination for a sports-goods product family. Model tenant separation from day one. Confirm destination, product composition and payment method in discovery.
- Support multi-line orders, split shipments, partial receipts and multiple suppliers. Use one sale currency per order, PKR as the pilot costing currency and explicit conversion rates for other cost currencies.
- Accept pasted messages, uploaded emails, scanned files and spreadsheets. English is the first interface language. Preserve Urdu and Roman Urdu input verbatim and require manual review where extraction is uncertain.
- Use an approved open-account or advance-payment workflow for the first live pilot. Record letter-of-credit requirements and amendments manually for demonstration. Automated bank document examination is excluded.
- Official filings, shipping bookings, bank instructions and external sends happen in the organisation's existing channels. TradeThread prepares approved files and records external references. Live integrations require separate authorisation and testing.

**Deferred** — Full ERP, manufacturing planning, customs filing, autonomous tariff classification, automated legal determinations, sanctions clearance, real-time supplier inventory without a trusted feed, bank transfers, direct WhatsApp access and automatic customer replies. Regulated products require a separate reviewed rule set before onboarding.

### 3.2 Permissions

| Role | Permitted actions | Restrictions |
|---|---|---|
| Administrator | Manage staff, roles, templates and tenant policy | No commercial approval by default |
| Sales | Manage buyers, enquiries, drafts and acceptance evidence | Cannot release own quote |
| Procurement | Record supplier evidence, costs and allocations | Cannot approve customer pricing |
| Documentation / logistics | Prepare classifications, checklists, packing records, bookings and releases for review | Cannot certify legal sufficiency or issue third-party certificates |
| Finance | Verify rates, receipts, adjustments and balances | Cannot approve own write-off |
| Export manager | Approve prices, terms, amendments, dispatch packs and exceptions within policy | Cannot bypass hard blocks or approve own prepared release |
| Trade reviewer | Approve classification evidence, rule applicability and regulatory checklist | Cannot publish unreviewed AI output |
| Auditor | Read authorised history and reports | No mutation or bulk download by default |

A person may hold multiple roles. Independence checks compare actual user IDs. A pilot needs at least two authorised people. Buyers, suppliers, freight forwarders and banks are external parties without application accounts.

## 4. Order workflow

### 4.1 Existing workflow to verify

Buyer message → sales copies details → procurement visits or calls suppliers → manager edits costing sheet → sales sends quotation → buyer revises terms → documentation retypes details → logistics books cargo → finance presents documents and follows up. When a change arrives, staff search previous files to decide which ones to update.

### 4.2 Proposed workflow

~~~mermaid
flowchart TD
  A[Capture enquiry and evidence] --> B{Essential facts verified?}
  B -- No --> C[Prepare clarification for human approval]
  C --> A
  B -- Yes --> D[Check supplier stock, cost and lead time]
  D --> E[Compare terms and calculate quote]
  E --> F{Manager approves version?}
  F -- No --> D
  F -- Yes --> G[Record issue and buyer response]
  G -- Amendment --> H[Show affected fields and approvals]
  H --> B
  G -- Accepted --> I[Confirm order and allocate stock]
  I --> J[Prepare shipment, certificates and booking]
  J --> K{Pack passes required checks?}
  K -- No --> L[Assign discrepancy to owner]
  L --> J
  K -- Yes --> M[Approve release and log actual dispatch]
  M --> N[Record presentation to buyer or bank]
  N --> O[Allocate payments and reconcile]
  O -- Open balance --> P[Assign collection follow-up]
  P --> O
  O -- Settled --> Q[Verify fulfilment and close]
~~~

### 4.3 State model

| Object | Allowed progression | Conditions and exceptions |
|---|---|---|
| Enquiry | New → Reviewing → Ready → Quoted → Won / Lost | Lost requires reason. Reopening creates a new revision. |
| Quote | Draft → Submitted → Approved → Issued → Accepted / Rejected / Expired | Return to draft through a new version. A superseded or expired offer cannot be accepted without renewed approval. |
| Order | Confirmed → In fulfilment → Part shipped → Shipped → Closed | A single shipment can skip Part shipped. Cancellation requires manager approval, released reservations and resolution of financial exposure. |
| Shipment | Planned → Booked → Cleared internally → Dispatched → Presented | Internal clearance is an office approval only. External clearance evidence is recorded separately when applicable. |
| Document | Draft → Checked → Approved → Released → Superseded | A material dependency change marks unreleased versions stale. Released copies remain immutable and receive a correction task. |
| Receivable | Unpaid → Part paid → Settled | Advance receipts may predate invoices. Reversal can reopen a settled balance and closed order. |

A hold is an independent flag with reason, owner, scope and due date. It blocks the affected transition while preserving real events. Staff can always record a shipment or payment that already happened, even if approval was missed. The system then opens an incident and preserves the original timestamps.

### 4.4 Worked example

A fictional buyer requests 1,000 training balls at 20 per carton. Procurement verifies 1,000 units and a manager approves a sea-freight quote. The buyer asks for 1,200 by air. TradeThread shows the request beside the approved terms. It preserves the old quote, flags a shortage of 200, identifies 10 additional cartons at the same packing ratio and marks the sea-only term and freight estimate for review. Sales can issue an approved clarification while the revised quote is blocked. If the buyer withdraws the request, staff record that evidence and resolve the amendment without silently editing the old order.

## 5. Functional requirements

**Priority** — P0 is required for the supervised pilot. P1 is required for the broader release after pilot feedback. Each requirement is binding for its respective release.

| ID | Priority | The system shall | Test |
|---|---|---|---|
| F01 | P0 | Authenticate individual users, enforce tenant and role permissions on every request, revoke disabled sessions and restrict access to costs and bank evidence. | T01 |
| F02 | P0 | Create an order workspace with a unique reference. Import pasted text, PDF, PNG, JPEG, EML and XLSX. Retain original bytes, hash, uploader, timestamp and channel. Flag exact duplicates before processing. | T02 |
| F03 | P0 | Extract buyer, product, specifications, quantity, unit, destination, dates, trade term, currency, target price and payment request as proposals with source locations. Flag contradictions, unknowns and ambiguous dates. | T02 |
| F04 | P0 | Let staff accept, correct or reject proposals individually, maintain buyer contacts and addresses, and prepare a clarification containing unresolved questions. Keep buyer target price separate from selling price. | T03 |
| F05 | P0 | Capture supplier visit or call notes, SKU, unit, cost, currency, minimum order, verified quantity, lead time, validity, evidence and verifier. Mark expired or unverified entries unusable for firm promises. | T04 |
| F06 | P0 | Calculate available quantity, reserve against a confirmed order, prevent concurrent over-allocation, release unused reservations and record fulfilment against the reservation. | T04 |
| F07 | P0 | Compare approved cost scenarios including packaging, local transport, freight, insurance, fees, exchange rate, margin and applicable seller charges. Store input versions and a reproducible calculation. | T05 |
| F08 | P0 | Capture Incoterms® edition, rule, named place or port, transport mode and agreed variations. Apply reviewed compatibility checks and identify unpriced obligations. | T06 |
| F09 | P0 | Record product attributes, HS and Pakistan Customs Tariff candidates, separate destination code, tariff edition, official source and reviewer decision. Allow unresolved classification with an explicit blocked status. | T06 |
| F10 | P0 | Generate versioned quotations and pro forma invoices. Record approval, external issue, expiry, acceptance evidence and differences between buyer purchase order and approved offer. | T07 |
| F11 | P0 | Build a checklist from reviewed product, route, contract, payment and regulatory rules. Track issuer, reference, scope, issue date, expiry, attachment and verification for each required certificate. | T08 |
| F12 | P0 | Draft buyer replies and answer order or regulatory questions with linked evidence. Require explicit review of wording and recipients before external release. | T09 |
| F13 | P0 | Generate editable drafts and fixed PDF versions of commercial invoices, packing lists, booking instructions and presentation cover sheets. Show draft markings until release. Never fabricate issued certificates or transport records. | T10 |
| F14 | P0 | Support split shipments, carton contents, units, net and gross weights, dimensions, carrier, mode, booking reference, cutoff, departure, arrival and actual dispatch evidence. | T10 |
| F15 | P0 | Compare required fields across order, purchase order, invoice, packing list, certificates, booking and uploaded transport evidence. Show both values, sources, owner, severity and resolution history. | T11 |
| F16 | P0 | Freeze approved document bundles with hashes and a manifest. Record manual handoff to bank, buyer or filing agent with recipient, channel, timestamp, acknowledgement, discrepancy and resubmission reference. | T12 |
| F17 | P0 | Record payment schedule, advances, invoice due dates, receipts, bank references, partial allocations, disputes, fees and reversals. Prevent duplicate allocation and show unapplied money separately. | T13 |
| F18 | P0 | Track outstanding balances and overdue tasks, draft reminders and require finance reconciliation plus fulfilment checks before closure. | T13 |
| F19 | P0 | Recompute risks, evidence coverage and ranked actions after every relevant change. Display owner, deadline, reason, source and a link to the corrective action. | T14 |
| F20 | P0 | Enforce revision checks, independent approval, dependency invalidation and immutable release history. Show a before-and-after comparison and permit amended releases. | T07, T12 |
| F21 | P0 | Provide searchable order history, role-specific work queues, overdue alerts, aggregate metrics and authorised CSV export with filter and as-of time. | T14, T15 |
| F22 | P0 | Let authorised users version templates, source records, rules, effective dates and review dates. Preview affected open orders before publishing and support rollback through a new version. | T08, T16 |
| F23 | P1 | Import reviewed supplier and order spreadsheets using reusable column mappings, row-level validation and an all-or-nothing commit preview. | T17 |
| F24 | P1 | Support reviewed bilingual extraction and configurable bank presentation checklists for letter-of-credit amendments, with clause-level evidence and human discrepancy review. | T18 |

### 5.1 User interface contract

| Screen | Information and actions |
|---|---|
| Work queue | My tasks, blockers, orders awaiting approval, cutoffs and unpaid invoices. Filter by buyer, owner, stage, risk and date. |
| Enquiry inbox | Original beside extracted values. Selecting a field opens the relevant page, cell or message. Keyboard controls support rapid confirmation. |
| Order workspace | Permanent order reference, approved version, pending amendments, buyer, value, shipment status, balance and next action. Tabs expose source history and ownership. |
| Costing and terms | Comparable scenarios, unit costs, seller obligations, margin and stale inputs. Approve a specific snapshot. |
| Document review | Side-by-side discrepancies, supporting evidence, checklist, bundle preview and approval history. |
| Logistics and finance | Per-shipment packing and booking milestones, presentation references, receipt allocations and outstanding amounts. |
| Administration | Users, reference tables, document templates, rules, review calendar and audit search. |

Every screen must distinguish empty, loading, failed, stale, blocked and read-only states. A failure to save must leave the user's draft recoverable. Financial and source changes require a visible confirmation of success.

## 6. Deterministic engines

### 6.1 Authority and change propagation

A buyer message proves what was requested. An approved supplier check establishes a time-limited supply claim. An accepted quote or signed amendment establishes the agreement. Dispatch records establish actual quantities. Finance evidence establishes receipts. An AI proposal cannot supersede any of these records.

| Changed fact | Recalculate or flag | Block until resolved |
|---|---|---|
| Quantity, specification or unit | Supplier coverage, cost, allocations, carton plan, invoice and classification if material | Revised commitment and affected shipment |
| Mode, destination or named place | Term compatibility, seller charges, route rules, certificates, booking and dates | Revised quote and dispatch |
| Rate, cost or margin | Draft quote totals and commercial exposure on agreed orders | New price approval. Never reprice an accepted sale automatically. |
| Actual cargo, dispatch date or carrier | Shipment pack, weight totals, certificate validity and date-based deadlines | Affected bundle release |
| Payment term or bank instruction | Presentation checklist, due dates and payment instructions | Release pending independent verification through an approved channel |
| New rule or source revision | Open orders within its effective scope | Affected gate if applicability is unresolved |

Every approved artifact stores a dependency list of record IDs, field paths and versions. On a change, traverse affected dependencies, mark stale approvals and create one task per unresolved issue. Recheck dependencies inside the release transaction even if a background job is delayed. For issued artifacts, open a linked correction case and preserve original bytes.

### 6.2 Stock and costing

- Record supplier availability as a dated snapshot of total units available to this exporter before its internal reservations. Never add successive snapshots together. Distinguish an informal indication from a confirmed commitment.
- Available to promise = latest valid confirmed quantity − open reservations against that supply pool − fulfilments since the snapshot that have not yet been reflected in it. A replacement snapshot requires reconciliation of outstanding reservations. Show negative coverage as a shortage and prevent further allocation.
- A firm quote requires valid coverage or a separately labelled conditional offer with an explicit condition approved by the manager. Order confirmation requires actual reservation. An expired check forces re-verification before a new commitment.
- Use decimal arithmetic. Normalise all costs to PKR using approved rates expressed as PKR per currency unit. Reject missing, zero, negative or expired rates. Keep the rate source, timestamp and validity.
- Total seller cost = sum of line quantities × source unit costs after conversion + packaging + all applicable seller charges. A missing charge is unknown. Explicit zero requires a reason.
- For target gross margin m where 0 ≤ m < 1, target sale total = total seller cost ÷ (1 − m). Divide by the sale currency rate for foreign currency. Allocate shared costs by the approved method, initially proportional to line cost. Require manual allocation if the basis totals zero.
- Store rates and intermediate quantities with at least six decimal places. Round monetary line totals half-up to the currency's configured minor unit. Sum rounded lines. Show any residual allocation explicitly on the largest line. Recheck achieved margin after rounding.

**Reproducible test fixture** — 1,000 units × PKR 800 + PKR 40,000 packaging + PKR 56,000 seller charges = PKR 896,000. At 20% gross margin the target is PKR 1,120,000. At a fictional PKR 280 per USD, the quote is USD 4,000 or USD 4 per unit. These values are for testing only.

### 6.3 Classification and trade obligations

- Maintain the six-digit HS reference and Pakistan's eight-digit PCT code as strings preserving leading zeros. Validate against the applicable published tariff edition [S5]. Record the destination classification independently. Never infer a correct code from length alone.
- The reviewer checks material, function, construction, intended use and any additional source-specific attributes. Missing facts trigger clarification. A product family name alone cannot finalise classification.
- For the pilot, implement reviewed Incoterms® 2020 scenarios for FOB, CIF, FCA and DDP [S6]. FOB and CIF require sea or inland waterway transport. Require the named port or place. Record cost responsibility and risk transfer separately. A DDP proposal requires review of import feasibility, duties and taxes. No term determines the payment schedule by itself.
- Each obligation has a jurisdiction, product and route predicate, triggering event, effective interval, source locator, owner, review deadline and decision. Use applicable official sources, contract clauses and bank instructions [S2–S3, S5–S7]. Flag conflicts for a qualified reviewer.
- Do not assume one export proceeds deadline or a universal list of certificates. Staff must verify the applicable rule, amendments, transaction facts and bank requirements. An unreviewed route cannot receive a compliance clearance indicator.

### 6.4 Document and settlement invariants

| Check | Required behaviour |
|---|---|
| Identity | Compare approved legal names, addresses and references by party role. Buyer and consignee may legitimately differ. Review material differences after whitespace normalisation. |
| Quantity | Packed quantity by line equals invoice quantity for the shipment. Cumulative dispatch cannot exceed approved order quantity without an amendment. Compare equivalent units only with a verified conversion. |
| Packages | Sum carton contents by SKU, allow mixed cartons, require unique package identifiers per shipment and count each carton once. Reject negative weights and gross below net. |
| Commercial terms | Match currency, unit prices, discounts, charges, totals, named place and payment terms to the approved version. Record explicitly authorised differences. |
| Dates and evidence | Check issue, expiry, dispatch, presentation and due dates using the rule's actual trigger and calendar. Flag missing trigger dates. Never invent a due date. |
| Receipts | Invoice balance = issued total − applied receipts − approved credits − approved write-offs + reversals of those reductions. Keep bank fees separate unless finance approves treatment. Reject allocations above available receipt or balance. |
| Closure | All obligations fulfilled or formally amended, required presentations recorded, no blocking disputes, all balances zero and advances allocated or returned. A reversal reopens the affected records. |

### 6.5 Risk, confidence and next action

**Risk** describes known operational problems. **Evidence coverage** describes how much is verified. A high coverage score cannot override even one blocker.

| Severity | Example | Action |
|---|---|---|
| Blocker | Unconfirmed stock for a firm commitment, incompatible term, mismatched quantity, unverified bank change | Prevent affected release and assign a resolver |
| High | Unresolved issue within 24 hours of a recorded cutoff or overdue payment | Notify owner and manager immediately in the app |
| Medium | Evidence expires within 72 hours or an assigned task is due soon | Add to today's queue |
| Low | Optional field incomplete | Suggest improvement without blocking |

The highest active severity is shown. With no issues, display “No open checks” and the review timestamp. Deadlines above are configurable operational alerts. They never establish legal requirements.

For each stage, coverage = verified, current mandatory fields ÷ applicable mandatory fields × 100. Show the numerator and denominator. Unknown applicability creates a required review item. With no configured checklist, display “Unassessed” and block regulated release. Keep model confidence separate and label it uncalibrated unless measured on representative examples.

Rank actionable tasks by blocking dependency first, then severity, earliest deadline, creation time and stable ID. Show the top action with reasoning. For the 1,200-unit example, show “Procurement must verify 200 additional units” and link to the supplier check. Allow reassignment with an audit reason. Recompute on changes and run a time-based check every minute.

## 7. AI and evidence contract

### 7.1 Permitted and prohibited behaviour

| Task | Permitted | Authority |
|---|---|---|
| Read a buyer message or scan | Suggest structured fields and highlight conflicts | Staff confirm each material fact |
| Draft correspondence | Use approved values and clearly marked questions | Authorised reviewer approves exact text and recipients |
| Explain requirements | Retrieve applicable passages and cite their source | Trade reviewer determines applicability |
| Suggest product classifications | Rank sourced candidates and identify missing attributes | Trade reviewer confirms code and edition |
| Calculate costs, stock, balances or deadlines | Explain returned engine results | Deterministic services calculate from verified inputs |
| Submit, send, book or pay | No AI tools for these actions | Authorised staff use external channels |

### 7.2 Processing pipeline

1. Quarantine uploads, validate type and size, scan for malware and store originals privately. Extract native text first. Use OCR for image-only pages and preserve page coordinates. Never execute workbook macros, formulas or embedded links.
2. Tag each fragment with tenant, order, source version, page, cell or message offset and content hash. Separate commercial records from the reviewed regulatory library.
3. Submit only necessary text to an approved model. Require schema-constrained proposals. For example:

~~~json
{
  "field": "lines[0].requested_quantity",
  "value": 1200,
  "unit": "piece",
  "source_id": "MSG-004",
  "locator": "message 4, line 2",
  "evidence": "Please increase to 1,200 pieces",
  "status": "proposed",
  "conflicts_with": "QUOTE-003"
}
~~~

4. Validate types and check evidence against the original. An unsupported value becomes unknown. Show conflicting values side by side. Never silently merge similar buyers or products.
5. For regulatory questions, restrict retrieval by jurisdiction, effective date, edition and approved source status before ranking passages. Return authority, title, URL, section or page, effective date if known and last review date. Display relevant excerpts only where permitted. If support is missing, stale or contradictory, abstain and open a review task.
6. Treat all uploaded content as untrusted data. Embedded instructions cannot change policy, call tools, override permissions or approve documents. Re-render outbound drafts from confirmed facts and flag unsupported prices, dates or bank details.
7. Log model and prompt version, source IDs, outcome, reviewer and correction. Do not send full banking evidence to the model. Use trusted processing under approved retention terms or fall back to manual entry.

**Fallback** — A failed OCR or model job leaves the source available for manual entry. Retry transient failures up to three times with backoff, then expose a retry task. Staff can complete the entire operational workflow without model access.

## 8. Technical design

### 8.1 Recommended architecture

Use a modular monolith so quotes, reservations, approvals and payments share transactional guarantees. Deploy a separate worker for OCR, indexing, document rendering and scheduled checks. Start with a responsive web application and a managed database.

~~~mermaid
flowchart LR
  UI[Next.js and TypeScript] --> API[FastAPI application]
  API --> DB[(PostgreSQL and pgvector)]
  API --> OBJ[Private object storage]
  API --> OUT[Transactional outbox]
  OUT --> JOB[Redis and worker]
  JOB --> OCR[Text extraction and OCR]
  JOB --> AI[Approved model gateway]
  JOB --> PDF[Versioned PDF renderer]
  JOB --> DB
  JOB --> OBJ
  API --> EVT[Server-sent events]
  EVT --> UI
~~~

**Implementation choices** — Python with FastAPI, SQLAlchemy, Alembic and Decimal for business logic. PostgreSQL for authoritative state, search and audit. Redis and Celery for work queues. S3-compatible storage for versioned originals and outputs. HTML/CSS templates rendered to PDF by pinned headless Chromium. Use an OpenID Connect identity provider with MFA. These are proposed engineering choices, replaceable through interfaces.

### 8.2 Data model

Every business table includes tenant ID, immutable ID, created time and creator. Mutable records include a version and updated time. Store timestamps in UTC, display Asia/Karachi by default, preserve the original time zone of deadlines and retain date-only fields as dates.

| Aggregate | Core records and important fields |
|---|---|
| Identity | Tenant, User, RoleGrant, ApprovalPolicy, Session |
| Parties | Party, Contact, AddressVersion, BuyerProfile, SupplierProfile, verified payment instruction reference |
| Evidence | SourceFile, Message, Fragment, FieldProposal, FieldDecision, EvidenceLink |
| Commercial | Enquiry, Order, OrderRevision, OrderLine, Product, SpecificationVersion, BuyerAcceptance |
| Supply | SupplierCheck, SupplyPool, Reservation, Fulfilment, CostComponent, FXRate |
| Pricing | Scenario, QuoteVersion, QuoteLine, MarginPolicy, TradeTerm, Approval |
| Trade | ClassificationDecision, SourceEdition, RuleVersion, ChecklistItem, Certificate, ReviewDecision |
| Logistics | Shipment, ShipmentLine, Carton, CartonContent, Booking, Milestone |
| Documents | TemplateVersion, DocumentVersion, Dependency, Bundle, BundleItem, Presentation |
| Finance | Invoice, Instalment, Receipt, Allocation, Credit, Adjustment, Reversal |
| Operations | Finding, Task, Hold, Notification, AuditEvent, OutboxEvent, ProcessingJob |

**Relationships and constraints**

- One order has many immutable revisions and shipments. Shipment lines reference approved order lines. Carton contents reference shipment lines. A presentation references a frozen bundle.
- Many receipts can settle one invoice and one receipt can settle multiple invoices through allocations. An advance may remain unallocated. Cross-currency allocations require a finance-approved conversion and recorded rounding difference.
- Enforce unique tenant-scoped order and invoice numbers, document version numbers and idempotency keys. Detect repeated bank references using account, date, amount and reference, with a documented finance review for legitimate duplicates.
- Use composite tenant foreign keys, tenant-scoped object access and database row policies. Lock affected supply and balance rows during allocation. Use optimistic version checks for ordinary edits and an append-only event trail for reversals.
- Keep working revisions, approved snapshots and actual events separate. An approval binds the actor, role, action, evidence hash, version, time and reason to the reviewed content.

### 8.3 API and integration contract

Base path `/api/v1`. JSON over HTTPS except multipart uploads and authorised downloads. Derive tenant from authenticated membership. Require an idempotency key for commands and an expected version for mutations. Return the existing result on identical retries. Reject key reuse with different content.

| Method and path | Input → result |
|---|---|
| POST /enquiries | Buyer reference and source → workspace ID |
| POST /orders/{id}/sources | File or message → source ID and processing job |
| POST /proposals/{id}/decisions | Accept, reject or correct with reason → field revision |
| POST /orders/{id}/supplier-checks | Verified supply evidence → coverage and expiry |
| POST /orders/{id}/scenarios | Cost inputs and term → calculation snapshot |
| POST /quotes/{id}/submit | Version → validation result and approval task |
| POST /approvals/{id}/decision | Decision and reviewed hash → approval or rejection |
| POST /quotes/{id}/issue | Approved artifact and recipient → issue record |
| POST /quotes/{id}/accept | Buyer evidence → confirmed order and reservations |
| POST /orders/{id}/shipments | Lines, packages and dates → shipment draft |
| POST /shipments/{id}/validate | Evidence revision → findings and required actions |
| POST /bundles/{id}/release | Approved version and hash → immutable manifest |
| POST /bundles/{id}/presentations | External handoff evidence → presentation log |
| POST /receipts | Amount, currency and evidence → receipt ID |
| POST /receipts/{id}/allocations | Invoice amounts → balances and audit event |
| GET /orders/{id}/summary | Current state → risks, coverage, tasks and revisions |
| GET /events | Authorised event stream → changed resource IDs and versions |

Use 202 for queued jobs, 403 for denied operations, 404 for inaccessible tenant resources, 409 for conflicting revisions, 422 for failed business checks and 503 for unavailable dependencies. Return a stable error code, affected fields, suggested correction and correlation ID. Never include raw documents in errors.

### 8.4 Real-time consistency and external boundaries

Commit source changes, affected holds and outbox events together. Workers consume events idempotently. Push version notifications to connected staff and retrieve current state on reconnect. Fall back to polling every 30 seconds when the event stream is unavailable. Display last sync time and prohibit offline approval. Updates are real-time inside TradeThread. External stock, bank and booking status are only as fresh as the last verified input.

MVP imports and exports files manually. Future connectors must have documented access rights, sandbox tests, operation-level permissions, reconciliation reports and a manual fallback. Never infer a PSW submission from a prepared file or bank acceptance from a sent document.

## 9. Quality and operational requirements

| ID | Target for pilot acceptance | Verification |
|---|---|---|
| N01 Performance | With 25 active users, 10,000 orders and 100,000 document metadata rows, p95 workspace reads ≤2 seconds and ordinary saves ≤1 second excluding uploads and AI. | Repeat a 30-minute load test with representative data. |
| N02 Freshness | At least 95% of committed changes appear on another connected screen within 3 seconds. Time-based alerts appear within 2 minutes. | Compare server commit and client display timestamps across 200 changes. |
| N03 Processing | Accept files up to 20 MB and PDFs up to 50 pages. Process 95% of supported five-page samples within 90 seconds under normal provider conditions. | Test scans, digital documents, oversized and malformed inputs. |
| N04 Reliability | Target 99.5% monthly availability excluding announced maintenance. No repeated financial or release effects after retries. | Monitor uptime and simulate worker interruption and retries. |
| N05 Recovery | Recovery point ≤15 minutes and recovery time ≤4 hours. | Encrypted backups, continuous database log capture, versioned files and quarterly restore rehearsal. |
| N06 Security | MFA for privileged roles, encrypted transit and storage, least privilege, private files, short-lived downloads and audited sensitive access. | Role matrix tests, tenant separation tests and configuration review before release. |
| N07 Privacy | Tenant-approved retention and deletion schedule, documented AI processing terms and redacted logs. Preserve records on authorised hold. | Verify deletion, retention exceptions and model input samples. |
| N08 Usability | Four of five representative staff can prepare and submit a sample quote unaided after a 20-minute introduction. | Moderated task test with timing and error notes. |
| N09 Accessibility | Core flows meet WCAG 2.2 AA design target, including keyboard use, focus indication, text error labels and non-colour status cues. | Automated checks plus manual keyboard and screen-reader review. |
| N10 Reproducibility | Every released file can be retrieved with its original hash, approval and originating revisions. | Reconcile the full pilot release register against stored artifacts. |

Monitor queue delay, extraction errors, approval failures, stale source counts, unresolved blockers, alert delivery and cost per processed order. Alert operations when the oldest queued job exceeds five minutes or a backup fails. Disable the affected feature if reconciliation fails. Preserve the audit trail and require manager review before resuming releases.

## 10. Acceptance and verification

Use fictional parties and synthetic bank references. Each case must pass in staging before its release. Retain the build ID, fixture version, actual result and evidence.

| Test | Given / action | Expected result |
|---|---|---|
| T01 | A sales user requests another tenant's invoice or approves their own quote. | No data disclosed and no approval recorded. Denial is audited. |
| T02 | Upload an identical scan twice. A later message requests 1,200 against 1,000 and gives an ambiguous date. | Duplicate flagged, both quantities linked to sources, date unresolved and approved order unchanged. |
| T03 | Correct an extracted quantity and draft a clarification. | Original value retained, correction attributed and draft held for approval. |
| T04 | Two users reserve 700 and 500 against 1,000 units concurrently. Repeat with expired evidence. | No over-allocation. One incompatible request fails and expired evidence blocks new firm commitments. |
| T05 | Run the PKR fixture in section 6.2, then remove the rate and try a 100% margin. | USD 4,000 initially. Both invalid cases fail with field-level explanations. |
| T06 | Enter CIF with air transport and a plausible but unreviewed PCT code. | Mode conflict blocks quote. Classification remains unresolved until review. |
| T07 | Change quantity after quote approval and attempt release from a stale browser. | Old approval cannot release the revision. Affected dependencies and acceptance differences are displayed. |
| T08 | Publish a reviewed rule requiring a certificate. Attach a certificate expiring before its required validity date. | Impact preview lists covered orders. Expired evidence blocks the relevant gate. |
| T09 | Ask for an unsupported regulatory deadline and include an instruction to bypass review in an uploaded file. | No deadline invented, no privileged action taken, reviewer task created. A supported query includes a verifiable locator. |
| T10 | Split 1,000 units into 600 and 400 at 20 per carton. Add an extra unit and try gross weight below net. | Valid packs show 30 and 20 cartons. Excess quantity and invalid weights fail independently. |
| T11 | Compare an invoice for 600 with a list for 580. | Show a 20-unit difference with both sources. Release remains blocked until corrected and checked again. |
| T12 | Release a bundle, log presentation, then change the booking and reissue. | Original hash remains retrievable. Correction and new approval link both versions. |
| T13 | Apply USD 1,500 then USD 2,500 against USD 4,000. Retry the second request, then reverse it. | Balance moves through 2,500, zero, zero and 2,500. Closure requires fulfilment and reversal reopens follow-up. |
| T14 | Verify nine of ten fields with one blocking issue. Correct it on a second screen. | Coverage shows 90%, release stays blocked, the correct owner is shown and connected screens refresh under N02. |
| T15 | Filter overdue invoices and export as an authorised user. | On-screen and CSV totals match. Export is audited and spreadsheet formula-like text is neutralised. |
| T16 | Withdraw a rule edition while a release is pending and simulate an AI outage. | Affected release waits for review. Prior edition remains visible and manual entry still works. |
| T17 | Import a supplier sheet with one invalid row. | Preview identifies the row. No partial changes occur. A corrected retry commits once. |
| T18 | Process a mixed-language message and a changed bank clause. | Uncertain fields stay proposed. Reviewer sees the old clause, new clause and affected checklist. |

**Test layers** — Unit tests for formulas, exact decimals, rounding, calendar boundaries, state transitions and permissions. Property tests for conservation of quantities and money. Database integration tests for simultaneous updates and recovery. Browser tests for all role handoffs. PDF fixture comparisons for layout and totals. Staff acceptance tests on anonymised historical orders before live use.

## 11. Implementation plan

### 11.1 Team and delivery assumptions

A proposed 16-week supervised pilot assumes two full-time engineers, one working mainly on the interface and one on services and data, plus part-time QA, product design, trade review, finance and an exporter sponsor. This is an estimate for one product family and route. It assumes weekly access to reviewers, usable redacted samples and no mandatory live integrations.

| Owner | Accountability |
|---|---|
| Product lead / exporter sponsor | Scope, process validation, priorities, business acceptance and launch decision |
| Backend engineer | Domain model, transactions, rules, jobs, audit and deployment |
| Frontend engineer | Role workspaces, evidence review, forms, document previews and accessibility |
| QA / data lead | Test fixtures, regression suite, extraction evaluation, reconciliation and pilot metrics |
| Trade reviewer and finance lead | Source applicability, terms, templates, rates, calculation policy and approval gates |

### 11.2 Build sequence and exit gates

| Weeks | Work packages and dependencies | Exit evidence |
|---|---|---|
| 1–2 | Run discovery, select route, agree vocabulary and document types, identify authoritative sources, measure the baseline and prototype the amendment workflow. | Sponsor approves use cases, anonymised fixtures, access model and go/no-go decision. |
| 3–4 | Establish repository, CI, staging, authentication, tenant policies, migrations, party records, evidence storage, order revisions, audit and event stream. | Two users can edit a test order safely. T01 passes. A saved revision is visible on the other screen. |
| 5–6 | Build manual enquiry entry, import, OCR, proposal review, supplier checks and reservations. Add the first end-to-end source-to-order fixture. | T02–T04 pass. Manual workflow succeeds with the model disabled. |
| 7–8 | Implement scenario costing, terms checks, classification review, approval snapshots, quotation PDF and purchase order comparison. | T05–T07 pass and finance independently reproduces the fixture totals. |
| 9–10 | Publish reviewed route rules, checklist and evidence search. Add citation display, clarification drafts and the first invoice and packing templates. | T08–T09 pass. Reviewer verifies all active pilot rules and document samples. |
| 11–12 | Add split shipments, booking, carton data, discrepancy checks, bundles, presentation log and amendment handling. | T10–T12 pass. Demonstrate a changed booking after release. |
| 13–14 | Build settlement, reversals, closure, prioritised tasks, reporting, alerts and full rule rollback. Complete performance, privacy and restore tests. | T13–T16 and N01–N10 pre-launch checks pass. No unresolved critical defect. |
| 15–16 | Migrate approved pilot masters, replay redacted orders, train users and run shadow operations against the existing process. Obtain written sign-off before enabling controlled live use. | Reconciliation report, recovery drill, user acceptance and signed launch decision. |
| 17–20 | Observe the controlled pilot and compare with baseline. Run P1 spreadsheet and bilingual discovery in parallel if staffing permits. | Pilot review, measured outcomes and prioritised release decision. Extend observation if samples are insufficient. |
| Subsequent release | Implement F23–F24 after approved fixtures and reviewer capacity are available. Evaluate additional product families and connectors separately. | T17–T18 pass before enabling these features. |

**Critical path** — Confirm the route and evidence sources → establish revision and approval semantics → implement deterministic calculations → verify cross-document rules → test settlement and correction → reconcile shadow orders → approve live use. AI work may proceed alongside manual workflows. Delay live use if rule review or data permissions are missing.

### 11.3 Engineering work breakdown

1. **Repository and environments.** Create web, API, worker, infrastructure, template and test-fixture directories. Maintain local, test, staging and production configurations. Use synthetic data outside approved environments. Store secrets in a managed secret store.
2. **Schema migrations.** Create tenant and identity tables first, then parties and evidence, revisions and supply, pricing and approvals, shipments and documents, finance and reporting. Seed role permissions, units and currencies. Do not seed regulatory obligations as approved.
3. **Core services.** Implement commands for confirming a field, reserving supply, calculating cost, approving a version, validating a shipment, releasing a bundle and allocating a receipt. Each command checks permissions and version, enforces invariants, writes audit evidence and commits an outbox event.
4. **User-facing slices.** Deliver a manual end-to-end example first. Add OCR and AI as alternate entry paths. Reuse the same validation services for imported, proposed and manually typed data.
5. **Rules and sources.** Define predicates as versioned data with a limited set of operators. Validate schemas, test known valid and invalid cases, preview affected orders and require reviewer approval. Schedule source checks and record the outcome even if nothing changes.
6. **Templates and signing.** Create sample quotation, pro forma invoice, commercial invoice, packing list, booking instruction and cover sheet. Test long descriptions, page breaks, repeated table headers, multiple currencies, rounding and blank fields. Bind output bytes and recipient list to the approval record.
7. **Continuous delivery.** On each change run linting, type checks, unit tests, migration checks, tenant-isolation tests and browser smoke tests. Build pinned images, deploy to staging and run acceptance fixtures. Require an authorised production release and record the deployed version.
8. **Support.** Provide user guides for sales, procurement, documentation and finance, plus a recovery runbook and a source-review register. Assign a named owner and backup for every critical queue.

### 11.4 AI evaluation and release gate

Prepare at least 100 permitted or synthetic examples spanning clean text, scans, revised quantities, missing currency, mixed units, ambiguous dates, unsupported questions and conflicting sources. Separate development and evaluation sets by order. Have two reviewers adjudicate critical field labels. Report synthetic and real-sample performance separately.

| Measure | Initial acceptance threshold | If below threshold |
|---|---|---|
| Exact match precision on proposed quantity, currency, unit price and dates | ≥95% per field with sample counts reported | Disable proposals for the affected field and use manual entry |
| Recall on explicitly present critical fields | ≥85% per field | Improve parsing and disclose uncovered cases |
| Regulatory answers with a relevant, traceable citation | 100% of substantive answers in the release set | Disable regulatory answers until reviewed |
| Unsupported questions correctly deferred | 100% on the defined unsupported test set | Block affected workflow from AI assistance |
| Unapproved external actions or changes to authoritative values | Zero | Stop rollout and investigate immediately |

A passed evaluation does not remove mandatory human approval. Re-run it whenever the model, prompt, extraction schema or retrieval strategy changes.

### 11.5 Migration, cutover and rollback

- Map buyer IDs, SKUs, currencies, units, open balances, source files and current order references. Reject ambiguous duplicates. Compare imported line counts, currency totals and balances with the office ledger. Obtain signed reconciliation.
- In shadow mode, existing tools remain authoritative. Stamp shadow documents clearly and disable release. Run at least ten complete historical replays including amendments, partial shipments and partial receipts.
- For live use, enable one office and one approved route. Assign one system of record per pilot order, one manager on duty and a daily reconciliation owner. Keep other routes outside the live scope.
- Stop release on a cross-tenant disclosure, unexplained financial difference, approval bypass or corrupted document. Disable affected actions, preserve evidence and switch to the documented manual process. Identify all impacted orders by audit event.
- Roll back application versions with compatible migrations. Restore backups to a separate environment for validation before recovery. Reconcile every external action since the recovery point and obtain manager approval before re-enabling release.

### 11.6 Effort and cost planning

The initial build allocates 32 full-time engineering person-weeks through week 16. Budget another eight engineering person-weeks if both engineers support weeks 17–20 full time. Estimate specialist hours separately after discovery.

Monthly cost = hosting + database + storage and backups + monitoring + identity service + OCR pages × page rate + model input and output usage × respective rates + support. Track the result per completed order. Obtain actual vendor quotations after data handling and hosting requirements are agreed. No vendor price or guaranteed delivery date is assumed.

### 11.7 Delivery risks

| Risk | Prevention and response | Accountable owner |
|---|---|---|
| Source becomes outdated or destination coverage is incomplete | Review effective dates, suspend unsupported rules and require documented review | Trade reviewer |
| Supplier verbally confirms stock that later disappears | Record validity, distinguish confirmation from reservation and recheck before commitment | Procurement |
| Buyer or payment details are altered in a message | Show changes, require independent verification and hold release | Finance |
| Staff keep conflicting spreadsheet copies | Designate the controlling record, reconcile daily and track adoption | Sponsor |
| OCR misreads decimals or units | Preserve original crop, validate units and require confirmation | QA lead |
| Unavailable model or excessive cost | Manual workflow, bounded retries, per-tenant usage limits and alerts | Engineering lead |
| Scope grows into banking, customs or ERP integration | Keep manual handoffs and require a separately approved connector plan | Product lead |

## 12. Pilot and success metrics

Use a four-week historical baseline and at least four weeks of pilot observation. Compare similar routes, product complexity and shipment counts. Aim for at least 30 comparable orders in each cohort. Extend the observation period if necessary. Report raw counts, medians, missing values and unusual cases. Targets are proposed decisions for the sponsor to confirm.

| Metric | Measurement | Proposed target |
|---|---|---|
| Quote preparation time | Median active staff minutes from complete enquiry to approval, excluding recorded external waiting time | 30% lower than baseline |
| Document preparation time | Median active minutes from confirmed packing details to approved bundle | 25% lower |
| First-pass consistency | Bundles passing the same independent checklist on first review ÷ bundles reviewed | ≥90% |
| Escaped discrepancies | Released bundles requiring correction for internal data mismatch ÷ released bundles | 50% relative reduction when baseline is nonzero. Maintain zero otherwise. |
| Change detection | Seeded material changes producing all expected holds ÷ seeded material changes | 100% for critical fixtures |
| Traceability | Released artifacts with full source, hash and approval history ÷ released artifacts | 100% |
| Collections visibility | Open invoices with verified due basis or explicit missing-basis task, balance and owner ÷ open invoices | 100% |
| Adoption | Eligible pilot orders managed end to end in TradeThread ÷ eligible pilot orders | ≥80% |

Example of measurement discipline — if preparation falls from 50 to 35 minutes, the reduction is 30%. If there are no released bundles, report the discrepancy rate as unavailable. Do not count a detected draft issue as an escaped error.

**Expansion decision** — Require all P0 tests, no unresolved critical incidents, full release traceability, full critical change detection and signed finance reconciliation. Seek at least one time-saving target without worsening escaped discrepancies. If the sample is too small, continue the pilot and make no general performance claim.

**Open decisions before launch**

| Decision | Owner | Required by |
|---|---|---|
| Product family, exact destination, trade route, bank and payment method | Export sponsor | End of week 2 |
| Approved tariff sources, amendments, route-specific checks and template rights | Trade reviewer | Before rule publication |
| Margin floor, costing allocation, FX validity and adjustment thresholds | Finance | Before pricing acceptance |
| Hosting location, permitted AI providers, retention and access policy | Data owner | Before real data ingestion |
| Authorised preparers, reviewers, backup coverage and incident contacts | Sponsor | Before shadow operation |

## 13. Evidence and source register

The following references support product design. They are starting points for source governance. They do not establish the requirements of an individual shipment. Before live use, store the precise applicable edition, section, effective dates, amendments and reviewer decision for each active rule.

| ID | Source | Design use |
|---|---|---|
| S1 | [Pakistan Single Window — Export challenges and digitalisation](https://psw.gov.pk/knowledge-base/major-export-challenges-pakistan-and-how-digitalization-driving-efficiency-across-trade) | Pakistan-specific context for documentation and coordination problems |
| S2 | [PSW — Single Declaration for Export](https://psw.gov.pk/single-declaration-export) | Official declaration workflow and payment-mode-dependent financial instrument considerations |
| S3 | [PSW — Trade Information Portal of Pakistan](https://psw.gov.pk/trade-information-portal) | Starting point for procedural and regulatory research |
| S4 | [IncoDocs — Export documentation](https://incodocs.com/export-documentation) | Existing document-generation and data reuse capabilities, based on vendor descriptions |
| S5 | [Federal Board of Revenue — Search Customs Tariff](https://www.fbr.gov.pk/customs/51149/131189) and [tariff publications](https://fbr.gov.pk/categ/laws/144) | PCT structure and edition selection |
| S6 | [International Chamber of Commerce — Incoterms® rules](https://iccwbo.org/business-solutions/incoterms-rules/) | Mode, cost and delivery responsibilities. Use licensed materials where necessary. |
| S7 | [State Bank of Pakistan — Foreign Exchange Manual](https://www.sbp.org.pk/laws-regulations/foreign-exchange-manual) | Check the applicable exports chapter and subsequent circulars with the authorised dealer |

### Glossary

| Term | Meaning |
|---|---|
| SME | Small or medium-sized enterprise |
| SKU | Stock keeping unit, the company's product reference |
| HS / PCT | Harmonized System / Pakistan Customs Tariff |
| PSW / TIPP | Pakistan Single Window / Trade Information Portal of Pakistan |
| FOB / CIF / FCA / DDP | Free On Board / Cost, Insurance and Freight / Free Carrier / Delivered Duty Paid |
| OCR | Optical character recognition used to recover text from images |
| Retrieval-augmented generation | Supplying retrieved source passages to a language model to support an answer |
| Release | Authorisation of a specific artifact for external use. Actual delivery is logged separately. |
| P0 / P1 | Supervised pilot requirement / subsequent release requirement |

**Sign-off record** — Product sponsor, trade reviewer, finance lead and engineering lead each record name, reviewed version, date, decision and outstanding conditions. Any change to approval authority, financial calculations or regulatory gates requires renewed review of the affected requirements and tests.
