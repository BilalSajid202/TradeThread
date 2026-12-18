# Environments

Local and test use disposable synthetic records. CI uses an isolated PostgreSQL database for API tests. TEST_DATABASE_URL must never point to a shared database.

See [deployment security](security.md) for hosted configuration. Staging and production require explicit credentials, MFA and HTTPS. They cannot sign in with demo passwords. Production remains synthetic pending business and operational release gates. See [recovery](recovery.md).
