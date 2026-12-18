# Environment boundaries

Run local and test on disposable synthetic data. CI provisions PostgreSQL for migration and isolation checks. TEST_DATABASE_URL must point to an isolated test database. The browser test uses local SQLite.

For private staging set STAGE=staging and DATABASE_URL to a managed postgresql+psycopg URL. Supply individual DEMO_SIALKOT_SARA and DEMO_SIALKOT_ALI passwords through the secret manager. Other accounts remain inaccessible until configured. Run python -m backend.src.database.db once before starting the API. Keep port 8000 private. Serve Next.js behind HTTPS with streaming enabled and caching disabled for /api. Run the two-editor smoke scenario with the configured credentials before inviting reviewers.

Production startup is disabled. Staging infrastructure, domain, managed secrets and release authorisation remain unprovisioned.

