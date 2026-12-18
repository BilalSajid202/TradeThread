# Shadow rehearsal

The exporter ledger remains authoritative. Use synthetic records here. Disable external release, email, banking, filing and booking. Generated files must retain their draft stamp. The application has no external send command.

## Training session

1. Sales creates an enquiry and links the original request. Procurement verifies supply. Finance calculates the fixture. A separate manager checks the quotation and pro forma. Introduce an air request for 1,200 pieces. Ask the trainee to explain the shortage and identify affected records.
2. Use a clean case to accept the original offer. Documentation previews a fictional certificate rule. The reviewer publishes it and checks evidence through dispatch. Prepare a split shipment and correct a booking after a simulated release. Verify the old PDF against its recorded hash.
3. Finance invoices both shipments. Apply partial receipts, check unapplied money, reverse a mistaken allocation, correct it and reconcile. The manager inspects the history. Record time, missed steps, coaching and uncertainty in the discovery log.
4. Confirm the trainee can stop release and describe the manual fallback. Record the responsible operator and backup. Do not assign production access through these demo accounts.

## Historical replay gate

After data-owner approval, privately map office references to the columns in templates/shadow.csv. Use one row per order with invoice line count and totals in the original currency. Verify buyer, SKU, unit and source references independently. Compare two separate exports with

```
python -m backend.src.pilot.reconcile office.csv shadow.csv
```

The comparison is read-only. Blank and duplicate references fail. The output lists differing references and totals by currency. Any mismatch requires investigation. Keep all populated exports outside source control.

Rehearse at least ten approved historical cases with amendments, partial shipments and partial receipts. Archive the comparison, source hashes, reviewer decisions, version and restore evidence in approved storage. Obtain finance reconciliation and written user acceptance. Run the recovery procedure before a launch decision. No software test grants go-live approval.

## Sign-off status

Historical cases, approved masters, staff training, named operators, managed recovery exercise, finance reconciliation and written decision are pending. No real records have been migrated.
