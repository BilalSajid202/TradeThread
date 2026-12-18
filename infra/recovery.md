# Recovery and launch gates

Keep all data synthetic. The automated SQLite copy test verifies integrity, revision count, a known order and any restored artifact hashes. It does not measure production RPO or RTO.

1. On unexplained balance, tenant disclosure, approval bypass or corrupt artifact stop release. Keep logs and evidence. Notify the designated manager and return affected work to the manual ledger.
2. Identify affected orders using tenant, resource and timestamp in audit. Record current build, migration names, last confirmed transaction and manual handoffs.
3. Restore encrypted backups, database logs and object versions into isolated infrastructure. Disable outbound actions. Run migration and access checks, verify artifact hashes and reconcile invoices, receipts and external actions with the controlling ledger.
4. Deploy a compatible pinned build. Require finance reconciliation, engineering review and manager authorisation before reopening. Record restore point, elapsed time and outstanding discrepancies.

## Outstanding pilot evidence

- N01 and N02 require a 30-minute representative load run and 200 screen timings. The two-browser smoke test checks propagation only.
- N03 has local Defender and OCR checks. Timed representative five-page samples are still pending.
- N04 needs monitored availability, delivery retries and a worker restart drill.
- N05 has a [local PostgreSQL restore drill](../acceptance/README.md). Managed backup retention, independent operator sign-off and a full timed recovery exercise are still pending.
- N06 and N07 have local MFA and HTTPS checks. Managed identity, independent verification of encrypted storage, privacy review, retention tests and permission sign-off are pending.
- N08 and N09 need user sessions, keyboard and screen reader checks.
- N10 needs reconciliation of every pilot file and its chain of approvals. The current tests cover synthetic corrected releases.

Owners and backups for operations, incident response, rule review, finance reconciliation and release remain unassigned. Production remains disabled.
