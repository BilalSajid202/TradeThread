# Independent staging acceptance

These are black-box automated checks of the local deployment, separate from backend/tests. They import no application modules, never use demo login and use a fresh order reference on each run. The browser and API checks communicate with the running server over HTTPS. Only the separate recovery drill uses database utilities. Test identities and the pinned certificate come from the private local staging directory. The checks do not replace acceptance by exporter staff or independent finance review.

Run from the project root after starting [staging](../infra/README.md). Leave the synthetic database quiet during the recovery drill.

```powershell
.venv\Scripts\python.exe -m infra.check
node acceptance/browser.cjs
.venv\Scripts\python.exe -m acceptance.staging
.venv\Scripts\python.exe -m acceptance.restore
```

- The browser test uses an isolated headless Edge profile with trust limited to the local key. It signs in, creates an enquiry, adds two SKUs and signs out. Allow a new authenticator interval between runs.
- The API suite uses seven accounts across two tenants. It verifies the origin check, TOTP replay denial, private reads, upload scanning, duplicate rejection, OCR and correction. It rejects incompatible terms, a 100% margin, self-approval and stale issue. A mismatched PO must leave stock unreserved.
- The pricing oracle is independent of application code. Six hundred units at PKR 1,000 and four hundred at PKR 500 give PKR 800,000. Add PKR 96,000 charges, divide by 0.8 and convert at 280 PKR/USD. Expect USD 4,000 split 3,000 and 1,000. Each half shipment invoices USD 2,000.
- The suite requires two reviewed SKU checklists, a supported citation, deferral of an unknown question, rejection of duplicate carton IDs and detection of two opposing line mismatches. It checks eight independently hashed PDFs, cross-tenant denials and the synthetic draft marks.
- Finance checks include neutralising a formula-like buyer in CSV, reconciling totals, applying USD 1,500 and 2,500, retrying allocations, closing, reversing USD 2,000 and closing again after correction.
- The recovery drill reads a custom-format dump into memory, excludes sessions and restores into a temporary PostgreSQL container on private memory-backed storage with networking disabled. It compares revision, audit, order, artifact and bank evidence counts, receipt totals, current revision links and all PDF hashes. The container stops after verification. This does not test managed backup retention or disaster recovery timelines.

The synthetic orders persist for audit. No external message, trade filing, booking or bank instruction is sent.
