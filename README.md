# TradeThread

A synthetic export operations workspace for testing how buyer changes affect an order. Live use is disabled. [SRS and delivery gates](TradeThread-SRS.md) · [Discovery register](discovery/README.md) · [Environment guide](infra/README.md)

Open discovery/index.html in a browser to try the 1,000 → 1,200 training ball amendment without installing dependencies.

## Local staging

The [Windows staging guide](infra/README.md) covers the HTTPS deployment on [127.0.0.1:9443](https://127.0.0.1:9443) with PostgreSQL, MFA and offline OCR. Use a private terminal in this repository and run `.venv\Scripts\python.exe -m infra.access sialkot-sara` to see the synthetic sales login and setup key. The local self-signed certificate is not installed in your trust store. Do not share enrollment output.

## Run the development workspace

Use Python 3.12 and Node 22. From the repository root in PowerShell run

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
.venv\Scripts\python.exe -m backend.src.database.db
.venv\Scripts\python.exe -m uvicorn backend.src.main:app
```

In a second terminal run

```powershell
npm.cmd ci --prefix worker
npm.cmd ci --prefix web
npm.cmd run dev --prefix web
```

Open http://127.0.0.1:3000 in two independent browser profiles. Use sialkot-sara and sialkot-ali with local password demo. Create an enquiry in one and edit it in the other. Try saving competing changes. Use sialkot-omar to inspect the audit API. Never expose the local demo to the network or enter real customer data.

## Verify

Use the [independent acceptance suite](acceptance/README.md) to verify the built HTTPS staging deployment, including the PostgreSQL restore drill. The commands below exercise the development stack.

Run `node --test discovery/impact.test.js` and `.venv\Scripts\python.exe -m pytest -q`. With both servers running, use `cd web`, `npx.cmd tsc --noEmit` and `npx.cmd playwright test`. Browser tests use Edge on Windows and Playwright Chromium on Linux.

The application uses Next.js, TypeScript, FastAPI and SQLAlchemy. Local SQLite and staging PostgreSQL share versioned migrations. The server enforces permissions and version checks in the write path. No agent framework is required for these deterministic operations.


## Project layout

- backend/src/main.py assembles FastAPI routers.
- backend/src/auth and audit enforce member access and record actions.
- backend/src/orders contains the HTTP routes, read repository and transactional command handler.
- backend/src/evidence handles uploads and proposal decisions. worker/extract.py parses synthetic documents locally.
- backend/src/procurement handles supplier snapshots, reservations, releases and fulfilment.
- backend/src/database holds connection setup and ordered SQL migrations.
- backend/src/notifications streams committed changes. backend/src/finance controls invoice reads.
- backend/tests contains isolated fixtures and API acceptance checks.
- web/app contains the Next.js workspace. web/smoke.spec.ts exercises two independent browser sessions.

Use sialkot-noor for procurement. Local imports accept synthetic PDF, PNG, JPEG, EML and XLSX. The [offline OCR worker](worker/README.md) reads image files and scanned PDF pages. Manual transcription remains available. Hosted imports require a working scanner. AI, external sends and live operations remain disabled.

## Synthetic quote walkthrough

Use separate browser profiles or sign out between roles. Local accounts share the demo password. Sales (sialkot-sara) creates an enquiry with "1000 pieces" and confirms the quantity. Procurement (sialkot-noor) verifies 1,000 pieces at PKR 800. The reviewer (sialkot-hina) records fictional classification evidence. Finance (sialkot-farah) enters PKR 40,000 packaging, 56,000 freight and explained zeros elsewhere. Enter 20 percent margin and 280 PKR per USD. Choose FCA Karachi and record the scenario assumptions. Sales submits the USD 4,000.00 result. A manager (sialkot-mina) checks both draft PDFs and reviews the hash. Sales can simulate issue and compare the buyer PO. Use the exact decimal format 4000.00 for comparison. No document leaves the application.

## Route review

After simulated acceptance, sialkot-zain previews an obligation against matching SKU, mode, named place and term. Use fictional references and ISO dates. A different reviewer (sialkot-hina) publishes the preview. Documentation links an existing source to the certificate and the reviewer verifies it. The validity check uses the later of today and the required date. Questions use exact reviewed wording only. Unknown or conflicting answers are routed to a reviewer. Source search does not execute file instructions. No live clearance is provided.

## Shipment rehearsal

Documentation can plan A with 600 invoiced and packed pieces and B with 400, using capacity 20. Enter a booking, dates, total weights and recipient. Check each pack against the current certificates. A manager reviews the PDFs and simulates release. Record a fictional presentation, then amend the same shipment ID before dispatch. Recheck and approve again. Both hashes and the earlier PDF remain in the bundle history. All PDFs are marked synthetic. No external release is possible.

## Finance and operations

Finance records a shipment invoice, adds a synthetic USD receipt and allocates it using the receipt ID. Reversing an allocation restores both the invoice balance and unapplied funds. Closure requires reconciled totals, full dispatch, current presentations and no outstanding disputes or unused funds. Refresh Overdue collections to display the current total and export the filtered CSV. Rule withdrawal creates a new edition and blocks releases until renewed review.

See [recovery and pending launch evidence](infra/recovery.md). The order workspace supports multiple products in one USD agreement. Full regulatory validation and live use remain pending. Keep every example synthetic.

## Shadow rehearsal

The [training and reconciliation guide](infra/shadow.md) covers role handoffs and the read-only ledger comparator. Run `python -m pytest backend/tests/test_shadow.py -q` in the project environment to exercise ten synthetic splits, booking corrections and partial payments. Approved historical replays and written acceptance are pending.

## Observation

The [pilot comparison guide](infra/pilot.md) and [blank cohort template](templates/cohorts.csv) support a future supervised pilot. There are no measured customer outcomes. Subsequent spreadsheet mappings and bilingual clause review remain gated on sample approval and reviewer availability.
## Product lines and mixed cartons

Sales adds a line per SKU, including specification, positive whole units and the original source. Resolve extracted proposals separately. Use distinct SKU codes for variants. Procurement records matching supplier, SKU and unit snapshots. Finance allocates shared costs by cost weight. Supply is consumed in check insertion order, using the latest check per supplier pool and skipping lots below the minimum. Review allocations before committing, especially where supplier minimums constrain the choice.

Review classification and publish route evidence for every SKU. Match each purchase order quantity, unit and USD line total. A discrepancy preserves the offer and prevents any reservation. Acceptance reserves all matched lots in one transaction. An accepted order is immutable. New requests are held for review.

For shipments, enter the invoiced quantity for each SKU and the contents, dimensions and weights of each carton. Zero omits a product from that shipment. Mixed cartons count once. Split invoices allocate rounding remainders on the final shipment per SKU. Quantities remain in the approved units. The system never converts units implicitly.

