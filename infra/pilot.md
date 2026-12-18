# Observation plan

No pilot data or outcomes have been recorded. Follow the shadow and recovery gates first. Use the header in templates/cohorts.csv with one pseudonymous order per row. Keep completed files in approved private storage. Label cohorts baseline or pilot. Report the observation date in ISO format, route identifier, complexity class and shipment count. Leave absent observations blank. Use zero only for measured zero.

Use active staff minutes excluding external waits. Count independent first reviews and passes, released packs and internal corrections, seeded material changes and complete detections, artifacts and fully traced artifacts, open invoices and visible balances with owner and due basis or task, eligible orders and end-to-end use. Flag exceptions for manual review.

Run `python -m backend.src.pilot.metrics observations.csv`. The report stratifies comparisons by route, complexity and shipment count, reports missing counts and preserves null rates where no denominator exists. It flags groups with fewer than 30 orders or less than 28 days of observed span. Inspect gaps, missing observations and unusual cases before interpreting reductions.

Apply the proposed targets in SRS §12 only after sponsor confirmation. No expansion without all P0 checks, independent reconciliation, full traceability and critical change detection, no unresolved critical incidents and human review. When baseline discrepancies are zero require zero in the pilot. Seek time savings without increasing escaped errors.

## Subsequent release intake

F23 requires approved supplier and order column mappings, anonymised workbooks, invalid-row examples and atomic retry evidence. F24 requires bilingual reviewers, permissioned mixed-language samples and versioned bank clauses. Keep both workflows disabled until reviewers and fixtures are approved and T17–T18 pass. Basic XLSX cell capture is evidence only.
